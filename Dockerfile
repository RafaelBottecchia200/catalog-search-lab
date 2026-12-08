FROM python:3.12-slim AS model
WORKDIR /app
COPY ops/fetch_model.py ops/model.sha256 ops/
RUN python ops/fetch_model.py /model

FROM python:3.12-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1 MODEL_DIR=/app/model OPENBLAS_NUM_THREADS=1
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY --from=model /model model
COPY app app
COPY data data
COPY ops/model.sha256 ops/model.sha256
COPY web web
USER 10001
EXPOSE 8080
CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8080", "--no-access-log"]
