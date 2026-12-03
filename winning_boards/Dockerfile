FROM python:3.12-slim-bookworm
WORKDIR /app
RUN pip install --no-cache-dir trajectory-sdk==0.10.21
COPY . /app/
CMD ["python", "/app/experiment.py"]
