FROM python:3.12-slim-bookworm
WORKDIR /app
RUN pip install --no-cache-dir trajectory-sdk==0.10.21
COPY game.py coach.py strategy.py fullbag.py openplay.py permissive.py harness.py enable1.txt /app/
