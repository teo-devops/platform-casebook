#!/usr/bin/env bash
# Runs every case of the policy's "tests" block against the real nodes of lab 01
# and prints one Markdown row per case. Exit 1 if any case differs.
#
#   scripts/probe.sh [policy file]   (default: policy.hujson)
#
# Source and destination are mapped to nodes: group:admins → admin, tag:X → the
# node X (tag:lab → lab, and lab2 when the source is lab itself).
# docker compose exec reads stdin, so every probe gets </dev/null: otherwise the
# first one swallows the rest of the case list.
# TCP: `nc -z` to the destination's tailnet IP; ICMP: one ping. An expected
# "accept" gets 3 tries (the first packet can race path setup); a "deny" one.
set -euo pipefail
cd "$(dirname "$0")/.."
policy=${1:-policy.hujson}

node() { case "$1" in group:admins) echo admin ;; tag:*) echo "${1#tag:}" ;; *) echo "?" ;; esac; }

declare -A ip
# Right after `make join` a node may not have its address yet, and `tailscale ip`
# then fails: under pipefail that used to end the script silently. Wait for it.
for n in admin cloud hypervisor router k8s k8s-operator docker lab lab2; do
  ip[$n]=""
  for _ in $(seq 30); do
    ip[$n]=$(docker compose exec -T "$n" tailscale ip -4 </dev/null 2>/dev/null | head -1 || true)
    [[ -n ${ip[$n]} ]] && break
    sleep 1
  done
  [[ -n ${ip[$n]} ]] || { echo "✗ $n has no tailnet IP after 30 s: is the lab up? (make up join)" >&2; exit 1; }
done

try() {  # try <src node> <proto> <dst ip> <port>
  if [[ $2 == icmp ]]; then
    docker compose exec -T "$1" ping -c 1 -W 2 "$3" </dev/null >/dev/null 2>&1
  else
    docker compose exec -T "$1" nc -z -w 3 "$3" "$4" </dev/null >/dev/null 2>&1
  fi
}

ok=0; bad=0
# How many cases the policy has: the run must try all of them. A harness that
# silently runs fewer cases still prints a green "N/N" (it happened: 1/1).
expected=$(python3 scripts/policy.py cases "$policy" | wc -l)
echo "| src | dst | proto | expected | seen | |"
echo "|---|---|---|---|---|---|"
while IFS=$'\t' read -r src proto dst port want; do
  s=$(node "$src"); d=$(node "$dst")
  [[ $s == lab && $d == lab ]] && d=lab2
  if [[ $s == "?" || $d == "?" ]]; then echo "✗ no lab node for $src or $dst" >&2; exit 1; fi
  tries=1; [[ $want == accept ]] && tries=3
  seen=deny
  for _ in $(seq "$tries"); do
    if try "$s" "$proto" "${ip[$d]}" "$port"; then seen=accept; break; fi
  done
  if [[ $seen == "$want" ]]; then mark="✓"; ok=$((ok + 1)); else mark="✗"; bad=$((bad + 1)); fi
  echo "| $src | $dst:$port | $proto | $want | $seen | $mark |"
done < <(python3 scripts/policy.py cases "$policy")
echo
echo "$ok/$((ok + bad)) cases as the policy's tests expect"
if ((ok + bad != expected)); then
  echo "✗ ran $((ok + bad)) cases, the policy has $expected" >&2
  exit 1
fi
((bad == 0))
