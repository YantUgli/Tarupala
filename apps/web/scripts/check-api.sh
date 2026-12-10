#!/usr/bin/env bash
# Fails when src/lib/api/schema.d.ts or src/mocks/contract-examples.gen.json differ from a
# fresh generation from contracts/openapi.yaml (edited by hand or contract changed).
set -euo pipefail
cd "$(dirname "$0")/.."
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
pnpm exec openapi-typescript ../../contracts/openapi.yaml -o "$tmp/schema.d.ts" >/dev/null 2>&1
pnpm exec tsx scripts/gen-mocks.ts "$tmp/contract-examples.gen.json" >/dev/null
status=0
for pair in "src/lib/api/schema.d.ts:$tmp/schema.d.ts" "src/mocks/contract-examples.gen.json:$tmp/contract-examples.gen.json"; do
  committed=${pair%%:*}; fresh=${pair#*:}
  if ! diff -q "$committed" "$fresh" >/dev/null 2>&1; then
    echo "GAGAL: $committed tidak sama dengan hasil generate dari contracts/openapi.yaml + fixtures/demo. Jalankan 'pnpm gen:api' (jangan ubah tangan)."
    diff -u "$committed" "$fresh" | head -20 || true
    status=1
  fi
done
[ $status -eq 0 ] && echo "OK  check:api: schema.d.ts dan contract-examples.gen.json sesuai kontrak"
exit $status
