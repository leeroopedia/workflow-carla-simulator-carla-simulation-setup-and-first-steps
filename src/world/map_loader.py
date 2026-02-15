"""
Load and inspect CARLA maps.

This module handles Step 3 of the workflow: selecting and loading a simulation
map from the available set (Town01–Town12, specialty maps, etc.).
"""

import logging
from typing import List

import carla

logger = logging.getLogger(__name__)


def list_available_maps(client: carla.Client) -> List[str]:
    """Return a sorted list of all installed map names.

    Args:
        client: A connected CARLA client.

    Returns:
        Sorted list of map name strings (e.g. ``['/Game/Carla/Maps/Town01', ...]``).
    """
    maps = sorted(client.get_available_maps())
    logger.info("Available maps (%d):", len(maps))
    for m in maps:
        logger.info("  %s", m)
    return maps


def load_map(
    client: carla.Client,
    map_name: str = "Town03",
    reset_settings: bool = True,
    map_layers: carla.MapLayer = carla.MapLayer.All,
) -> carla.World:
    """Load a CARLA map by name.

    Loading a map destroys all existing actors and resets world settings
    (unless ``reset_settings=False``).

    Args:
        client: A connected CARLA client.
        map_name: Map identifier, e.g. ``"Town03"``. Use
            :func:`list_available_maps` to discover valid names.
        reset_settings: Whether to reset world settings on load.
        map_layers: Which map layers to load. Use ``carla.MapLayer.All`` to
            load everything, or combine specific layers to reduce rendering cost.

    Returns:
        A new ``carla.World`` instance for the loaded map.
    """
    logger.info("Loading map '%s' ...", map_name)
    client.load_world(map_name, reset_settings=reset_settings, map_layers=map_layers)
    world = client.get_world()
    logger.info(
        "Map loaded: %s (spawn points: %d)",
        world.get_map().name,
        len(world.get_map().get_spawn_points()),
    )
    return world
