# Spaceflight Simulation — Project Roadmap

# THIS IS NOT FOR OFFICIAL HAND IN, SHOULDN'T BE CONSIDERED TOWARDS NEA MARKING - AI USED TO CREATE ROADMAP, USED TO DETAIL FUTURE EXPANSION

This roadmap tracks the architecture, features, UI stages, physics upgrades, difficulty settings, and testing plan for the Python/Pyglet spaceflight simulation (`SummerProjectPy3`).

---

## Current Baseline (Completed)
- **Core 2D Physics (`Game.py`)**: `Vector2D`, `CelestialBody`, `Environment`, `Vessel`, `PhysicsEngine`.
- **Earth + Moon Patched Conics (SOI)**: Moon orbits Earth analytically; Moon SOI integrates in the Moon's reference frame so lunar orbits remain stable.
- **Trajectory Predictors**: Numerical preview (`1`) and analytical Keplerian conics (`2`), both relative to the active primary body.
- **Throttle Control**: `W` / `S` adjusts `vessel.throttle` in 5% increments (`0%–100%`), `UP` fires engine, HUD displays live throttle %.
- **State Management**: `Main.py`, `State_Manager.py` (`MENU` / `GAME`), `Menu.py` (Play, Settings, Help, Exit buttons).

---

## Phase 1 — Codebase Refactor & Cleanup
**Difficulty:** Easy (1.5/5)

Establish a clean module layout before adding major systems so `Game.py` does not grow unmanageable.

- [x] **Split `Game.py` into focused modules**:
  - `physics.py` — `Vector2D`, `CelestialBody`, `Environment`, `Vessel`, `Stage`, `PhysicsEngine`.
  - `camera.py` — `Camera` (panning, zoom bounds, follow target).
  - `Game.py` — game loop, input routing, active view switching, HUD coordination.
- [ ] **Fix existing input & state gaps**:
  - Reset `game.keys` whenever leaving `STATE_GAME` (prevents stuck `UP`/`LEFT`/`RIGHT` keys on `ESC`).
  - Clamp `time_warp` to safe min/max bounds (e.g., `1x` to `100,000x`).
  - Remove unused `key._3` placeholder (or assign it to a view/predictor mode).
  - Remove startup debug `print()` calls in `Main.py`.
  - Replace hardcoded `1920x1080` layout coordinates in `Menu.py` with `window.width` / `window.height`.

---

## Phase 2 — Fuel, Staging & Rocket Mechanics
**Difficulty:** Easy–Medium (2.5/5)

Turn the single-mass rocket into a realistic multi-stage launch vehicle capable of Earth-to-Moon missions.

- [ ] **Fuel & Dynamic Mass** *(Easy — 1.5/5)*:
  - Replace static `mass` with `@property def mass(self)` = `dry_mass + fuel_mass`.
  - Add `max_fuel`, `isp` (or `burn_rate`), and burn fuel proportionally to `throttle * dt` in `PhysicsEngine.tick`.
  - Automatically cut thrust when `fuel_mass <= 0`.
  - Compute remaining Δv via the Tsiolkovsky rocket equation: `Δv = Isp * g0 * ln(m_wet / m_dry)`.
- [ ] **Multi-Stage Architecture** *(Easy–Medium — 2.5/5)*:
  - Add a `Stage` class (`dry_mass`, `fuel_mass`, `max_fuel`, `thrust_force`, `isp`, `height`).
  - Store an ordered list of stages on `Vessel`; total mass sums all remaining stages and active thrust/fuel uses the bottom stage.
  - Bind `SPACE` to stage separation (drops bottom stage, activates next).
- [ ] **Physical Decoupling (Debris)** *(Medium — 3/5)*:
  - Spawn dropped stages as passive `Vessel` objects in `PhysicsEngine.bodies` with a small separation impulse.
  - Cull/remove debris on surface impact; only run trajectory prediction for the active vessel.
- [ ] **Optional Atmospheric Extras**:
  - **Parachutes** *(Easy — 1.5/5)*: Deploy key multiplies `cd * area` below safe altitude/speed.
  - **Reentry Heating** *(Easy–Medium — 2.5/5)*: Estimate thermal load from atmospheric `density * v^3` (already computed in `PhysicsEngine.tick`).

### Phase 2 UI Additions (Core Flight HUD)
- [ ] Replace the single long telemetry text line with structured HUD panels:
  - **Top-left**: Primary body, Altitude, Speed (surface/orbital), Apoapsis & Periapsis.
  - **Bottom-left**: Vertical **Throttle Bar** (`0%–100%`) + **Fuel Gauge** (current stage & total) + **Remaining Δv**.
  - **Bottom-right**: **Stage Stack indicator** (visual list of remaining stages with active stage highlighted).
  - **Top-right**: **Time Warp indicator** (`1x`, `10x`, `100x`...) + active physics/gravity mode badge.

---

## Phase 3 — Two-Screen Graphics Overhaul (SFS-Style)
**Difficulty:** Medium–Hard (3.5–4/5)

Build two distinct, toggleable views running off the same live `PhysicsEngine` — matching Spaceflight Simulator's **Flight View** and **Technical Map View**.

- [ ] **Dual-View Architecture** *(Easy — 2/5)*:
  - Create `map_view.py` and `flight_view.py`, each with its own `pyglet.graphics.Batch` and `Camera` (`flight_camera` tightly zoomed to rocket scale, `map_camera` zoomed to planetary/orbital scale).
  - Shared `hud_batch` rendered on top of whichever view is active.
  - Toggle views with `M` (or clickable HUD button) without interrupting physics.
- [ ] **Technical / Map View (`map_view.py`)** *(Easy — 2/5)*:
  - Textured Earth & Moon planet sprites (scaled cleanly at map zoom).
  - Orbit/trajectory line, Moon orbital path, and optional SOI ring (when SOI mode is enabled).
  - Ship direction icon (constant screen size regardless of zoom).
  - **Apoapsis (Ap) & Periapsis (Pe)** markers with altitude labels along the orbit.
  - Camera focus switching (Vessel / Earth / Moon) and click-drag panning.
- [ ] **Actual Graphics / Flight View (`flight_view.py`)** *(Medium–Hard — 4/5)*:
  - **Local Curved Horizon / Ground Renderer**: Render the planet surface locally around the vessel's angle (avoids jagged polygon edges from a giant 256-segment circle when zoomed in to rocket scale).
  - **Sky-to-Space Gradient**: Smoothly blend background sky color from atmosphere blue to space black based on altitude / atmospheric density.
  - **Starfield**: Parallax star background that fades in as atmospheric density drops.
  - **Sprites**:
    - Rocket & per-stage sprites (`pyglet.sprite.Sprite` with centered `anchor_x`/`anchor_y` and rotation `-math.degrees(heading) + 90`).
    - Animated engine exhaust flame sprite scaled dynamically by `vessel.throttle` and hidden when `engine_on` is `False` or fuel is empty.
    - Launchpad & surface landmarks (Earth launchpad, Moon craters).

### Phase 3 UI Additions (View-Specific UI)
- [ ] **Flight View UI**: Compact **Heading / Prograde / Retrograde indicator** (2D navball dial), G-force / TWR readout, and View Toggle button (`MAP`).
- [ ] **Map View UI**: Focus buttons (`Vessel` / `Earth` / `Moon`), clickable Ap/Pe tooltips, trajectory step controls, and View Toggle button (`FLIGHT`).

---

## Phase 4 — Simultaneous Earth + Moon Gravity (No-SOI Orbital Mechanics)
**Difficulty:** Medium–Hard (3.5/5)

Replace or supplement patched-conics SOI switching with true continuous gravitational attraction from both Earth and Moon simultaneously (Restricted 3-Body / N-Body dynamics).

- [ ] **Continuous Dual-Body Gravity** *(Easy–Medium — 2/5)*:
  - In `PhysicsEngine.tick`, sum gravitational acceleration from **both** `self.env.earth` and `self.env.moon` every tick in the inertial (Earth-centered) frame:
    `a_total = a_earth(r_earth) + a_moon(r_moon) + a_thrust + a_drag`
  - Remove the hard SOI cutoff (no sudden gravity jump when crossing `moon_soi`).
  - Keep a `reference_body` (nearest/dominant body) purely for **HUD display** (altitude, relative speed, local ground collision, and atmosphere check).
- [ ] **Higher-Order Symplectic Integrator** *(Medium — 3/5)*:
  - Upgrade `PhysicsEngine.tick` from 1st-order Semi-Implicit Euler to **Velocity Verlet** or **RK4** so multi-body trajectories, Lagrange points (L1–L5), lunar transfer captures, and high time-warp steps stay energy-accurate without drifting.
- [ ] **No-SOI Trajectory Predictor** *(Medium — 3.5/5)*:
  - Analytical Keplerian conics (`_predict_keplerian`) assume strict 2-body motion and cannot predict multi-body transfers accurately.
  - Upgrade `_predict_trajectory` to advance **both** the predicted vessel and the Moon's analytic position at each step using the combined Earth + Moon gravity, with adaptive step size (smaller steps near Earth/Moon surfaces, larger steps in cislunar space).
  - Optional: Toggle between Earth-centered trajectory frame and Moon-centered (co-moving) frame when close to the Moon.
- [ ] **Toggleable Gravity Mode**:
  - Allow switching between **Patched Conics (SOI)** and **Continuous Earth + Moon (No-SOI)** via Difficulty / Settings so players can compare or choose based on difficulty.

---

## Phase 5 — Difficulty Settings & Presets
**Difficulty:** Easy–Medium (2/5)

Provide meaningful difficulty presets plus custom toggles in the Settings screen so both casual players and realism enthusiasts have a balanced experience.

| Setting | Easy / Arcade | Normal (Default) | Realistic / Hard | Sandbox |
|---|---|---|---|---|
| **Gravity Model** | Patched Conics (SOI) | Patched Conics (SOI) | Continuous Earth + Moon (No-SOI) | Configurable |
| **Planet Scale (`SCALE_RATIO`)** | Compact (easier Δv to orbit) | Standard (`10000.0`) | Full Real-World Scale | Configurable |
| **Fuel Consumption** | 0.5x burn rate | 1.0x burn rate | 1.0x burn rate (realistic Isp) | Infinite Fuel |
| **Atmospheric Drag** | Reduced (0.5x) | Normal (1.0x) | Full + Reentry Heating | Toggleable |
| **Trajectory Assist** | Full Keplerian + Ap/Pe | Full Preview + Ap/Pe | Limited Horizon Numerical | Full |
| **Collision / Crash** | Forgiving landing speed | Standard landing speed | Strict impact + thermal limits | No Damage |

- [ ] Store active difficulty & custom overrides in a `GameConfig` / `Settings` dataclass.
- [ ] Persist settings to `saves/settings.json` and load them on startup in `Main.py`.

---

## Phase 6 — Savefile System & Full Menu / UI Flow
**Difficulty:** Easy–Medium (2/5)

Complete the full game loop from launch to save/resume to mission reset.

- [ ] **JSON Savefile System** *(Easy — 1.5/5)*:
  - Implement `to_dict()` / `from_dict()` on `Vessel`, `Stage`, `PhysicsEngine` (`sim_time`), and `Game`.
  - Include `"version": 1` schema key for forward compatibility.
  - Save to `saves/quicksave.json` (plus named slots if desired).
  - Bind `F5` (Quicksave) and `F9` (Quickload) with a brief on-screen toast notification (`"Game Saved"` / `"Game Loaded"`).
- [ ] **Full Menu & State Flow (`Menu.py`, `State_Manager.py`)** *(Easy — 2/5)*:
  - **Main Menu**: `Continue` (shown when a save exists), `New Launch`, `Settings`, `Help`, `Exit`.
  - **Settings Screen (`STATE_SETTINGS`)**: Difficulty preset selector + individual toggles (Gravity Mode, Scale, Fuel, Heating, Trajectory Mode) + `Save & Back`.
  - **Help / Controls Screen (`STATE_HELP`)**: Clean keybind reference (`UP`, `LEFT`/`RIGHT`, `W`/`S`, `SPACE`, `M`, `Z`/`X`, `1`/`2`, `F5`/`F9`, `ESC`, mouse scroll) + `Back`.
  - **In-Game Pause Overlay (`STATE_PAUSED`)**: Triggered by `ESC` — `Resume`, `Quicksave`, `Quickload`, `Restart Launch`, `Settings`, `Main Menu`.

---

## Phase 7 — Automated Testing & Final Polish
**Difficulty:** Easy–Medium (2/5)

- [ ] **Physics & Simulation Test Suite**:
  - Earth circular & elliptical orbit stability (eccentricity & semi-major axis drift checks).
  - Moon SOI orbit stability & SOI boundary transition continuity.
  - Continuous Earth + Moon (No-SOI) energy/stability tests and Velocity Verlet/RK4 accuracy checks.
  - Fuel burn, dynamic mass, and multi-stage Δv verification.
  - Save/load JSON round-trip test (exact state restoration).
- [ ] **Final Polish**:
  - Audio (engine rumble scaled by throttle, stage separation clunk, UI click).
  - Mission milestones / toast banners (e.g., *"Reached Space"*, *"Achieved Earth Orbit"*, *"Entered Lunar Orbit"*, *"Lunar Touchdown!"*).
