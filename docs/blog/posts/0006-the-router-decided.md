---
title: "The router decided, not the NAT"
date: 2026-12-13
slug: the-router-decided
series: platform-casebook
part: 6
case: "0006"
categories:
  - Networking
  - Security
---

# The router decided, not the NAT

*Part 6 of the platform-casebook series.*

I was moving my homelab's admin access to a mesh VPN, and wanted to know when traffic would go
directly between devices and when it would take the relay. So I built a lab: two real Tailscale
nodes, each behind its own Linux NAT router, with a self-hosted coordination server. The first
scenario was the easy one, two ordinary NATs, and it should have gone direct. It went through the
relay, at 41 ms instead of under 1 ms. The NATs were fine. What decided it was one rule on the
routers that has nothing to do with NAT: 0 direct runs out of 3 with it, 3 out of 3 without.

<!-- more -->

![How an early probe accepted by the router itself collides with the mapping the router's own client needs](../../cases/0006-nat-traversal-lab/diagrams/conntrack-collision.svg)

## A direct path needs both sides to send at the same time

A mesh VPN like Tailscale has a coordination server that tells each node where the others were
last seen, and a relay (DERP) that forwards packets it cannot read. Neither carries traffic if
the nodes can talk directly. To get there, both nodes send UDP packets to each other's public
address at the same time. Each NAT sees an outgoing packet and lets the answer in.

That only works if each node keeps the public port it announced. An "easy" NAT does: a
connection gets the same public port whoever it talks to. Linux `MASQUERADE` is an easy NAT. So
two of them should meet.

## The connection-tracking table showed a collision

They did not, and router A's connection-tracking table (`conntrack`) said why. It held an entry
for a packet from router B that had arrived *before* A had sent anything to B:

```
udp src=172.30.0.22 dst=172.30.0.21 sport=45952 dport=54112 [UNREPLIED]
    src=172.30.0.21 dst=172.30.0.22 sport=54112 dport=45952
```

That packet was addressed to the router itself, and the router's own input chain accepted it.
Accepting it made Linux confirm the entry. Its reply direction is exactly the tuple node A
needed a moment later: from public port 54112 to B. When node A sent, the NAT found the tuple
taken and picked another port. B had suffered the same collision and was sending from 45952
instead of the 53340 it had announced. Each side kept knocking on a door the other no longer had.

## One input rule fixed it, with the NAT unchanged

A home router drops what arrives from the internet unless it belongs to a known connection. A
packet dropped by the input filter never gets its conntrack entry confirmed, so the port stays
free. I added three rules to each router (accept loopback, accept established, drop the rest on
the WAN interface) and changed nothing else. The same two NATs went direct in 3 runs out of 3,
after 4–5 seconds.

| Routers' own input | Direct runs | Median round trip |
|---|---|---|
| accept | 0 of 3 | 41–42 ms (relay) |
| drop | 3 of 3 | under 1 ms |

The relay kept the nodes connected the whole time. Nothing failed. Every session was just
slower, and nothing in the VPN said why.

## What to take to your own platform

- **Read the input policy of every router you build.** A hand-built Linux router, a cloud VM
  doing NAT, a lab gateway: if it accepts unsolicited input on its WAN side, two nodes behind
  easy NATs can stay on the relay for good.
- **Debug the router, not only the tool.** The VPN's status showed `relay` and nothing else. The
  explanation was in `conntrack -L` on the router.
- **Measure before you assume.** The lab runs with one command, needs no account and installs
  nothing on the host: [mesh VPN NAT traversal](../../labs/mesh-vpn-nat-traversal.md).

Full case, written as an audit report: [Case 0006](../../cases/0006-nat-traversal-lab/README.md).
