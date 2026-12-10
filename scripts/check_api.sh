#!/usr/bin/env bash

set -u

if [[ $# -ne 1 || ! "$1" =~ ^[0-9]+$ ]]; then
  echo "Usage: bash scripts/check_api.sh PORT" >&2
  exit 2
fi

PORT="$1"
ENDPOINT="/api/event"
URL="http://localhost:${PORT}${ENDPOINT}"

echo "Requesting ${URL}"
if ! RESPONSE="$(curl -sS -i --connect-timeout 5 --max-time 15 "${URL}")"; then
  echo "FAIL: the request could not reach the service." >&2
  exit 1
fi

printf '%s\n' "${RESPONSE}"
STATUS_LINE="$(printf '%s\n' "${RESPONSE}" | head -n 1 | tr -d '\r')"

if [[ "${STATUS_LINE}" != *" 200 "* ]]; then
  echo "FAIL: expected HTTP 200, received ${STATUS_LINE}." >&2
  exit 1
fi

echo "PASS: received HTTP 200 from ${ENDPOINT}."

