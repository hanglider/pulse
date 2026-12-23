#!/bin/sh
set -eu
cd "$(dirname "$0")"
docker compose up -d --build --wait --wait-timeout 120
for i in $(seq 1 30); do
  logs=$(docker compose logs --no-log-prefix consumer)
  if echo "$logs" | grep -q 'REJECT ratio'; then break; fi
  sleep 1
done
echo "$logs"
for pattern in 'OK mean .*result=45' 'OK peak .*result=71' 'OK ratio .*result=45' 'REJECT ratio'; do
  echo "$logs" | grep -q "$pattern"
done
docker compose exec -T consumer python worker.py check
