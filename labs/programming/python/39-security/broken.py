import base64
import hashlib
import hmac
import json

SECRET = b"b1f0c2a9d8e7461598c3"
RECEIPTS = {1040: {"guest": "ben", "cents": 890}, 1041: {"guest": "ana", "cents": 420}}


def encode(data):
    return base64.urlsafe_b64encode(json.dumps(data).encode()).decode()


def sign(head, body):
    return hmac.new(SECRET, f"{head}.{body}".encode(), hashlib.sha256).hexdigest()


def make_token(user):
    head, body = encode({"alg": "HS256"}), encode({"user": user})
    return f"{head}.{body}.{sign(head, body)}"


def read_token(token):
    head, body, signature = token.split(".")
    algorithm = json.loads(base64.urlsafe_b64decode(head))["alg"]
    if algorithm == "HS256" and signature != sign(head, body):
        return None
    return json.loads(base64.urlsafe_b64decode(body))["user"]


def receipt(token, number):
    user = read_token(token)
    if user is None:
        return "401 who are you?"
    return RECEIPTS.get(number, "404 not found")


ana = make_token("ana")
stranger = encode({"alg": "none"}) + "." + encode({"user": "ben"}) + "."
print("ana, her receipt: ", receipt(ana, 1041))
print("ana, not her own: ", receipt(ana, 1040))
print("stranger as ben:  ", receipt(stranger, 1040))
