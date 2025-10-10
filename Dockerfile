# syntax=docker/dockerfile:1
FROM python:3.12-slim
ARG DEBIAN_FRONTEND=noninteractive
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

WORKDIR /
# App dir
RUN mkdir /app
WORKDIR /app

#COPY .venv /app/.venv
COPY ssg_deployer /app/ssg_deployer
COPY core /app/core
COPY manage.py /app/manage.py
COPY wait-for-db.sh /app/wait-for-db.sh

# Config
COPY .env /app/.env
COPY requirements.txt /app/requirements.txt

# Diretorios
RUN mkdir -p /app/_logs
RUN mkdir -p /app/sites
RUN mkdir -p /app/static

RUN apt-get update
# RUN yes | apt-get install nano curl build-essential python3 python3-dev python3-pip postgresql-server-dev-all libpq-dev libnss3-dev libgdk-pixbuf2.0-dev libgtk-3-dev libxss-dev supervisor
RUN apt-get update && apt-get install -y --no-install-recommends \    
    curl build-essential nano postgresql-server-dev-all libpq-dev libnss3-dev libxss-dev && \
    rm -rf /var/lib/apt/lists/*
RUN python3 -m pip config set global.break-system-packages true
RUN pip3 install --no-cache-dir --ignore-installed -r requirements.txt

# TODO: RabbitMQ support
# RUN mkdir -p /var/log/supervisor
# COPY conf/supervisord.conf /etc/supervisor/conf.d/supervisord.conf

RUN chmod +x wait-for-db.sh
ENTRYPOINT [ "./wait-for-db.sh" ]
# RUN python3 manage.py migrate
# RUN python3 manage.py collectstatic --noinput
# CMD ["gunicorn", "-w", "20", "-b", "0.0.0.0:8000", "ssg_deployer.wsgi"]
CMD ["uvicorn", "ssg_deployer.asgi:application", "--host", "0.0.0.0", "--port", "8000"]


