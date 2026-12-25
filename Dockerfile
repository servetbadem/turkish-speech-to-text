FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && rm -rf /var/lib/apt/lists/* && useradd -m app
WORKDIR /app
COPY pyproject.toml .
COPY src src
RUN pip install --no-cache-dir . && mkdir -p /home/app/.cache && chown app:app /home/app/.cache
USER app
EXPOSE 8000
CMD ["python","-m","uvicorn","sesmetin.api:app","--host","0.0.0.0","--port","8000"]
