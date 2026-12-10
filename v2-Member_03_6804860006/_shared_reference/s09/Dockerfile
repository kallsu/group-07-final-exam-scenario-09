FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PYTHONPATH=/app
WORKDIR /app
COPY s09/requirements.txt ./s09/requirements.txt
RUN pip install --no-cache-dir -r s09/requirements.txt
COPY s09 ./s09
COPY database/s09.sql ./database/s09.sql
CMD ["uvicorn", "s09.api:app", "--host", "0.0.0.0", "--port", "8001", "--no-access-log"]
