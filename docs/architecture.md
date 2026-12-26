# Architecture

## Hardware target: Raspberry Pi 4 or 5 — deliberately not the Jetson

`NvidiaCarRace` (a separate repo) is one Jetson Nano car. PiCarSwarm is a **different hardware line on purpose**: each car's on-board compute is a **Raspberry Pi 4 or 5**, chosen because:

- It's the board `robot-ai-one-junior`'s own lessons are built around (BuildHAT, camera lessons, etc.) — a team of cars should be approachable by the same students, not require a second, pricier SBC.
- A race *team* cares more about per-unit cost and "can we afford a fourth car" than about Jetson-class GPU inference — nothing in this project's current scope (distance-sensor safety checks, simple role-based coordination) needs a GPU.
- Pi 4/5's power draw and battery-life story is simpler for a small, fast-moving car than the Jetson's.

```
 Coordinator node (a Pi 4/5, or even a laptop — see docs/orchestration.md)
      │  TeamDirective suggestions, over the network (not yet implemented)
      ▼
 ┌─────────────────────┐   ┌─────────────────────┐
 │ Car A: Raspberry Pi  │   │ Car B: Raspberry Pi  │   ...one per car
 │  4 or 5              │   │  4 or 5               │
 │  ├─ drive HAT        │   │  ├─ drive HAT         │   (BuildHAT, or any
 │  ├─ distance sensor  │   │  ├─ distance sensor   │    Pi-compatible motor
 │  └─ CarAgent (local  │   │  └─ CarAgent (local   │    HAT — not fixed yet)
 │      validate+safety)│   │      validate+safety) │
 └─────────────────────┘   └─────────────────────┘
```

Each car's drivetrain/HAT isn't pinned down yet — `car_agent.py`'s `driver` is deliberately just "anything with `.read_distance()` and `.drive(role)`", the same pattern `rai1j` uses for `SimDriver`/`BuildHatDriver`/`C30DDriver`, specifically so this choice can be made per-car later without touching the coordination logic.

## The coordination model

See the README for the three strategies (`RACE`/`FORMATION`/`SPLIT`) and the core safety asymmetry: a `TeamDirective` is always a suggestion, never a command, and every car re-validates and re-safety-checks it locally before anything drives — same discipline as `rai1j`'s "AI suggests, code checks, robot acts," just with "AI" generalized to "AI, OR a teammate's coordinator, OR both."

```
 Coordinator  ──TeamDirective (suggestion)──►  CarAgent
                                                    │
                                                    ▼
                                        validate(): legal for THIS car?
                                                    │
                                                    ▼
                                        safety_check(): THIS car's own
                                        sensors okay with it, right now?
                                                    │
                                                    ▼ (only if both pass)
                                                 drive()
```

## Where an orchestration framework fits (and where it must not)

See **[`docs/orchestration.md`](orchestration.md)** for the full writeup, but the short version: a framework like OpenClaw is a good fit for the team-level "brain" sitting *above* `coordinator.py` — natural-language race commentary, deciding when to switch strategy, responding to a human's voice instruction — but it must never sit *between* `CarAgent.receive()` and the motors. That boundary is deliberate and is the whole reason this project borrows `rai1j`'s architecture rather than just wiring an agent framework straight to the drive HAT.

## Status

- ✅ Core coordination logic (`car_agent.py`, `coordinator.py`) — runnable in simulation (`sim/demo.py`)
- ✅ Orchestration framework choice made and documented (OpenClaw, not Clawix — see `docs/orchestration.md`)
- ⬜ Real network layer between a coordinator and physically separate Pi cars (not designed yet)
- ⬜ Drive HAT / motor driver choice per car (not pinned down — `driver` interface is ready for it)
- ⬜ Any real hardware at all — this is still a from-the-couch first draft, same as `NvidiaCarRace` started as
