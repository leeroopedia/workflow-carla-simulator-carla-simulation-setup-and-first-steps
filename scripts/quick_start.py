#!/usr/bin/env python3
"""
Minimal CARLA quick-start script.

A self-contained script that demonstrates the core workflow in under 50 lines
of active code — useful for verifying your CARLA installation and understanding
the basic API flow.

Usage:
    python scripts/quick_start.py
    python scripts/quick_start.py --host 192.168.1.10
"""

import argparse
import random
import time

import carla


def main() -> None:
    parser = argparse.ArgumentParser(description="CARLA Quick Start")
    parser.add_argument("--host", default="localhost", help="CARLA server host")
    parser.add_argument("--port", type=int, default=2000, help="CARLA server port")
    args = parser.parse_args()

    vehicle = None
    camera = None
    original_settings = None

    try:
        # Step 1: Connect
        print(f"Connecting to CARLA at {args.host}:{args.port} ...")
        client = carla.Client(args.host, args.port)
        client.set_timeout(10.0)
        world = client.get_world()
        print(f"Connected to server v{client.get_server_version()}")

        # Step 2: Configure synchronous mode
        original_settings = world.get_settings()
        settings = world.get_settings()
        settings.synchronous_mode = True
        settings.fixed_delta_seconds = 0.05
        world.apply_settings(settings)

        # Step 3: (Optional) Load a map — skip if already on a suitable map
        # client.load_world("Town03")
        # world = client.get_world()

        # Step 4: Select a vehicle blueprint
        bp_lib = world.get_blueprint_library()
        vehicle_bp = random.choice(bp_lib.filter("vehicle.tesla.*"))
        vehicle_bp.set_attribute("role_name", "hero")

        # Step 5: Spawn the ego vehicle
        spawn_point = random.choice(world.get_map().get_spawn_points())
        vehicle = world.try_spawn_actor(vehicle_bp, spawn_point)
        print(f"Spawned {vehicle.type_id} at {spawn_point.location}")

        # Step 6: Attach an RGB camera
        camera_bp = bp_lib.find("sensor.camera.rgb")
        camera_bp.set_attribute("image_size_x", "800")
        camera_bp.set_attribute("image_size_y", "600")
        camera_transform = carla.Transform(carla.Location(x=1.5, z=2.4))
        camera = world.spawn_actor(camera_bp, camera_transform, attach_to=vehicle)
        camera.listen(lambda img: img.save_to_disk(f"_out/{img.frame:06d}.png"))
        print("RGB camera attached and recording to _out/")

        # Step 7: Enable autopilot
        vehicle.set_autopilot(True)
        print("Autopilot enabled. Running for 30 seconds ...")

        # Simulation loop
        for i in range(600):  # 600 ticks at 20 Hz = 30 seconds
            world.tick()

        print("Done! Check _out/ for captured images.")

    finally:
        if camera is not None:
            camera.stop()
            camera.destroy()
        if vehicle is not None:
            vehicle.destroy()
        if original_settings is not None:
            world.apply_settings(original_settings)


if __name__ == "__main__":
    main()
