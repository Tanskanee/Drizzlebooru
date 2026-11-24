#!/bin/sh
set -e

# Always generate a fresh key; ignore any injected or filesystem .env value.
SECRET_KEY="$(python3 -c 'import secrets; print(secrets.token_hex(32))')"
export SECRET_KEY

exec "$@"
