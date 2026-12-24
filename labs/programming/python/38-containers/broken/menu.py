from fastapi import FastAPI

app = FastAPI()


@app.get("/")
def menu():
    return {"coffee": 280, "cake": 450}
