# Lab · Mesh VPN NAT traversal, measured in containers

Two real Tailscale nodes, each behind its own Linux NAT router, and a self-hosted
coordination server with a relay (Headscale). The routers switch between NAT
behaviours and the lab measures whether the nodes talk **directly** or **through the
relay**, how long the direct path takes, and what the relay costs.

No Tailscale account, nothing installed on the host: everything runs in containers.
Explained in [docs/labs/mesh-vpn-nat-traversal.md](../../docs/labs/mesh-vpn-nat-traversal.md);
written up as [case 0006](../../docs/cases/0006-nat-traversal-lab/README.md).

```
                    "internet" 172.30.0.0/24
   ┌─────────────────────────┬──────────────────────────┐
 nat-a 172.30.0.21     headscale 172.30.0.10      nat-b 172.30.0.22
   │                   coordination + DERP (:443)       │
   │                   + STUN (:3478/udp)               │
 lan-a 10.10.1.0/24 (internal)                     lan-b 10.10.2.0/24 (internal)
   │                                                    │
 client-a 10.10.1.10  ◄──── direct, or via DERP? ────►  client-b 10.10.2.10
```

## Requirements

Docker with Compose v2, `/dev/net/tun`, `openssl`, `python3` and `make`. About 300 MB
of images: `tailscale/tailscale:v1.106.5`, `headscale/headscale:v0.29.8`, `alpine:3.22`.
The subnets `172.30.0.0/24`, `10.10.1.0/24` and `10.10.2.0/24` must be free on the host.

## Run it

```sh
make                          # certificates, containers, both nodes joined, the matrix once
make matrix ROUNDS=3          # the matrix again, three rounds: results/matrix-<date>.md
make scenario A=easy B=hard   # one scenario; INPUT=accept|drop (default drop)
make shell C=client-a         # a shell in a container (tailscale status, netcheck, ping…)
make down                     # remove containers and networks
make clean                    # down, and remove the lab certificates
```

## Router modes (`nat/nat.sh`)

| Mode | What it does | What it stands for |
|---|---|---|
| `easy` | `MASQUERADE`: keeps the source port when it can | an ordinary home router |
| `hard` | `MASQUERADE --random-fully`: a new public port per destination | symmetric NAT, some carrier-grade NATs and corporate firewalls |
| `fwd` | `easy` plus a forward of UDP 41641 to the node | a router after a UPnP, NAT-PMP or PCP request, or a rule added by hand |
| `noudp` | `easy`, but all UDP from the LAN is dropped | guest or office networks that only let TCP out |

The third value of each scenario is what the router does with unsolicited packets
addressed **to itself** (its `INPUT` chain): `drop`, like a home router, or `accept`.
`RELAY_DELAY` (default `20ms`) delays what each router sends to the relay.

## How `scripts/scenario.sh` measures

1. Applies the modes to both routers, flushes conntrack, restarts both `tailscaled`.
2. Reads `UDP` from `tailscale netcheck` on each node.
3. Runs `tailscale ping -c 1` every second for up to 30 s (`WAIT`) and stops at the
   first pong that arrives by `ip:port` instead of by DERP.
4. Takes the median of 10 pings over whichever path won.

The scenarios run in a fixed order, and the order matters for `hard`/`fwd`: see the
lab page.

## Limits

A Docker bridge (no loss, no jitter, no IPv6); no UPnP, NAT-PMP or PCP on the routers;
a single STUN server, so `MappingVariesByDestIP` stays blank; one relay; Headscale
instead of Tailscale's own coordination server; peer relays not tested. The
certificates come from a lab-only CA, valid for 30 days.
