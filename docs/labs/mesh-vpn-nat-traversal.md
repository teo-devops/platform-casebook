# Lab · Mesh VPN NAT traversal, measured in containers

**Who this is for:** anyone about to rely on a mesh VPN (Tailscale, Headscale, WireGuard with NAT traversal) for admin access, who wants to see when it goes direct and when it takes the relay.
**What you need first:** Docker with Compose v2 and `/dev/net/tun`, `openssl`, `python3`, `make`, ~300 MB of images, ~15 minutes for the full matrix. No Tailscale account. Code: [`labs/mesh-vpn-nat-traversal`](https://github.com/teo-devops/platform-casebook/tree/main/labs/mesh-vpn-nat-traversal).

## What it reproduces

Two Tailscale 1.106.5 nodes, each behind its own router (Alpine 3.22, iptables), on two internal Docker networks whose only way out is that router. A third container runs Headscale 0.29.8 as the coordination server, with its embedded relay (DERP, over HTTPS with a lab-only CA) and STUN server. Each router delays what it sends to the relay by 20 ms, so a relayed path is visibly longer than a direct one.

Each router can be `easy` (`MASQUERADE`), `hard` (`MASQUERADE --random-fully`, a new public port per destination), `fwd` (easy plus a forward of UDP 41641 to its node) or `noudp` (easy, with all UDP from the LAN dropped), and can `drop` or `accept` unsolicited packets addressed to itself.

## Run it

```bash
git clone https://github.com/teo-devops/platform-casebook && cd platform-casebook/labs/mesh-vpn-nat-traversal
make                       # certificates, containers, both nodes joined, the matrix once
make matrix ROUNDS=3
make clean
```

Measured on a laptop (2026-12-13), 3 rounds of the matrix plus 10 more runs of each `fwd` scenario:

| nat-a | nat-b | Router input | Direct runs | Time to direct | Median RTT |
|---|---|---|---|---|---|
| easy | easy | drop | 3 of 3 | 4–5 s | under 1 ms |
| easy | easy | accept | 0 of 3 | — | 41–42 ms |
| easy | hard | drop | 0 of 3 | — | 41–42 ms |
| hard | easy | drop | 0 of 3 | — | 41–42 ms |
| hard | hard | drop | 0 of 3 | — | 41–42 ms |
| fwd | hard | drop | 13 of 13 | 4–5 s | under 1 ms |
| hard | fwd | drop | 5 of 13 in matrix order; 5 of 5 back to back | 0 s | under 1 ms when direct |
| noudp | easy | drop | 0 of 3 | — | 41–42 ms |
| noudp | noudp | drop | 0 of 3 | — | 41–42 ms |

## Questions it answers

- **Do two easy NATs go direct?** Yes, if the routers drop unsolicited input: 3 of 3. If they accept it, no: 0 of 3. The router's conntrack table shows why ([case 0006 §4.3](../cases/0006-nat-traversal-lab/README.md)).
- **Does one hard NAT force the relay?** Against a plain easy NAT, yes: 0 of 6.
- **Does a port forward fix it?** Yes from a clean start. In matrix order, `hard`/`fwd` runs right after `fwd`/`hard`, and the node behind the hard NAT kept trying a port router B had handed out while it was hard: 5 of 13. Run it on its own with `make scenario A=hard B=fwd`.
- **What does the relay cost?** 41–42 ms against under 1 ms, with the relay 20 ms from each router (`RELAY_DELAY`).

## What it does not prove

A Docker bridge has no loss, jitter or IPv6. The routers do not speak UPnP, NAT-PMP or PCP, so Tailscale cannot ask them for a port. With a single STUN server, `tailscale netcheck` leaves `MappingVariesByDestIP` blank. Headscale stands in for Tailscale's coordination server, and peer relays are not tested. The lab explains behaviour; it does not predict a particular carrier or office network.
