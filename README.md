# CARLA Simulation Setup and First Steps

> Connect to a CARLA server, load a map, spawn an ego vehicle with sensors, and run your first autonomous driving simulation.

## Overview

### What is this?

This project provides a structured, ready-to-run workflow for setting up a CARLA autonomous driving simulation from scratch. It walks through the entire process — from establishing a server connection to having a self-driving car navigating a virtual city with cameras and sensors actively collecting data.

### Why use this?

Setting up a CARLA simulation session involves seven distinct steps across multiple APIs (Client, World, BlueprintLibrary, Actors, Sensors, Traffic Manager). Getting the order right, handling synchronous mode correctly, and cleaning up resources on exit is error-prone when doing it ad-hoc. This workflow encapsulates all of that into modular, reusable components with sensible defaults.

### When to use this?

Use this workflow when:

- Starting a new CARLA project and need a working baseline
- Learning the CARLA Python API and want well-documented examples
- Building a data collection pipeline that needs a reliable simulation setup
- Prototyping autonomous driving algorithms and need a quick simulation environment

**Example use cases:**

- Collecting camera and LiDAR data for training a perception model
- Testing a path planner in a simulated urban environment
- Running automated scenarios for regression testing
- Capturing sensor data to build a training dataset

---

## Quick Start

### Prerequisites

- **CARLA Server** 0.9.14+ running (packaged release or built from source)
- **Python** 3.8+
- **CARLA Python API** (`pip install carla`)

### Installation

```bash
git clone https://github.com/leeroopedia/workflow-carla-simulator-carla-simulation-setup-and-first-steps.git
cd workflow-carla-simulator-carla-simulation-setup-and-first-steps
pip install -r requirements.txt
```

### Basic Usage

```bash
# Make sure your CARLA server is running first, then:

# Option 1: Minimal quick-start (self-contained, ~50 lines)
python scripts/quick_start.py

# Option 2: Full configurable workflow
python scripts/run_simulation.py --config config/default.yaml

# Option 3: Inspect the current server state
python scripts/inspect_world.py
```

---

## Project Structure

```
workflow-carla-simulator-carla-simulation-setup-and-first-steps/
├── README.md
├── requirements.txt
├── .gitignore
├── config/
│   └── default.yaml              # All simulation parameters in one place
├── src/
│   ├── __init__.py
│   ├── client/
│   │   ├── __init__.py
│   │   └── connection.py         # Step 1: Server connection management
│   ├── world/
│   │   ├── __init__.py
│   │   ├── settings.py           # Step 2: World settings (sync mode, timestep)
│   │   └── map_loader.py         # Step 3: Map loading and inspection
│   ├── actors/
│   │   ├── __init__.py
│   │   ├── blueprints.py         # Step 4: Blueprint browsing and selection
│   │   └── spawner.py            # Step 5: Ego vehicle spawning
│   ├── sensors/
│   │   ├── __init__.py
│   │   └── manager.py            # Step 6: Sensor attachment and data collection
│   └── utils/
│       ├── __init__.py
│       ├── config.py             # YAML configuration loading
│       └── cleanup.py            # Actor cleanup on exit
├── scripts/
│   ├── run_simulation.py         # Full workflow entry point
│   ├── quick_start.py            # Minimal self-contained example
│   └── inspect_world.py          # Server/world diagnostics
└── tests/
    ├── __init__.py
    └── test_config.py            # Configuration loading tests
```

**Why this structure?**

The code is organized by the simulation domain's natural boundaries: client connection, world configuration, actor management, and sensor handling. Each module maps directly to one or two workflow steps, making it easy to find, modify, or replace any part. The `scripts/` directory provides clear entry points at different complexity levels.

---

## Configuration

All parameters live in `config/default.yaml`. Copy it and customize for your setup:

```bash
cp config/default.yaml config/my_experiment.yaml
python scripts/run_simulation.py --config config/my_experiment.yaml
```

### Key Parameters

| Parameter | Description | Default |
|-----------|-------------|---------|
| `server.host` | CARLA server IP | `localhost` |
| `server.port` | CARLA server TCP port | `2000` |
| `world.synchronous_mode` | Deterministic tick-based simulation | `true` |
| `world.fixed_delta_seconds` | Simulation timestep (seconds) | `0.05` (20 Hz) |
| `map.name` | Map to load (Town01–Town12) | `Town03` |
| `vehicle.blueprint_filter` | Vehicle blueprint ID or wildcard | `vehicle.tesla.model3` |
| `vehicle.role_name` | Actor role (`hero` = ego vehicle) | `hero` |
| `sensors.rgb_camera.enabled` | Attach RGB camera | `true` |
| `sensors.lidar.enabled` | Attach LiDAR sensor | `false` |
| `autopilot.enabled` | Enable Traffic Manager autopilot | `true` |
| `simulation.duration_seconds` | Run time (0 = infinite) | `60` |
| `simulation.save_sensor_data` | Write sensor output to disk | `true` |

---

## Detailed Usage

### Step-by-Step Guide

The workflow executes seven steps in order:

1. **Connect to Server** — Establish a TCP connection to the CARLA server via `carla.Client(host, port)`. The client validates the connection by checking server/client version compatibility.

2. **Configure World Settings** — Switch to synchronous mode with a fixed timestep. This ensures deterministic behavior and proper sensor synchronization. The original settings are saved for restoration on exit.

3. **Load Map** — Load one of CARLA's pre-built maps. Each map offers different road layouts and environments. Use `--list-maps` to see what's available.

4. **Browse Blueprints** — Select a vehicle blueprint from the library. Set attributes like `role_name=hero` (marks the ego vehicle) and color. Use `--list-vehicles` to browse options.

5. **Spawn Ego Vehicle** — Place the vehicle at a map spawn point. The script tries the requested point first, then falls back to alternatives if it's occupied. The spectator camera is moved to the vehicle for visual monitoring.

6. **Attach Sensors** — Create and mount sensors (cameras, LiDAR, GNSS, IMU, collision detector) using configuration from the YAML file. Each sensor registers a callback that queues data for synchronized collection.

7. **Enable Autopilot & Run** — Register the vehicle with CARLA's Traffic Manager for autonomous driving. Enter the simulation loop: tick the world, collect sensor data, optionally save to disk.

### Advanced Options

```bash
# Connect to a remote server
python scripts/run_simulation.py --host 192.168.1.10 --port 2000

# Use a different map and vehicle
python scripts/run_simulation.py --map Town05 --vehicle "vehicle.audi.*"

# Run for 5 minutes and save all sensor data
python scripts/run_simulation.py --duration 300 --save-data

# Run without autopilot (vehicle stays still — useful for static sensor tests)
python scripts/run_simulation.py --no-autopilot

# List available maps on the server
python scripts/run_simulation.py --list-maps

# List available vehicle blueprints
python scripts/run_simulation.py --list-vehicles
```

### Sensor Configuration

Enable or disable sensors in `config/default.yaml` under the `sensors:` section. Each sensor supports:

- `enabled` — toggle on/off
- `blueprint` — CARLA sensor blueprint ID
- `transform` — position/rotation relative to the vehicle
- `attributes` — sensor-specific settings (resolution, FOV, range, etc.)
- `attachment_type` — `Rigid`, `SpringArm`, or `SpringArmGhost`

---

## Development

### Running Tests

```bash
pytest tests/ -v
```

### Code Style

The project uses type hints throughout and follows standard Python conventions. Logging is used at `INFO` level for progress and `DEBUG` for details.

---

## References

- [CARLA Simulator](https://github.com/carla-simulator/carla) — open-source autonomous driving simulator
- [CARLA Python API Reference](https://carla.readthedocs.io/en/latest/python_api/) — complete API documentation
- [CARLA First Steps Tutorial](https://carla.readthedocs.io/en/latest/tuto_first_steps/) — official getting started guide
- [CARLA Core Concepts: World and Client](https://carla.readthedocs.io/en/latest/core_world/) — client/world documentation
- [CARLA Core Concepts: Actors](https://carla.readthedocs.io/en/latest/core_actors/) — actor lifecycle documentation

---

## License

This project is provided under the [MIT License](https://opensource.org/licenses/MIT).
