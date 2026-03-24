#!/usr/bin/env bash
# Run docker compose without loading ./.env for YAML interpolation (avoids $btc etc. in BTC_ONLY_KEYWORDS).
# Container still receives env via compose `env_file: .env`.
set -euo pipefail
cd "$(dirname "$0")/.."
export COMPOSE_DISABLE_ENV_FILE=1
exec docker compose "$@"
