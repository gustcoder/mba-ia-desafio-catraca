#!/usr/bin/env bash
# Gates do projeto: lint + testes automatizados do backend e do frontend, tudo em containers,
# num projeto compose isolado (não interfere na stack de desenvolvimento).
set -uo pipefail
cd "$(dirname "$0")/.."

PROJECT=${GATES_PROJECT:-catraca-gates}
COMPOSE=(docker compose -p "$PROJECT" -f docker-compose.gates.yml)

cleanup() { "${COMPOSE[@]}" down --remove-orphans --volumes >/dev/null 2>&1 || true; }
trap cleanup EXIT

status=0

echo "==> [gates] build"
"${COMPOSE[@]}" build || exit 1

echo "==> [gates] backend: ruff + pytest"
"${COMPOSE[@]}" run --rm backend-tests || status=1

echo "==> [gates] frontend: vue-tsc + vitest"
"${COMPOSE[@]}" run --rm frontend-tests || status=1

if [ "$status" -eq 0 ]; then
  echo "==> [gates] OK"
else
  echo "==> [gates] FALHOU"
fi
exit "$status"
