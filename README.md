# PiCarSwarm

Coordinating a **team of Pi-based cars** to race against another team — borrowing OpenClaw's swarm-orchestration vocabulary (coordinator + workers, `race`/`all`-style strategies) for the team-level decisions, and [`robot-ai-one-junior`](https://github.com/HKKoho/robot-ai-one-junior)'s safety discipline (AI suggests, code checks, robot acts) for keeping every individual car safe regardless of what the team coordinator says.

## The core idea

A coordinator telling a car what to do is **exactly as untrustworthy as an AI telling a robot what to do** — which is the whole premise `robot-ai-one-junior`'s `rai1j` architecture is built around. So this project applies the same fix at the team level:

```
 Coordinator ("swarm" brain, OpenClaw-style)
      │  TeamDirective (a SUGGESTION: role + instruction + reason)
      ▼
 CarAgent (runs on each physical car)
      │
      ├─► validate():     is this role even legal for THIS car's hardware?
      ├─► safety_check():  does THIS car's own, real-time sensor agree it's safe, right now?
      │
      ▼ (only if both pass)
   drive()
```

A coordinator that's confused, lagging behind, or just wrong can make the team slower or less coordinated. **It cannot make a single car do something its own local safety layer would refuse** — same asymmetry as "the AI's output never reaches the hardware directly," just extended to "a teammate's output never reaches the hardware directly either."

## Hardware: Raspberry Pi 4 or 5 per car — not Jetson

This is a deliberately different hardware line from `NvidiaCarRace` (one Jetson Nano car). Each car here runs on a **Raspberry Pi 4 or 5** — the same board `robot-ai-one-junior`'s own lessons already use, kept cheap enough that "a fourth car for the team" is a realistic ask. See [`docs/architecture.md`](docs/architecture.md) for the full hardware writeup.

## Orchestration: OpenClaw, not Clawix

Evaluated both candidates named for this project — **OpenClaw** and **Clawix** (`github.com/ClawixAI/clawix`, not `AIClawix`) — and picked **OpenClaw**: it's Node-only (no mandatory Docker/Postgres/Redis like Clawix needs), fits a Pi 4/5's 4GB-RAM budget, already has its own documented coordinator/worker "swarm" pattern that matches this project's `race`/`formation`/`split` vocabulary, and — critically — Clawix's own project framing says it's *not* built for real-time/IoT edge control, which is exactly the category this project is in. Full comparison and the integration boundary (OpenClaw only ever produces a *suggestion*, same as everything else here) in [`docs/orchestration.md`](docs/orchestration.md).

## Strategies (borrowed from OpenClaw's own naming)

| Strategy | Idea | Like OpenClaw's... |
|---|---|---|
| `RACE` | Whichever car has the clearest path leads; the other yields | `Promise.race()` |
| `FORMATION` | Both cars get the same directive, move together | `Promise.all()` |
| `SPLIT` | No team coordination — each car decides alone from its own sensors | the fallback when the team link itself can't be trusted |

## Try it now — no hardware needed

```bash
python3 sim/demo.py
```

This runs all three strategies against two simulated cars with scripted (but changing) distance readings, so you can watch:
- `RACE` correctly swap which car is "leading" partway through, exactly when the other car's clearance overtakes it
- a car assigned `lead` get **blocked by its own safety check** anyway, when its sensor disagrees with the coordinator's (necessarily slightly stale) view of the world — the whole point of this design

## Status: first draft

This is a rough first draft of the *concept*, not a finished product:

- `car_agent/car_agent.py` — per-car local brain (validator + safety check), independent of any real driver. Swap in a real one (e.g. a BuildHAT-based driver, matching `robot-ai-one-junior`'s own primitives) once there's real hardware.
- `coordinator/coordinator.py` — the three strategies above, currently calling each car directly (in-process) rather than over a real network.
- `sim/demo.py` — the runnable, no-hardware proof of concept above.
- `orchestration/openclaw_tool.py` — the one, narrow bridge an OpenClaw agent would call through to suggest a strategy (see `docs/orchestration.md`). Not wired to a real OpenClaw instance yet — there's no coordinator hardware to run one on.
- **Not yet designed**: the actual network layer between a coordinator and 2+ *physically separate* Pi cars (WebSocket? MQTT? plain HTTP polling?), what "another team" actually looks like in a real race (a second, independent coordinator?), and how `FORMATION`'s safety check should really work (see the demo's own printed note about this gap).

## Related

- [`HKKoho/robot-ai-one-junior`](https://github.com/HKKoho/robot-ai-one-junior) — where the "AI suggests, code checks, robot acts" pattern this project borrows from actually lives (`rai1j/`), along with the single-car hardware lessons (ROS+C30D, camera+LiDAR fusion).
- [`HKKoho/NvidiaCarRace`](https://github.com/HKKoho/NvidiaCarRace) — a separate, related project: one Jetson-based car (not a team), focused on voice-activated instructions.
