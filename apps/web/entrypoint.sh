#!/bin/sh
# Hosted console: Caddy on $PORT, /api → API_UPSTREAM. No identity proxy.
set -e
if [ -z "${API_UPSTREAM}" ]; then
  echo "API_UPSTREAM is required" >&2
  exit 1
fi
exec caddy run --config /etc/caddy/Caddyfile --adapter caddyfile
