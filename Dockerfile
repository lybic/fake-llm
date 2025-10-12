FROM python:3.14.0-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 80

CMD ["gunicorn", "--workers", "4", "--bind", "0.0.0.0:80", "server:app"]
