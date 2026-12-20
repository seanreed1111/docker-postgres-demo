#!/usr/bin/env bash
# Create secrets/db_password.txt once. Never overwrites an existing secret.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p secrets
chmod 700 secrets
if [ ! -f secrets/db_password.txt ]; then
  printf '%s' "$(openssl rand -base64 32)" > secrets/db_password.txt
fi
chmod 644 secrets/db_password.txt
echo "secrets/ ready"
