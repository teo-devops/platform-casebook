#!/bin/sh
# NAT router of the lab. Three behaviours, the ones that decide whether two
# Tailscale nodes talk directly or through a DERP relay:
#
#   easy   MASQUERADE: the source port is kept when it can be, so one internal
#          socket gets the same public ip:port whoever it talks to
#          (endpoint-independent mapping). Filtering is still per remote
#          ip:port: an unsolicited packet is dropped.
#   hard   MASQUERADE --random-fully: a new random public port for every
#          destination (endpoint-dependent mapping, "symmetric NAT"). What STUN
#          reports is not the port a peer will see.
#   fwd    like easy, plus a port forward: UDP $FWD_PORT on the WAN goes to
#          $CLIENT. What a router does after a UPnP/NAT-PMP/PCP request, or
#          after you add the rule by hand. Unsolicited packets get in.
#   noudp  like easy, but all UDP from the LAN is dropped: no WireGuard over
#          UDP and no STUN. Only TCP gets out (DERP over HTTPS).
#
# RELAY_DELAY (default 20ms, 0 to disable) delays what goes to the relay.
# ROUTER_INPUT=accept leaves the router's own INPUT open, to reproduce the
# failure described in apply().
#
#   nat.sh serve        apply $NAT_MODE and stay in the foreground
#   nat.sh set <mode>   switch mode on a running router
#   nat.sh show         rules and current mode
set -eu

wan_if() { ip -4 route show default | awk '{print $5; exit}'; }

apply() {
  mode=$1
  wan=$(wan_if)
  iptables -t nat -F POSTROUTING
  iptables -t nat -F PREROUTING
  iptables -F FORWARD
  iptables -F INPUT
  # Like a home router: nothing unsolicited reaches the router itself from the
  # WAN. Without this, a peer's first probe is accepted locally, its conntrack
  # entry is confirmed, and it collides with the mapping the LAN client needs
  # next: Linux then picks another public port and hole punching fails.
  # Measured in this lab; see the lab page, docs/labs/mesh-vpn-nat-traversal.md.
  if [ "${ROUTER_INPUT:-drop}" = drop ]; then
    iptables -A INPUT -i lo -j ACCEPT
    iptables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
    iptables -A INPUT -i "$wan" -j DROP
  fi
  iptables -P FORWARD DROP
  iptables -A FORWARD -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
  case "$mode" in
    easy)  iptables -t nat -A POSTROUTING -s "$LAN" -o "$wan" -j MASQUERADE ;;
    hard)  iptables -t nat -A POSTROUTING -s "$LAN" -o "$wan" -j MASQUERADE --random-fully ;;
    fwd)   iptables -t nat -A POSTROUTING -s "$LAN" -o "$wan" -j MASQUERADE
           iptables -t nat -F PREROUTING
           iptables -t nat -A PREROUTING -i "$wan" -p udp --dport "$FWD_PORT" -j DNAT --to-destination "$CLIENT:$FWD_PORT"
           iptables -A FORWARD -i "$wan" -p udp -d "$CLIENT" --dport "$FWD_PORT" -j ACCEPT ;;
    noudp) iptables -t nat -A POSTROUTING -s "$LAN" -o "$wan" -j MASQUERADE
           iptables -A FORWARD -s "$LAN" -p udp -j DROP ;;
    *) echo "unknown mode: $mode (easy | hard | fwd | noudp)" >&2; exit 2 ;;
  esac
  iptables -A FORWARD -s "$LAN" -o "$wan" -j ACCEPT
  # The relay is "far away": packets towards it wait RELAY_DELAY at this
  # router's WAN egress. A direct path between the two routers does not.
  tc qdisc del dev "$wan" root 2>/dev/null || true
  if [ "${RELAY_DELAY:-20ms}" != 0 ]; then
    # 4 bands, everything to band 1 unless the filter sends it to band 4.
    tc qdisc add dev "$wan" root handle 1: prio bands 4 priomap 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0
    tc qdisc add dev "$wan" parent 1:4 handle 40: netem delay "${RELAY_DELAY:-20ms}"
    tc filter add dev "$wan" parent 1: protocol ip u32 match ip dst "${RELAY_IP:-172.30.0.10}/32" flowid 1:4
  fi
  # Old mappings would survive the switch and hide the new behaviour.
  conntrack -F >/dev/null 2>&1 || true
  echo "$mode" > /run/nat-mode
  echo "nat $(hostname): mode=$mode lan=$LAN wan=$wan"
}

case "${1:-}" in
  serve) apply "${NAT_MODE:-easy}"; exec sleep infinity ;;
  set)   apply "${2:?mode}" ;;
  show)  echo "mode=$(cat /run/nat-mode)"; iptables -S INPUT; iptables -S FORWARD
         iptables -t nat -S POSTROUTING; tc qdisc show dev "$(wan_if)" ;;
  *) echo "usage: nat.sh serve | set <easy|hard|fwd|noudp> | show" >&2; exit 2 ;;
esac
