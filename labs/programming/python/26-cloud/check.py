#!/usr/bin/env python3
"""Check cleanup.py of the lab 'Servers, cloud and Kubernetes'. It needs boto3 and moto.

Everything happens inside this process. No real cloud is ever asked.
"""
import importlib.util
import os
import pathlib
import sys
from datetime import UTC, datetime, timedelta

os.environ.update(
    AWS_ACCESS_KEY_ID="test", AWS_SECRET_ACCESS_KEY="test", AWS_DEFAULT_REGION="eu-central-1",
    MOTO_EC2_LOAD_DEFAULT_AMIS="false",  # without it, moto adds a thousand snapshots of its own
)
os.environ.pop("AWS_ENDPOINT_URL", None)
os.environ.pop("AWS_PROFILE", None)

import boto3
from botocore.exceptions import ClientError
from moto import mock_aws
from moto.core import DEFAULT_ACCOUNT_ID
from moto.ec2 import ec2_backends

results = []


def load_module(path):
    """Import the program of the reader from a file."""
    path = pathlib.Path(path).resolve()
    sys.path.insert(0, str(path.parent))
    spec = importlib.util.spec_from_file_location(path.stem, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[path.stem] = module
    spec.loader.exec_module(module)
    return module


def equal(got, wanted, what="result"):
    if got != wanted:
        raise AssertionError(f"{what}: expected {wanted!r}, got {got!r}")


def raises(kind, action, *arguments):
    """Return the error that the call raises. Any other end is a mistake."""
    try:
        got = action(*arguments)
    except kind as error:
        return error
    except Exception as error:
        raise AssertionError(f"expected {kind.__name__}, got {type(error).__name__}: {error}") from error
    raise AssertionError(f"expected {kind.__name__}, but the call gave {got!r}")


def check(name):
    """Run the function below as one check."""
    def decorator(function):
        try:
            function()
        except AssertionError as error:
            results.append((name, str(error) or "not as expected"))
        except Exception as error:
            results.append((name, f"unexpected {type(error).__name__}: {error}"))
        else:
            results.append((name, None))
        return function
    return decorator


def report():
    for name, problem in results:
        print(("ok     " if problem is None else "WRONG  ") + name)
        if problem:
            print("       " + problem.replace("\n", "\n       "))
    good = sum(problem is None for _, problem in results)
    print(f"{good} of {len(results)} correct")
    sys.exit(good != len(results))

if len(sys.argv) != 2:
    sys.exit("usage: check.py CLEANUP.PY")
program = load_module(sys.argv[1])
NOW = datetime(2026, 12, 1, 8, 0, tzinfo=UTC)


def entry(name, days, **tags):
    """Return a snapshot as boto3 describes it."""
    result = {"SnapshotId": name, "StartTime": NOW - timedelta(days=days)}
    if tags:
        result["Tags"] = [{"Key": key, "Value": value} for key, value in tags.items()]
    return result


def create(ec2, days, **tags):
    """Create a snapshot in the simulated cloud that is some days old. Return its ID."""
    volume = ec2.create_volume(AvailabilityZone="eu-central-1a", Size=1)["VolumeId"]
    options = {}
    if tags:
        pairs = [{"Key": key, "Value": value} for key, value in tags.items()]
        options["TagSpecifications"] = [{"ResourceType": "snapshot", "Tags": pairs}]
    name = ec2.create_snapshot(VolumeId=volume, **options)["SnapshotId"]
    ec2_backends[DEFAULT_ACCOUNT_ID]["eu-central-1"].snapshots[name].start_time = NOW - timedelta(days=days)
    return name


def existing(ec2):
    return {s["SnapshotId"] for s in ec2.describe_snapshots(OwnerIds=["self"])["Snapshots"]}


class Wrapped:
    """A client that counts paginators and refuses to delete some snapshots."""

    def __init__(self, ec2, refuse=()):
        self._ec2, self._refuse, self.paginators = ec2, set(refuse), []

    def __getattr__(self, name):
        return getattr(self._ec2, name)

    def get_paginator(self, name):
        self.paginators.append(name)
        return self._ec2.get_paginator(name)

    def delete_snapshot(self, **arguments):
        if arguments["SnapshotId"] in self._refuse:
            raise ClientError({"Error": {"Code": "InvalidSnapshot.InUse", "Message": "in use"}}, "DeleteSnapshot")
        return self._ec2.delete_snapshot(**arguments)


@check("find_old: only old ones with cleanup=yes, oldest first")
def _():
    snapshots = [
        entry("snap-a", 40, cleanup="yes"), entry("snap-b", 90, cleanup="yes", env="test"),
        entry("snap-c", 5, cleanup="yes"),
    ]
    equal(program.find_old(snapshots, NOW), ["snap-b", "snap-a"])


@check("find_old: without the clear mark, nothing is found")
def _():
    snapshots = [entry("snap-a", 400), entry("snap-b", 400, env="test"), entry("snap-c", 400, cleanup="no")]
    equal(program.find_old(snapshots, NOW), [])


@check("find_old: exactly at the limit is not older, and the limit can be chosen")
def _():
    snapshots = [entry("snap-a", 30, cleanup="yes"), entry("snap-b", 8, cleanup="yes")]
    equal(program.find_old(snapshots, NOW), [], "with the default of 30 days")
    equal(program.find_old(snapshots, NOW, max_age_days=7), ["snap-a", "snap-b"], "with 7 days")


@check("run: by default, it only shows, and it uses a paginator")
def _():
    with mock_aws():
        ec2 = Wrapped(boto3.client("ec2"))
        old = create(ec2, 60, cleanup="yes")
        create(ec2, 60)
        before = existing(ec2)
        equal(program.run(ec2, NOW), [old])
        equal(existing(ec2), before, "snapshots after a dry run")
        equal(ec2.paginators, ["describe_snapshots"], "paginators")


@check("run: with dry_run=False, it deletes exactly the planned ones")
def _():
    with mock_aws():
        ec2 = boto3.client("ec2")
        old = create(ec2, 60, cleanup="yes")
        keep = {create(ec2, 60), create(ec2, 2, cleanup="yes")}
        equal(program.run(ec2, NOW, dry_run=False), [old])
        equal(existing(ec2), keep, "snapshots afterwards")


@check("run: too many candidates raise TooMuch, and nothing is deleted")
def _():
    with mock_aws():
        ec2 = boto3.client("ec2")
        for days in (50, 60, 70):
            create(ec2, days, cleanup="yes")
        before = existing(ec2)
        raises(program.TooMuch, lambda: program.run(ec2, NOW, dry_run=False, most=2))
        equal(existing(ec2), before, "snapshots afterwards")
        equal(len(program.run(ec2, NOW, dry_run=False, most=3)), 3, "exactly as many as allowed")


@check("run: no snapshot at all raises TooMuch")
def _():
    with mock_aws():
        raises(program.TooMuch, lambda: program.run(boto3.client("ec2"), NOW))


@check("run: one failure does not stop the others, and is named at the end")
def _():
    with mock_aws():
        ec2 = boto3.client("ec2")
        first, second, third = (create(ec2, days, cleanup="yes") for days in (90, 80, 70))
        error = raises(RuntimeError, lambda: program.run(Wrapped(ec2, [second]), NOW, dry_run=False))
        equal(existing(ec2), {second}, "snapshots afterwards")
        if second not in str(error) or first in str(error) or third in str(error):
            raise AssertionError(f"the message should name only {second}: {error}")


report()
