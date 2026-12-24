"""The doorman of the Blue Cup. Everything works, and every window is open."""

import base64
import hashlib
import json
import pathlib
import zipfile
from urllib.parse import urlsplit


def load_order(text):
    return eval(text)


def save_upload(folder, name, data):
    target = pathlib.Path(folder) / name
    target.write_bytes(data)
    return target


def hash_password(password):
    return hashlib.md5(password.encode()).hexdigest()


def check_password(password, stored):
    return hash_password(password) == stored


def make_token(user, secret, now, seconds=3600):
    data = json.dumps({"user": user, "until": now + seconds})
    return base64.urlsafe_b64encode(data.encode()).decode()


def read_token(token, secret, now):
    return json.loads(base64.urlsafe_b64decode(token))["user"]


def is_allowed(url, resolve):
    return urlsplit(url).hostname not in ("localhost", "127.0.0.1")


def unpack(archive, folder, limit):
    with zipfile.ZipFile(archive) as box:
        for entry in box.infolist():
            target = pathlib.Path(folder) / entry.filename
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(box.read(entry))


def receipt(number, user, receipts):
    return receipts[number]
