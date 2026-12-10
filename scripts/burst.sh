#!/usr/bin/env bash
# Prova de R07 pela linha de comando, contra a stack de pé (npm run up).
# Por rodada: login como org A, cria e publica um evento novo de lotação 5 e dispara 30 compras
# simultâneas pela API de parceiros (xargs -P 30 + curl), como no fluxo de aceite.
# Uso: npm run burst            (2 rodadas)
#      npm run burst -- 5       (5 rodadas)
# Falha (exit 1) se alguma rodada não terminar em exatamente 5×202 e 25×409.
set -euo pipefail

ROUNDS=${1:-2}
API="http://localhost:${CATRACA_PORT:-8080}"
KEY=${PARTNER_API_KEY:-catraca-partner-dev-key}
ORG_EMAIL=org.a@catraca.test
ORG_PASSWORD=catraca123

if ! curl -fsS -m 3 "$API/api/health" >/dev/null 2>&1; then
  echo "A stack não está no ar em $API. Rode 'npm run up' antes de 'npm run burst'." >&2
  exit 1
fi

WORK=$(mktemp -d)
trap 'rm -rf "$WORK"' EXIT
JAR="$WORK/org-a.txt"

curl -fsS -c "$JAR" -o /dev/null -X POST "$API/api/auth/login" \
  -H "Content-Type: application/json" \
  -d "{\"email\":\"$ORG_EMAIL\",\"password\":\"$ORG_PASSWORD\"}"

json_id() { grep -o '"id":"[^"]*"' | head -1 | cut -d'"' -f4; }

failed=0
for round in $(seq "$ROUNDS"); do
  starts_at=$(date -u -d '+30 days' +%Y-%m-%dT21:00:00Z)
  event=$(curl -fsS -b "$JAR" -X POST "$API/api/organizer/events" \
    -H "Content-Type: application/json" \
    -d "{\"name\":\"Rajada $round $(date +%s)\",\"startsAt\":\"$starts_at\",\"venue\":\"Porão\",\"capacity\":5,\"priceCents\":1000}" |
    json_id)
  curl -fsS -b "$JAR" -o /dev/null -X POST "$API/api/organizer/events/$event/publish"

  seq 30 | xargs -P 30 -I{} curl -s -o /dev/null -w "%{http_code}\n" \
    -X POST "$API/api/partner/events/$event/purchases" \
    -H "X-Api-Key: $KEY" -H "Content-Type: application/json" \
    -d '{"buyerEmail":"carga{}@example.com","cardNumber":"4000000000000001"}' >"$WORK/codes.txt"

  echo "==> rodada $round · evento $event (lotação 5, 30 compras simultâneas)"
  sort "$WORK/codes.txt" | uniq -c
  ok=$(grep -c '^202$' "$WORK/codes.txt" || true)
  sold_out=$(grep -c '^409$' "$WORK/codes.txt" || true)
  total=$(wc -l <"$WORK/codes.txt")
  if [ "$ok" -eq 5 ] && [ "$sold_out" -eq 25 ] && [ "$total" -eq 30 ]; then
    echo "    OK: 5×202 e 25×409"
  else
    echo "    FALHOU: esperado 5×202 e 25×409" >&2
    failed=1
  fi
done

exit "$failed"
