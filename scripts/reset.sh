#!/usr/bin/env bash
# Derruba a stack e apaga o volume do banco (a próxima subida começa vazia, só com a seed).
set -euo pipefail
cd "$(dirname "$0")/.."

docker compose down --remove-orphans --volumes
