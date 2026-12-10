#!/usr/bin/env bash
# Testes de ponta a ponta (Playwright) contra a stack de pé (npm run up).
# Roda num container na rede do compose; nada é instalado no host.
# Uso: npm run e2e                 (todos)
#      npm run e2e -- f03          (filtra por arquivo/título)
# Screenshots e relatório HTML ficam em e2e/artifacts/.
set -euo pipefail
cd "$(dirname "$0")/.."

if ! curl -fsS -m 3 "http://localhost:${CATRACA_PORT:-8080}/api/health" >/dev/null 2>&1; then
  echo "A stack não está no ar. Rode 'npm run up' antes de 'npm run e2e'." >&2
  exit 1
fi

NETWORK=$(docker inspect -f '{{range $k, $v := .NetworkSettings.Networks}}{{$k}}{{end}}' "$(docker compose ps -q web)")
mkdir -p e2e/artifacts
# Uma imagem por projeto compose: cópias em paralelo (worktrees) não trocam os testes entre si.
IMAGE="catraca-e2e-${COMPOSE_PROJECT_NAME:-catraca}"

if ! docker build --progress=plain -t "$IMAGE" ./e2e >e2e/artifacts/build.log 2>&1; then
  tail -30 e2e/artifacts/build.log >&2
  exit 1
fi
docker run --rm \
  --network "$NETWORK" \
  -e BASE_URL=http://web \
  -e HOME=/tmp \
  -u "$(id -u):$(id -g)" \
  -v "$PWD/e2e/artifacts:/e2e/artifacts" \
  "$IMAGE" npx playwright test "$@"
