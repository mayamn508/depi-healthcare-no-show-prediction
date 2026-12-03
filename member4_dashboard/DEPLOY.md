# Deployment with Docker

    docker compose up --build        # first time (builds the image, ~2-3 min)
    # open http://localhost:8050
    docker compose down              # stop

Without compose:

    docker build -t noshow-dashboard:1.0 .
    docker run -d -p 8050:8050 --name noshow noshow-dashboard:1.0
    docker ps                        # STATUS shows (healthy) after ~40 s
    docker logs noshow

Image: python:3.12-slim, gunicorn (2 workers), non-root user, built-in healthcheck.
The SQLite DB and the model are baked into the image, so no other service is needed.
