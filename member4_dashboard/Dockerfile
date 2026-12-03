FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PORT=8050
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
RUN useradd -m appuser && chown -R appuser /app
USER appuser
EXPOSE 8050
HEALTHCHECK --interval=15s --timeout=5s --start-period=40s CMD python -c "import urllib.request;urllib.request.urlopen('http://127.0.0.1:8050/')"
CMD ["sh","-c","gunicorn app:server --bind 0.0.0.0:${PORT} --workers 2 --timeout 120"]
