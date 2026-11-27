#!/usr/bin/env bash
set -euo pipefail

project_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$project_dir"

if [[ -e production.env ]] && ! cmp -s production.env production.env.example; then
    echo "production.env já existe e não será sobrescrito." >&2
    exit 1
fi
if [[ -e secrets/jwt-private.pem || -e secrets/jwt-public.pem ]]; then
    echo "As chaves JWT já existem e não serão sobrescritas." >&2
    exit 1
fi
if sudo -n ss -ltnH "sport = :8001" | grep -q .; then
    echo "A porta 8001 já está ocupada." >&2
    exit 1
fi

cp production.env.example production.env
database_password="$(openssl rand -hex 24)"
sed -i "s/troque-por-uma-senha-forte/${database_password}/g" production.env
sed -i "s#https://app.exemplo.com#https://fds.137-131-247-103.nip.io#g" production.env
chmod 600 production.env

mkdir -p secrets
openssl genpkey \
    -algorithm RSA \
    -pkeyopt rsa_keygen_bits:2048 \
    -out secrets/jwt-private.pem >/dev/null 2>&1
openssl pkey \
    -in secrets/jwt-private.pem \
    -pubout \
    -out secrets/jwt-public.pem >/dev/null 2>&1
sudo -n chown 100:101 secrets/jwt-private.pem secrets/jwt-public.pem
sudo -n chmod 600 secrets/jwt-private.pem
sudo -n chmod 644 secrets/jwt-public.pem

sudo -n docker compose \
    -p analise-fds \
    --env-file production.env \
    -f compose.production.yaml \
    config --quiet

echo "production_config_ready=yes"
