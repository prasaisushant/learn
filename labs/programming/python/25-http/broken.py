import time
import uuid

import httpx

client = httpx.Client(base_url="http://127.0.0.1:8000")


def retry(action):
    while True:
        try:
            return action()
        except Exception:
            time.sleep(0)


def tea_orders():
    response = client.get("/orders?item=tea&key=blue-key")
    return len(response.json()["orders"])


def order(item):
    response = client.post(
        "/orders",
        json={"item": item, "cups": 1},
        headers={"Authorization": "Bearer blue-key", "Idempotency-Key": str(uuid.uuid4())},
    )
    response.raise_for_status()
    return response.json()["id"]


print("status:", retry(lambda: client.get("/flaky").json()))
print("tea:", retry(tea_orders))
print("cake ordered:", retry(lambda: order("cake")) > 250)
