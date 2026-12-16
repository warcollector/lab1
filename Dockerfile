# Образ сервісу замовлень. Конфігурація — лише змінними середовища (див. .env.example); секретів в образі немає.
FROM python:3.13-slim
WORKDIR /srv
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app ./app
COPY simulator ./simulator
COPY client ./client
COPY docs ./docs
ENV DB_PATH=/data/print_orders.db APP_ENV=production
VOLUME /data
EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=3s --retries=3 CMD python -c "import urllib.request as u; u.urlopen('http://127.0.0.1:8000/ready', timeout=2)"
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
