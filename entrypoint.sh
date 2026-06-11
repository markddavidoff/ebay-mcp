#!/usr/bin/env sh
set -eu

: "${EBAY_CLIENT_ID:?EBAY_CLIENT_ID is required}"
: "${EBAY_CLIENT_SECRET:?EBAY_CLIENT_SECRET is required}"

# The owned server reads EBAY_CLIENT_ID / EBAY_CLIENT_SECRET directly; the
# CLIENT_ID / CLIENT_SECRET remap is preserved for symmetry with the old
# upstream that used those names.
export CLIENT_ID="${EBAY_CLIENT_ID}"
export CLIENT_SECRET="${EBAY_CLIENT_SECRET}"

exec mcp-proxy \
    --host 0.0.0.0 \
    --port "${PORT}" \
    --sse-port "${PORT}" \
    --pass-environment \
    -- python -m ebay_mcp.server
