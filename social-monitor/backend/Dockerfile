FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Playwright for TikTokApi
RUN playwright install chromium --with-deps 2>/dev/null || true

COPY . .

EXPOSE 8000
