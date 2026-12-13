FROM python:3.12-slim
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 libstdc++6 && rm -rf /var/lib/apt/lists/*
COPY . .
RUN pip install --no-cache-dir -c constraints-tested.txt . && pip check && groupadd -r appuser && useradd -r -g appuser appuser && mkdir -p cache logs && chown -R appuser:appuser /app
USER appuser
ENV ENVIRONMENT=production
ENV PYTHONUNBUFFERED=1
EXPOSE 8050
HEALTHCHECK --interval=30s --timeout=10s --start-period=60s --retries=3 CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8050/health/ready', timeout=5)"
CMD ["waitress-serve", "--listen=0.0.0.0:8050", "--threads=8", "server:server"]
