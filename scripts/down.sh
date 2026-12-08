#!/usr/bin/env bash
# Derruba tudo que a subida iniciou. O volume do banco é mantido (use npm run reset para apagar).
set -euo pipefail
cd "$(dirname "$0")/.."

docker compose down --remove-orphans
