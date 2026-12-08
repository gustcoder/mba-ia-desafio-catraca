#!/bin/sh
# api: aplica migrações, roda a seed idempotente e sobe o servidor.
# worker: processa a fila de cobranças (a partir da F04).
set -e

case "${1:-api}" in
  api)
    alembic upgrade head
    python -m app.seed
    exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --proxy-headers --forwarded-allow-ips='*'
    ;;
  worker)
    exec python -m app.worker
    ;;
  *)
    exec "$@"
    ;;
esac
