# Case 0006 · Measuring when a mesh VPN goes direct: one firewall rule on the router turned a direct path into a relayed one

**Who this is for:** platform engineers and homelab builders who are about to put a mesh VPN (Tailscale, Headscale or anything built on WireGuard with NAT traversal) in front of their admin access, and want to know when traffic will flow directly and when it will go through a relay. You do not need to have used Tailscale.
**What you need first:** what a NAT router does, and what a UDP port is. Every other term is explained where it first appears and in the [glossary](#glossary).

**Type:** lab investigation before adopting a tool · **Stack:** Tailscale 1.106.5, Headscale 0.29.8, Linux iptables and conntrack, Docker · **Outcome:** 9 network scenarios measured 3 times each, plus 10 more runs of each of the 2 port-forward scenarios; direct paths in 3 of the 9 scenarios; a relayed path at 41 ms against under 1 ms direct; one router rule, unrelated to the NAT type, made a direct path disappear in 3 runs out of 3.

Training handout with all diagrams: [guide.html](guide.html).

!!! tip "Read next"
    **Blog posts from this case:**
    [The router decided, not the NAT](../../blog/posts/0006-the-router-decided.md) ·
    [Measure the path, not the reachability](../../blog/posts/0007-measure-the-path.md)

    **Labs:** [Mesh VPN NAT traversal, measured in containers](../../labs/mesh-vpn-nat-traversal.md)

---

## 1. Executive summary

Admin access to a homelab (two virtualization nodes, a small Kubernetes cluster and a cloud VM) was going to move to a mesh VPN: every device gets a private address, nothing is exposed on the router, and traffic flows directly between devices when the networks allow it, or through a relay when they do not. Whether it flows directly matters: the relay adds a detour to every packet, and the operator works through it.

The vendor documentation explains the theory well. It does not say which of *your* networks will go direct. So before rolling anything out, the question was measured: two real Tailscale nodes, each behind its own Linux NAT router, with a self-hosted coordination server and relay (Headscale), all in containers, under 9 network scenarios.

![Two Tailscale nodes behind two NAT routers, with a direct path between the routers and a relayed path through the coordination server](diagrams/lab-topology.svg)

- **The risk:** assuming "both sides are normal home routers, so it will go direct", and finding out in production that every session crosses a relay, with no idea why.
- **What the lab found:** direct paths in 3 scenarios out of 9. The surprise was not the NAT type. With two "easy" NATs, a single setting on the routers decided the result: when the router **accepted** unsolicited packets addressed to itself, the nodes stayed on the relay in 3 runs out of 3; when it **dropped** them, they went direct in 4–5 s, in 3 runs out of 3.
- **The mechanism**, read from the router's connection-tracking table: an early probe from the other side, accepted by the router, reserves exactly the public port the local node needs next. Linux gives the node another port and the peer's packets stop matching (§4.3).
- **The decision:** a mesh VPN for admin access; the home router drops unsolicited input from the internet, and that is checked, not assumed; one UDP port is forwarded to the single node that terminates the mesh at home, only if measurements on real networks show peers stuck on the relay ([ADR](decisions/0001-operator-access-mesh-vpn.md)).
- **What was validated:** a forwarded port on one side gave a direct path even against a "hard" NAT on the other side (13 runs out of 13 with the forward on the node that starts the traffic; 5 out of 5, back to back, with the forward on the other node).
- **Residual risk, accepted and written down:** the lab is a Docker bridge, with no loss, no IPv6 and no UPnP. It explains behaviour; it does not predict a given mobile carrier or office network. Those are measured on real devices next.

---

## 2. Situation

| | Before | After |
|---|---|---|
| Admin access from outside | SSH opened to the operator's IP, per server | A mesh VPN; nothing listening on the router |
| What decides direct or relayed | "It should go direct" | A measured matrix of 9 scenarios, and the reason for each result |
| Home router | Not looked at | Unsolicited input from the internet dropped, checked; a forwarded UDP port held in reserve |
| Cost of the relay | Unknown | 41–42 ms with a relay 20 ms away, against under 1 ms direct, in the same lab |

## 3. Constraints

1. **No vendor account in the test.** The lab had to run anywhere, so the coordination server is Headscale (an open-source implementation) and the nodes are the official Tailscale client.
2. **Nothing installed on the workstation.** Everything runs in containers; the only host requirement is Docker with `/dev/net/tun`.
3. **Real software, simulated networks.** The routers are Linux with iptables, the most common software NAT, configured several ways. The internet is a Docker bridge.
4. **Every claim either measured or quoted.** The theory comes from Tailscale's documentation (Appendix A); every result comes from the lab and is reproducible with one command.

---

## 4. Analysis

### 4.1 What decides the path

A mesh VPN of this kind has three pieces. A **coordination server** hands every node the others' public keys and the addresses where they were last seen; user traffic never goes through it. A **relay** (Tailscale calls it DERP) forwards packets that are already encrypted end to end and cannot read them; it works over HTTPS, so it gets through almost anything. And the nodes themselves try to open a **direct path**: both send UDP packets to each other's public address at the same time, so that each NAT sees an outgoing packet and lets the answer in. That last step is what fails or succeeds depending on the networks.

Three properties of a NAT matter:

- **Mapping.** An "easy" NAT gives a connection the same public port whoever it talks to. A "hard" (symmetric) NAT gives a new public port for every destination, so the port a peer learned is not the port it will see.
- **Filtering.** Most NATs only let in packets from an address the inside has already sent to. Sending at the same time is how two such NATs meet.
- **UDP at all.** Some networks block outgoing UDP. Then only the relay is left.

### 4.2 The matrix

Each scenario starts clean: new router rules, connection tracking flushed, both clients restarted. A ping runs every second for 30 s and the first pong that arrives directly ends the wait; then 10 pings measure the latency of whichever path won. The routers delay what they send to the relay by 20 ms, so the relay is visibly further away than the other node.

![Nine scenarios: only easy/easy with a closed router input, and the port-forward scenarios, went direct](diagrams/scenario-matrix.svg)

| nat-a | nat-b | Router input | Direct runs | Time to direct | Median RTT |
|---|---|---|---|---|---|
| easy | easy | drop | 3 of 3 | 4–5 s | under 1 ms |
| easy | easy | **accept** | **0 of 3** | — | 41–42 ms |
| easy | hard | drop | 0 of 3 | — | 41–42 ms |
| hard | easy | drop | 0 of 3 | — | 41–42 ms |
| hard | hard | drop | 0 of 3 | — | 41–42 ms |
| fwd | hard | drop | 13 of 13 | 4–5 s | under 1 ms |
| hard | fwd | drop | 5 of 13 in matrix order; 5 of 5 back to back | 0 s | under 1 ms |
| UDP blocked | easy | drop | 0 of 3 | — | 41–42 ms |
| UDP blocked | UDP blocked | drop | 0 of 3 | — | 41–42 ms |

The `fwd` rows were run 13 times each (the 3 rounds of the matrix plus 10 more). The hard/fwd result depended on what ran before it. Run back to back, it went direct 5 times out of 5, at the first ping. Run right after fwd/hard, when router B had just been hard, it went direct only in 5 runs out of 13. In a failed run, router A's connection-tracking table showed node A sending to `172.30.0.22:12730` (a port router B had handed out while it was hard) and never to the forwarded `172.30.0.22:41641`. Restarting both clients was not enough to drop that stale address within 30 s. Where it was kept (the coordination server or the client) was not determined.

`fwd` is an easy NAT plus a port forward of UDP 41641 (the client's WireGuard port) to the node: what a router does after a UPnP, NAT-PMP or PCP request, or when the rule is added by hand. In every relayed scenario the relay carried the traffic without interruption: the nodes always reached each other, only slower.

### 4.3 Why a router rule beat the NAT type

The first run of the easy/easy scenario was expected to go direct, and went through the relay. The routers' connection-tracking tables showed why. Router A held this entry, for a packet from router B that arrived before A had sent anything to that address:

```
udp src=172.30.0.22 dst=172.30.0.21 sport=45952 dport=54112 [UNREPLIED]
    src=172.30.0.21 dst=172.30.0.22 sport=54112 dport=45952
```

The packet was addressed to the router itself, and the router's own input chain accepted it, so Linux **confirmed** the entry. Its reply direction is exactly the tuple node A needs a moment later to talk to B from public port 54112. When node A sends, the NAT finds the tuple taken and picks another source port. B, meanwhile, had suffered the same collision on its side and was sending from 45952 instead of the 53340 it had announced. Each side kept knocking on a door the other side no longer had.

![How an early probe accepted by the router itself collides with the mapping the router's own client needs](diagrams/conntrack-collision.svg)

A home router drops unsolicited input from the internet. A packet dropped by the input filter never gets its connection-tracking entry confirmed, so the port stays free, the node keeps it, and the next probes meet. One rule on each router (drop what arrives on the WAN interface unless it belongs to a known connection) turned 0 direct runs out of 3 into 3 out of 3, with the NAT itself unchanged.

### 4.4 Options for the home side

| Option | Direct against an easy peer | Direct against a hard peer | Exposure |
|---|---|---|---|
| Router drops unsolicited input (the home router default) | yes, 4–5 s | no | none |
| Router accepts unsolicited input (a hand-built Linux router, a permissive cloud gateway) | no | no | the router's own services |
| Drop input, plus one forwarded UDP port to the mesh node | yes | yes, from a clean start (§4.2) | one UDP port, to one node |
| Relay only (UDP blocked) | no | no | none; every packet takes the detour |

---

## 5. Decision

Recorded as [ADR 0001 · Operator access over a mesh VPN, with the router's WAN input closed and one UDP port forwarded](decisions/0001-operator-access-mesh-vpn.md).

**What it costs**

- A check on every router in the path: its input policy is part of the design, not a default to trust.
- When the port forward is added: one UDP port open on the home router, pointing at one node. It has to be kept in the inventory and removed if that node is replaced.
- A dependency on the relay for networks that block UDP or sit behind hard NAT without a forward on the other end; on those networks every admin session takes the detour.

---

## 6. Validation before production

| Question | Answer from the lab |
|---|---|
| Do two easy NATs go direct? | Yes, in 3 runs out of 3, after 4–5 s, if the routers drop unsolicited input. |
| Does the router's input policy matter if the NAT is the same? | Yes: accepting unsolicited input made it relay in 3 runs out of 3. |
| Does one hard NAT force the relay? | Yes, against a plain easy NAT: 0 direct runs out of 6 (easy/hard and hard/easy). |
| Does a port forward on one side fix a hard peer? | Yes, with one caveat. 13 runs out of 13 when the node that starts the traffic has the forward, and 5 out of 5 run back to back when the other node has it; but only 5 of 13 when that scenario ran right after the forwarded side's NAT had been hard (§4.2). |
| Does the mesh still work with UDP blocked? | Yes, over the relay (HTTPS): 41–42 ms, 3 runs out of 3; `tailscale netcheck` reports `UDP: false`. |
| What does the relay cost? | 41–42 ms median against under 1 ms direct, with the relay placed 20 ms away from each router. |

**Limits of the rehearsal.** A Docker bridge has no loss, no jitter and no IPv6; the routers do not speak UPnP, NAT-PMP or PCP, so Tailscale cannot ask them to open a port; there is a single STUN server, and `tailscale netcheck` left `MappingVariesByDestIP` blank in every run; Headscale stands in for Tailscale's own coordination server; peer relays, a newer Tailscale feature, were not tested.

---

## 7. Audit findings

| # | Pattern | What would have happened | Severity | Correction |
|---|---|---|---|---|
| F1 | Trusting a router's defaults without reading its input policy | A hand-built or cloud router that accepts unsolicited input keeps every peer on the relay, with nothing in the VPN's logs to explain it | High | Drop unsolicited input on the WAN side of every router you build; check it on the ones you buy (§4.3) |
| F2 | "Both sides are normal home routers" as a capacity plan | One peer on a hard NAT (some mobile carriers, some offices) is enough to put a session on the relay | Medium | Measure each network the operator actually uses; keep the port forward ready for the home side |
| F3 | Reading "it works" as "it is direct" | Every relayed scenario still worked, only slower; nobody notices until a large transfer or an interactive session crawls | Medium | Check the path, not reachability: `tailscale ping` shows `via DERP` or `via ip:port`, `tailscale status` shows `relay` or `direct` |
| F4 | Treating a test with no traffic as conclusive | The direct path is only negotiated when there is traffic; a status page read right after start-up shows the relay | Low | Send traffic first, then read the path (the lab pings every second and waits up to 30 s) |
| F5 | Assuming peers re-learn your address as soon as your network changes | After a router changed behaviour, the peer stayed on the relay in 8 of the 13 runs that followed; the failed run inspected showed it trying a port from the previous behaviour for more than 30 s | Low | After changing a router, check the path from both ends again; do not read the first minute as the result |

---

## 8. Execution

Nothing in production changed in this case: it is the measurement that comes before. The lab runs end to end with one command and is described in [the lab page](../../labs/mesh-vpn-nat-traversal.md):

```sh
make -C labs/mesh-vpn-nat-traversal        # certificates, containers, both nodes joined, matrix once
make -C labs/mesh-vpn-nat-traversal matrix ROUNDS=3
make -C labs/mesh-vpn-nat-traversal clean
```

The next step is the same measurement on real devices and networks (home, mobile data, a guest network), each one with a prediction written down before measuring.

---

## 9. A method you can reuse

1. **List the networks** your operators will connect from, and the routers in front of your servers.
2. **Predict** for each pair: direct or relayed, and why (mapping, filtering, UDP).
3. **Reproduce the doubtful pairs in a lab** before blaming the tool. The lab in this case takes one command.
4. **Measure the path, not the reachability:** `tailscale ping <peer>` with traffic flowing, and note `via DERP` or `via ip:port`.
5. **Read the router**, not only the NAT: input policy, port forwards, whether it offers UPnP, NAT-PMP or PCP (`tailscale netcheck` reports which ones it found).
6. **Write down the cost of the relay** you will live with on the networks that cannot go direct.

**Checklist for your own platform**

- [ ] Every router you build drops unsolicited input on its WAN interface.
- [ ] You know which of your operators' networks go direct, measured, not assumed.
- [ ] Any port forward to a mesh node is in the inventory, with the node it points to.
- [ ] Someone has watched `tailscale ping` say `via DERP` and knows what to do next.
- [ ] The relay's latency from your usual networks is written down.

---

## Appendix A · Further reading

- Tailscale, [How Tailscale works](https://tailscale.com/blog/how-tailscale-works): coordination server and data plane.
- Tailscale, [How NAT traversal works](https://tailscale.com/blog/how-nat-traversal-works): STUN, easy and hard NAT, sending at the same time.
- Tailscale, [DERP servers](https://tailscale.com/kb/1232/derp-servers): relays that forward already-encrypted traffic.
- Tailscale, [What firewall ports should I open?](https://tailscale.com/kb/1082/firewall-ports): UDP 41641 and HTTPS 443.
- Tailscale, [CLI reference](https://tailscale.com/kb/1080/cli): `netcheck` and `ping`.
- Headscale, [config-example.yaml for v0.29.8](https://github.com/juanfont/headscale/blob/v0.29.8/config-example.yaml): the embedded DERP and STUN server used in the lab.
- RFC 4787, [NAT Behavioral Requirements for Unicast UDP](https://www.rfc-editor.org/rfc/rfc4787): the standard vocabulary for mapping and filtering behaviour.

## Glossary

| Term | Meaning |
|---|---|
| Mesh VPN | A private network where every device talks to every other directly when it can, instead of through a central gateway. |
| Coordination server | The service that hands each node the other nodes' keys and last known addresses. It carries no user traffic. |
| Headscale | An open-source implementation of Tailscale's coordination server. |
| DERP | Tailscale's relay. It forwards packets that are already encrypted and cannot read them. |
| STUN | A protocol a node uses to ask "which public address and port do you see me at?". |
| NAT | Network address translation: the router rewrites private addresses to its public one. |
| Easy NAT | A NAT that keeps the same public port for a connection whoever it talks to (endpoint-independent mapping). |
| Hard NAT | A NAT that picks a new public port for each destination (endpoint-dependent mapping, "symmetric"). |
| Port forward | A router rule that sends packets arriving at one public port to one internal device. |
| conntrack | Linux connection tracking: the table that remembers each flow so replies can be translated back. |
| Input chain | The router's firewall rules for packets addressed to the router itself, not forwarded through it. |
| Hole punching | Both sides sending at the same time so that each NAT lets the other's packets in. |
