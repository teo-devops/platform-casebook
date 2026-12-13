#!/usr/bin/env bash
# Measures one scenario of lab 00 and prints one Markdown table row.
#
#   scripts/scenario.sh <nat-a mode> <nat-b mode> [accept|drop]
#
# Modes: easy | hard | noudp (see nat/nat.sh). The third argument is what the
# routers do with unsolicited packets addressed to themselves (default: drop,
# like a home router).
#
# Each run starts clean: new NAT rules, conntrack flushed, both tailscaled
# restarted. Then it waits up to $WAIT seconds for a direct path.
set -euo pipefail
cd "$(dirname "$0")/.."

a=${1:?nat-a mode}; b=${2:?nat-b mode}; input=${3:-drop}
wait_s=${WAIT:-30}
dc() { docker compose "$@"; }

for n in nat-a:"$a" nat-b:"$b"; do
  dc exec -T -e ROUTER_INPUT="$input" "${n%%:*}" /nat.sh set "${n#*:}" >/dev/null
done
dc restart client-a client-b >/dev/null 2>&1

# Up and talking to control again.
for c in client-a client-b; do
  for _ in $(seq 30); do
    dc exec -T "$c" tailscale status --json 2>/dev/null \
      | python3 -c 'import sys,json; sys.exit(0 if json.load(sys.stdin)["BackendState"]=="Running" else 1)' 2>/dev/null && break
    sleep 1
  done
done

udp_a=$(dc exec -T client-a tailscale netcheck 2>/dev/null | awk -F': ' '/\* UDP:/{print $2}')
udp_b=$(dc exec -T client-b tailscale netcheck 2>/dev/null | awk -F': ' '/\* UDP:/{print $2}')

# Traffic is what triggers path discovery: ping once a second and watch the path.
path="relay"; secs="—"; start=$(date +%s)
while (( $(date +%s) - start < wait_s )); do
  out=$(dc exec -T client-a tailscale ping -c 1 --timeout 2s client-b 2>&1 || true)
  if grep -q "via [0-9]" <<<"$out"; then
    path="direct $(grep -o 'via [0-9.:]*' <<<"$out" | cut -d' ' -f2)"
    secs=$(( $(date +%s) - start ))
    break
  fi
  sleep 1
done

# Latency over the path that won, 10 pings, median.
# `tailscale ping` exits 1 when no direct path appears: that is a result, not an error.
rtts=$( { dc exec -T client-a tailscale ping -c 10 client-b 2>/dev/null || true; } \
  | grep -o 'in [0-9.]*[mµ]*s' | awk '{print $2}' | sort -V)
median=$(sed -n "$(( ( $(wc -l <<<"$rtts") + 1 ) / 2 ))p" <<<"$rtts")
# tailscale rounds below 1 ms down to "0s".
[[ $median == 0s ]] && median="<1ms"

printf '| %s | %s | %s | %s / %s | %s | %s | %s |\n' \
  "$a" "$b" "$input" "${udp_a:-?}" "${udp_b:-?}" "$path" "$secs" "${median:-?}"
