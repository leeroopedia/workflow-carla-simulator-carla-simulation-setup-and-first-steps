#!/usr/bin/env python3
"""
Run the complete CARLA simulation setup workflow.

Executes all seven steps in order:
  1. Connect to the CARLA server
  2. Configure world settings (synchronous mode, timestep)
  3. Load a map
  4. Browse blueprints and select ego vehicle
  5. Spawn ego vehicle
  6. Attach sensors
  7. Enable autopilot and run the simulation loop

Usage:
    python scripts/run_simulation.py
    python scripts/run_simulation.py --config config/default.yaml
    python scripts/run_simulation.py --host 192.168.1.10 --port 2000
    python scripts/run_simulation.py --map Town05 --duration 120
"""

import argparse
import logging
import signal
import sys
import time
from pathlib import Path

# Allow imports from project root
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.client.connection import connect
from src.world.settings import configure_world, restore_settings
from src.world.map_loader import load_map, list_available_maps
from src.actors.blueprints import get_vehicle_blueprint
from src.actors.spawner import spawn_ego_vehicle
from src.sensors.manager import SensorManager
from src.utils.config import load_config
from src.utils.cleanup import cleanup_actors

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
)
logger = logging.getLogger("carla_simulation")

# Graceful shutdown on Ctrl+C
_running = True


def _signal_handler(sig, frame):
    global _running
    logger.info("Shutdown signal received. Cleaning up ...")
    _running = False


signal.signal(signal.SIGINT, _signal_handler)
signal.signal(signal.SIGTERM, _signal_handler)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--config",
        type=str,
        default="config/default.yaml",
        help="Path to YAML configuration file (default: config/default.yaml)",
    )
    parser.add_argument("--host", type=str, help="CARLA server host (overrides config)")
    parser.add_argument("--port", type=int, help="CARLA server port (overrides config)")
    parser.add_argument("--map", type=str, help="Map name to load (overrides config)")
    parser.add_argument(
        "--vehicle", type=str, help="Vehicle blueprint filter (overrides config)"
    )
    parser.add_argument(
        "--duration",
        type=float,
        help="Simulation duration in seconds; 0 = infinite (overrides config)",
    )
    parser.add_argument(
        "--no-autopilot",
        action="store_true",
        help="Disable autopilot (vehicle will stay still)",
    )
    parser.add_argument(
        "--save-data",
        action="store_true",
        help="Save sensor data to disk each frame",
    )
    parser.add_argument(
        "--list-maps",
        action="store_true",
        help="Print available maps and exit",
    )
    parser.add_argument(
        "--list-vehicles",
        action="store_true",
        help="Print available vehicle blueprints and exit",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    # Load configuration
    cfg = load_config(args.config)

    # CLI overrides
    server_cfg = cfg.get("server", {})
    host = args.host or server_cfg.get("host", "localhost")
    port = args.port or server_cfg.get("port", 2000)

    # ── Step 1: Connect to Server ──────────────────────────────────────
    logger.info("=" * 60)
    logger.info("Step 1/7: Connecting to CARLA server ...")
    logger.info("=" * 60)

    client = connect(
        host=host,
        port=port,
        timeout_seconds=server_cfg.get("timeout_seconds", 10.0),
    )

    # Handle --list-maps
    if args.list_maps:
        list_available_maps(client)
        return

    # Handle --list-vehicles
    if args.list_vehicles:
        from src.actors.blueprints import browse_blueprints

        world = client.get_world()
        bps = browse_blueprints(world, "vehicle.*")
        for bp in sorted(bps, key=lambda b: b.id):
            print(f"  {bp.id}")
        return

    # ── Step 2: Configure World Settings ───────────────────────────────
    logger.info("=" * 60)
    logger.info("Step 2/7: Configuring world settings ...")
    logger.info("=" * 60)

    world = client.get_world()
    world_cfg = cfg.get("world", {})
    original_settings = configure_world(
        world,
        synchronous_mode=world_cfg.get("synchronous_mode", True),
        fixed_delta_seconds=world_cfg.get("fixed_delta_seconds", 0.05),
        no_rendering_mode=world_cfg.get("no_rendering_mode", False),
    )

    # Track actors for cleanup
    spawned_actors = []
    sensor_manager = None

    try:
        # ── Step 3: Load Map ───────────────────────────────────────────
        logger.info("=" * 60)
        logger.info("Step 3/7: Loading map ...")
        logger.info("=" * 60)

        map_cfg = cfg.get("map", {})
        map_name = args.map or map_cfg.get("name", "Town03")
        world = load_map(client, map_name=map_name)

        # Re-apply world settings after map load (loading resets them)
        original_settings = configure_world(
            world,
            synchronous_mode=world_cfg.get("synchronous_mode", True),
            fixed_delta_seconds=world_cfg.get("fixed_delta_seconds", 0.05),
            no_rendering_mode=world_cfg.get("no_rendering_mode", False),
        )

        # Sync traffic manager if in synchronous mode
        if world_cfg.get("synchronous_mode", True):
            autopilot_cfg = cfg.get("autopilot", {})
            tm = client.get_trafficmanager(
                autopilot_cfg.get("traffic_manager_port", 8000)
            )
            tm.set_synchronous_mode(True)

        # ── Step 4: Browse Blueprints ──────────────────────────────────
        logger.info("=" * 60)
        logger.info("Step 4/7: Selecting vehicle blueprint ...")
        logger.info("=" * 60)

        vehicle_cfg = cfg.get("vehicle", {})
        bp_filter = args.vehicle or vehicle_cfg.get(
            "blueprint_filter", "vehicle.tesla.model3"
        )
        blueprint = get_vehicle_blueprint(
            world,
            blueprint_filter=bp_filter,
            role_name=vehicle_cfg.get("role_name", "hero"),
            color=vehicle_cfg.get("color"),
        )

        # ── Step 5: Spawn Ego Vehicle ──────────────────────────────────
        logger.info("=" * 60)
        logger.info("Step 5/7: Spawning ego vehicle ...")
        logger.info("=" * 60)

        vehicle = spawn_ego_vehicle(
            world,
            blueprint,
            spawn_index=vehicle_cfg.get("spawn_index"),
        )
        spawned_actors.append(vehicle)

        # ── Step 6: Attach Sensors ─────────────────────────────────────
        logger.info("=" * 60)
        logger.info("Step 6/7: Attaching sensors ...")
        logger.info("=" * 60)

        sim_cfg = cfg.get("simulation", {})
        output_dir = sim_cfg.get("output_directory", "output")
        sensor_manager = SensorManager(world, vehicle, output_dir=output_dir)

        sensors_cfg = cfg.get("sensors", {})
        for sensor_name, sensor_cfg in sensors_cfg.items():
            sensor_manager.add_sensor_from_config(sensor_name, sensor_cfg)

        logger.info("Total sensors attached: %d", sensor_manager.sensor_count)

        # ── Step 7: Enable Autopilot & Run ─────────────────────────────
        logger.info("=" * 60)
        logger.info("Step 7/7: Starting simulation ...")
        logger.info("=" * 60)

        autopilot_cfg = cfg.get("autopilot", {})
        enable_autopilot = (
            not args.no_autopilot and autopilot_cfg.get("enabled", True)
        )

        if enable_autopilot:
            tm_port = autopilot_cfg.get("traffic_manager_port", 8000)
            vehicle.set_autopilot(True, tm_port)
            logger.info("Autopilot enabled (Traffic Manager port: %d)", tm_port)
        else:
            logger.info("Autopilot disabled — vehicle will remain stationary.")

        # Simulation loop
        duration = args.duration if args.duration is not None else sim_cfg.get(
            "duration_seconds", 60
        )
        save_data = args.save_data or sim_cfg.get("save_sensor_data", False)

        logger.info(
            "Running simulation for %s (save_data=%s) ...",
            f"{duration}s" if duration > 0 else "indefinitely",
            save_data,
        )

        start_time = time.time()
        tick_count = 0

        while _running:
            # Advance simulation
            world.tick()
            tick_count += 1

            # Collect sensor data
            sensor_manager.tick(save=save_data)

            # Check duration
            elapsed = time.time() - start_time
            if duration > 0 and elapsed >= duration:
                logger.info("Duration reached (%.1f s). Stopping.", elapsed)
                break

            # Periodic status
            if tick_count % 200 == 0:
                speed = vehicle.get_velocity()
                speed_kmh = 3.6 * (
                    speed.x ** 2 + speed.y ** 2 + speed.z ** 2
                ) ** 0.5
                logger.info(
                    "Tick %d | Elapsed: %.1f s | Speed: %.1f km/h",
                    tick_count,
                    elapsed,
                    speed_kmh,
                )

        logger.info(
            "Simulation complete: %d ticks in %.1f seconds.",
            tick_count,
            time.time() - start_time,
        )

    finally:
        # ── Cleanup ────────────────────────────────────────────────────
        logger.info("Cleaning up ...")

        if sensor_manager is not None:
            sensor_manager.destroy_all()

        cleanup_actors(world, spawned_actors, original_settings=original_settings)
        logger.info("Done.")


if __name__ == "__main__":
    main()
