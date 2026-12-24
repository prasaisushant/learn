import time

from fastapi import FastAPI

app = FastAPI()
vouchers = {"SUMMER": 1, "WELCOME": 100}


def ask_bank():
    time.sleep(0.3)


@app.get("/health/live")
async def live():
    return "ok"


@app.post("/redeem/{code}")
async def redeem(code: str):
    if vouchers.get(code, 0) > 0:
        ask_bank()
        vouchers[code] -= 1
        return {"ok": True}
    return {"ok": False}
