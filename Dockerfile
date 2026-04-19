# Dockerfile for Flows
FROM python:3.10-slim

WORKDIR /app
COPY pyproject.toml .
COPY src ./src
RUN pip install --no-cache-dir -e .

COPY . .

EXPOSE 7999
CMD ["uvicorn", "src.app.main:app", "--host", "0.0.0.0", "--port", "7999"]
