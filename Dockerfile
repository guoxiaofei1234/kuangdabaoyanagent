FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    TZ=Asia/Shanghai

WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY app ./app
COPY web ./web
COPY mcp_service ./mcp_service
COPY run.py ./

RUN mkdir -p data/files data/backups mcp_service/generated

EXPOSE 8080
CMD ["python", "run.py", "--host", "0.0.0.0", "--port", "8080"]
