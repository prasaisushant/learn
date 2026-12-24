#!/usr/bin/env python3
"""Fill a local moto server with a small cloud: three servers, two snapshots, one bucket.

It refuses to run against anything that is not on this computer.
"""
import os
import sys

import boto3

ENDPOINT = os.environ.get("AWS_ENDPOINT_URL", "")
if not ENDPOINT.startswith(("http://127.0.0.1:", "http://localhost:")):
    sys.exit("AWS_ENDPOINT_URL must point to this computer, for example http://127.0.0.1:5000")

ec2 = boto3.client("ec2")
for name, kind in [("beans", "t3.small"), ("web1", "t3.small"), ("web2", "t3.large")]:
    instance = ec2.run_instances(
        ImageId="ami-12c6146b", InstanceType=kind, MinCount=1, MaxCount=1,
        TagSpecifications=[{"ResourceType": "instance", "Tags": [{"Key": "Name", "Value": name}]}],
    )["Instances"][0]
    if name != "web2":
        ec2.create_snapshot(VolumeId=instance["BlockDeviceMappings"][0]["Ebs"]["VolumeId"])
    if name == "web1":
        ec2.stop_instances(InstanceIds=[instance["InstanceId"]])

s3 = boto3.client("s3")
s3.create_bucket(
    Bucket="cup-backups",
    CreateBucketConfiguration={"LocationConstraint": ec2.meta.region_name},
)
for day in (1, 2, 3):
    s3.put_object(Bucket="cup-backups", Key=f"orders/2026-12-{day:02}.sql.gz", Body=b"x" * 1000 * day)
print("ready: 3 servers, 2 snapshots, 1 bucket with 3 files")
