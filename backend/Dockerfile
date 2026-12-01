# API image: Python + Flask, serving on port 5000
FROM python:3.12-slim

WORKDIR /app

# Install dependencies first so Docker can cache this layer between code changes
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# HOST=0.0.0.0     -> listen outside the container (the default 127.0.0.1 would be unreachable)
# FLASK_DEBUG=0    -> no debugger / auto-reload inside the container
# DATABASE_PATH    -> keep the SQLite file in /data, which docker-compose mounts as a volume
ENV HOST=0.0.0.0 \
    FLASK_DEBUG=0 \
    DATABASE_PATH=/data/library.db

RUN mkdir -p /data
EXPOSE 5000

# Seed the 10 sample books only on the first start (keeps your data on restarts), then run the API
CMD ["sh", "-c", "python seed.py --if-empty && python app.py"]
