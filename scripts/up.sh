#!/usr/bin/env bash
# Sobe toda a stack (db, api, web...) com migrações e seed. Um único comando, a partir de clone limpo.
set -euo pipefail
cd "$(dirname "$0")/.."

docker compose up -d --build --wait --remove-orphans

echo
echo "Catraca no ar:"
echo "  WEB (produto)        http://localhost:8080"
echo "  API (parceiros)      http://localhost:8080/api/partner"
echo "  Derrubar:            npm run down"
