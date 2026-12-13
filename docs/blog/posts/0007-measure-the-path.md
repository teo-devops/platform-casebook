---
title: "Measure the path, not the reachability"
date: 2026-12-13
slug: measure-the-path
series: platform-casebook
part: 7
case: "0006"
categories:
  - Networking
  - Security
---

# Measure the path, not the reachability

*Part 7 of the platform-casebook series.*

A mesh VPN almost always works. In my lab, two of its nodes reached each other with UDP
blocked and behind two hard NATs. What changes is the path: directly, at under 1 ms
in my lab, or through a relay, at 41 ms with the relay 20 ms away from each router. I measured
nine network scenarios, three runs each, with real Tailscale nodes in containers. Direct paths
appeared in 3 of them. In the other 6 everything worked, and every packet took the detour.

<!-- more -->

![Nine scenarios: only easy/easy with a closed router input, and the port-forward scenarios, went direct](../../cases/0006-nat-traversal-lab/diagrams/scenario-matrix.svg)

## Reachability hides the answer

In every relayed scenario, `ping` worked and SSH worked. If the test is "can I reach it?", all
nine scenarios pass. The question that matters for an operator is which way the packets go, and
two commands answer it: `tailscale ping <peer>` prints `via DERP(...)` or `via <ip:port>`, and
`tailscale status` shows `relay` or `direct` for each peer.

There is a trap: the direct path is only negotiated when there is traffic. A status read right
after start-up shows the relay for everyone. The lab sends a ping every second and waits up to
30 s for the first direct pong. When a path went direct, it took 4–5 s.

## One hard NAT is enough to stay on the relay

A "hard" NAT gives a connection a new public port for every destination, so the port a peer
learned is not the port it will see. Some mobile carriers and office firewalls behave like this.

| Side A | Side B | Direct runs |
|---|---|---|
| easy | easy | 3 of 3 |
| easy | hard | 0 of 3 |
| hard | easy | 0 of 3 |
| hard | hard | 0 of 3 |
| UDP blocked | easy | 0 of 3 |

With UDP blocked, `tailscale netcheck` reports `UDP: false` and the relay carries everything over
HTTPS. It still works.

## One forwarded port turns a hard peer direct, with a caveat

The router on one side can forward the node's UDP port (41641 by default) to the node: by hand,
or because the node asked for it over UPnP, NAT-PMP or PCP. With the forward on the side that
starts the traffic, the path went direct against a hard NAT in 13 runs out of 13. With it on the
other side, 5 out of 5 run back to back, but only 5 of 13 when that scenario ran right after the
forwarded side's NAT had been hard: the peer kept trying a port from the old behaviour for more
than 30 s.

So the forward works, and "my network just changed" is a reason to check the path again from
both ends.

## What to take to your own platform

1. List the networks your operators actually connect from.
2. Predict each one, in writing: direct or relay, and why.
3. Measure with traffic flowing: `tailscale ping`, not `ping`.
4. Write down what the relay costs from the networks that cannot go direct.
5. If the operator's sessions keep landing on the relay, one UDP port forwarded to the node that
   terminates the mesh at home is the change with the smallest exposure. It goes in the
   inventory, with the node it points to.

The lab that produced these numbers runs with one command: [mesh VPN NAT
traversal](../../labs/mesh-vpn-nat-traversal.md).

Full case, written as an audit report: [Case 0006](../../cases/0006-nat-traversal-lab/README.md).
