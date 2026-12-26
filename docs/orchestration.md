# Orchestration: OpenClaw, not Clawix

The user asked to evaluate two candidate orchestration frameworks for PiCarSwarm's team-level "brain" — **[OpenClaw](https://github.com/openclaw/openclaw)** and **[Clawix](https://github.com/ClawixAI/clawix)** (note: the correct org is `ClawixAI`, not `AIClawix`) — and install whichever fits better. Short answer: **OpenClaw**. Reasoning below.

## What each one actually is

| | OpenClaw | Clawix |
|---|---|---|
| **Pitch** | Self-hosted, multi-channel, agent-native framework | "Kubernetes for AI agents" — multi-agent platform with RBAC/token governance |
| **Runtime** | Node.js (24.x/26.x) | Node.js + **Docker Compose** + **PostgreSQL 16** + **Redis 7** |
| **Min hardware (official)** | 2+ core CPU, 4GB RAM, 20GB disk | Not specified; scales with container count — in practice needs enough RAM for Postgres + Redis + a container pool on top of Node |
| **Designed for** | Connecting LLMs to tools/messaging surfaces; has its own documented "swarm" pattern — coordinator Pi + worker Pis, health checks, task redistribution | Team collaboration on **chat-channel** agent workflows (Telegram/WhatsApp/Slack) with per-tenant container isolation |
| **Explicitly NOT for** | — | Real-time robotics or IoT edge control (this is Clawix's own project framing, not a guess) |
| **Precedent on this exact hardware** | Yes — there are existing "OpenClaw swarm on a Raspberry Pi rack" cluster guides | None found |

## Why OpenClaw wins for this project

1. **It already speaks this project's vocabulary.** OpenClaw's own swarm docs describe a coordinator node that health-checks workers and redistributes work, and `coordinator.py` in this repo was *already* written against that same coordinator/worker, race/all-style mental model before this comparison was done. Adopting OpenClaw is picking up a framework that matches the design already in place, not bending the design to fit a framework.
2. **It fits a Pi 4/5.** 4GB RAM / 2+ cores is within a Pi 4/5's budget. Clawix's mandatory Postgres + Redis + Docker Compose stack is realistically a server/NAS workload, not something you want fighting a race car's own Pi for RAM and I/O latency.
3. **Clawix says itself it isn't built for this.** Its own project framing is multi-tenant chat-channel agent orchestration with RBAC and token governance — solving "which of our company's Slack bots gets to run" problems, not "which of two go-karts should yield." Nothing about that problem is this project's problem.
4. **Lower blast radius for the safety boundary.** OpenClaw's simpler, single-process-ish footprint is easier to keep firmly on the "suggestion" side of the suggestion/command boundary described in `docs/architecture.md`. A heavier platform with its own container orchestration and persistence layer is a bigger thing to audit for "does this ever call `drive()` directly" — and the whole point of this project is that it must never be able to.

## Where OpenClaw sits in the stack

**OpenClaw never talks to a motor.** It runs on the coordinator node (could be a third Pi, a laptop, or even one of the two car Pis if resources allow) and is only ever allowed to produce the same thing a human or a Python script could: a `TeamDirective` suggestion, handed to the *existing*, unchanged `Coordinator`/`CarAgent` code in this repo.

```
   Human (voice/chat) ──► OpenClaw agent ──► orchestration/openclaw_tool.py ──► Coordinator.tick()
                           (reasoning,          (the ONLY bridge:                      │
                            "which strategy      a plain function call,                ▼
                            makes sense now?")   no magic)                    CarAgent.receive()
                                                                                        │
                                                                              validate() / safety_check()
                                                                              (pure Python, zero OpenClaw,
                                                                               zero LLM — unchanged)
                                                                                        │
                                                                                        ▼
                                                                                     drive()
```

Concretely, `orchestration/openclaw_tool.py` in this repo is a **tool definition** meant to be registered with an OpenClaw agent (see OpenClaw's own tool/AGENTS.md docs for the exact registration mechanics once there's a real OpenClaw instance to register it against) — it exposes one function, `suggest_strategy(reason: str) -> str`, that an OpenClaw agent can call to pick `"race"`/`"formation"`/`"split"` and have it handed straight to `Coordinator.tick()`. That's the entire surface area OpenClaw is given. It cannot bypass `CarAgent`'s own validator or safety check, because nothing about `CarAgent.receive()` changed to accommodate it.

## Installing OpenClaw (coordinator node only — not on the cars)

This is the real install path per OpenClaw's own docs, for whichever Pi 4/5 (or laptop) will run as the coordinator — **not** something that needs to run on each car's own Pi:

```bash
# Node 24.x (24.22.1+) or 26.x (26.1.0+) required
node --version

git clone https://github.com/openclaw/openclaw.git
cd openclaw
pnpm install
pnpm build
```

Then point an OpenClaw agent's tool config at `orchestration/openclaw_tool.py` (exact config syntax depends on the OpenClaw version at install time — check that clone's own `docs/` rather than trusting this file to stay current).

## Status

- ✅ Framework chosen (OpenClaw) and rationale documented
- ✅ The one integration seam defined (`orchestration/openclaw_tool.py`, a single plain function)
- ⬜ Not actually installed/run anywhere yet — no coordinator hardware exists yet to install it on
- ⬜ OpenClaw's exact tool-registration config (depends on the installed version — intentionally deferred rather than guessed)
