# ADR 0001 · Operator access over a mesh VPN, with the router's WAN input closed and one UDP port forwarded

- **Status:** accepted
- **Date:** 2026-12
- **Case:** [0006](../README.md)

## Context

- Admin access to the homelab and to a cloud VM has to work from home, mobile data and networks the operator does not control, without opening SSH or management ports to the internet.
- A mesh VPN gives every device a private address and tries a direct path first, falling back to a relay. The relay works almost everywhere, but adds a detour to every packet: 41–42 ms against under 1 ms direct in the lab, with the relay 20 ms away from each router.
- The lab showed that the result depends on the routers as much as on the NAT type: two easy NATs went direct in 3 runs out of 3 only when the routers dropped unsolicited input; with the routers accepting it, 0 out of 3. One hard NAT against a plain easy NAT gave 0 direct runs out of 6.
- A forwarded UDP port on one side gave a direct path even against a hard NAT: 13 of 13 runs with the forward on the side that started the traffic, 5 of 5 back to back with it on the other side.

## Options

1. **SSH open to the operator's IP on every server.** No relay, no new tool. Exposure: one port per server on the internet; breaks whenever the operator's IP changes.
2. **Mesh VPN, routers as they come.** No router work. Exposure: none. Risk: a router that accepts unsolicited input keeps every peer on the relay, with nothing in the VPN to explain it.
3. **Mesh VPN, router input checked closed.** One check per router. Exposure: none. Direct against easy peers; relayed against hard ones.
4. **Option 3, plus one UDP port forwarded to the node that terminates the mesh at home.** One router rule, kept in the inventory. Exposure: one UDP port, to one node. Direct even against hard peers in the lab.

## Decision

Option 3 now, and option 4's port forward added only when measurements on real networks show the operator's sessions stuck on the relay.

## Consequences

- Positive: no management port on the internet; the path each network takes is predicted, measured and explained; the relay keeps everything reachable when the direct path fails.
- Negative: on networks with blocked UDP or a hard NAT, every session takes the relay's detour until the port forward is added; a port forward, once added, is one more open port to keep track of.
- Required: every router built for the homelab drops unsolicited input on its WAN interface, and that is checked when it is built or replaced; the path from each of the operator's usual networks is measured with `tailscale ping` and written down; any port forward is in the inventory with the node it points to, and is removed with that node.
