#!/usr/bin/env python3
"""
Inspect the current CARLA world state.

Connects to a running server and prints useful diagnostics: map info,
available blueprints, spawn points, active actors, and world settings.

Usage:
    python scripts/inspect_world.py
    python scripts/inspect_world.py --host 192.168.1.10
    python scripts/inspect_world.py --blueprints vehicle.*
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import carla


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--host", default="localhost")
    parser.add_argument("--port", type=int, default=2000)
    parser.add_argument(
        "--blueprints",
        type=str,
        default=None,
        help="Filter pattern for blueprints (e.g. 'vehicle.*', 'sensor.*')",
    )
    args = parser.parse_args()

    client = carla.Client(args.host, args.port)
    client.set_timeout(10.0)
    world = client.get_world()

    # Server info
    print("=" * 60)
    print("CARLA Server Info")
    print("=" * 60)
    print(f"  Server version:  {client.get_server_version()}")
    print(f"  Client version:  {client.get_client_version()}")

    # World settings
    settings = world.get_settings()
    print(f"\n  Synchronous mode:     {settings.synchronous_mode}")
    print(f"  Fixed delta seconds:  {settings.fixed_delta_seconds}")
    print(f"  No rendering mode:    {settings.no_rendering_mode}")

    # Map info
    carla_map = world.get_map()
    spawn_points = carla_map.get_spawn_points()
    print(f"\n  Current map:     {carla_map.name}")
    print(f"  Spawn points:    {len(spawn_points)}")

    # Available maps
    print("\n  Available maps:")
    for m in sorted(client.get_available_maps()):
        print(f"    - {m}")

    # Active actors
    actors = world.get_actors()
    print(f"\n  Active actors: {len(actors)}")
    actor_types = {}
    for actor in actors:
        category = actor.type_id.split(".")[0]
        actor_types[category] = actor_types.get(category, 0) + 1
    for category, count in sorted(actor_types.items()):
        print(f"    {category}: {count}")

    # Blueprints
    if args.blueprints:
        bps = world.get_blueprint_library().filter(args.blueprints)
        print(f"\n  Blueprints matching '{args.blueprints}' ({len(bps)}):")
        for bp in sorted(bps, key=lambda b: b.id):
            print(f"    {bp.id}")
            for attr in bp:
                if attr.is_modifiable:
                    print(f"      {attr.id}: {attr.recommended_values or attr.type}")

    # Weather
    weather = world.get_weather()
    print(f"\n  Weather:")
    print(f"    Cloudiness:       {weather.cloudiness:.0f}%")
    print(f"    Precipitation:    {weather.precipitation:.0f}%")
    print(f"    Sun altitude:     {weather.sun_altitude_angle:.1f}°")


if __name__ == "__main__":
    main()
