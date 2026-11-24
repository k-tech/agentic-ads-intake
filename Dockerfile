FROM python:3.14-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /srv/intake
COPY requirements.lock .
RUN pip install --no-cache-dir -r requirements.lock && useradd --uid 10001 --create-home intake
COPY --chown=intake:intake app ./app
COPY --chown=intake:intake migrations ./migrations
COPY --chown=intake:intake alembic.ini ./
COPY --chown=intake:intake scripts ./scripts
COPY --chown=intake:intake research ./research
USER intake
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers", "--forwarded-allow-ips", "*", "--no-access-log"]
