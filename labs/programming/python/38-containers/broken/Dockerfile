FROM python:3.14-slim AS build
WORKDIR /build
RUN python -m venv .venv
COPY requirements.txt ./
RUN .venv/bin/pip install --no-cache-dir -r requirements.txt

FROM python:3.14-slim
RUN useradd --uid 10001 --no-create-home app
WORKDIR /app
COPY --from=build /build/.venv /app/.venv
COPY menu.py ./
ENV PATH=/app/.venv/bin:$PATH PYTHONUNBUFFERED=1
USER 10001
CMD ["uvicorn", "menu:app", "--port", "8000"]
