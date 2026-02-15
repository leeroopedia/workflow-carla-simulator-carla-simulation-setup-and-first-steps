"""
Spawn actors (vehicles) into the CARLA world.

This module handles Step 5 of the workflow: placing the ego vehicle at a
map spawn point.
"""

import logging
import random
from typing import Optional

import carla

logger = logging.getLogger(__name__)


def spawn_ego_vehicle(
    world: carla.World,
    blueprint: carla.ActorBlueprint,
    spawn_index: Optional[int] = None,
) -> carla.Vehicle:
    """Spawn the ego vehicle at a map spawn point.

    Uses ``try_spawn_actor`` for fault-tolerant spawning — if the chosen point
    is occupied, it falls back to other spawn points before failing.

    Args:
        world: The CARLA world instance.
        blueprint: A configured vehicle blueprint (from :mod:`src.actors.blueprints`).
        spawn_index: Index into ``map.get_spawn_points()``. If ``None``, a
            random spawn point is selected.

    Returns:
        The spawned ``carla.Vehicle`` actor.

    Raises:
        RuntimeError: If the vehicle could not be spawned at any point.
    """
    spawn_points = world.get_map().get_spawn_points()
    if not spawn_points:
        raise RuntimeError("Map has no spawn points defined.")

    # Pick the requested spawn point or a random one
    if spawn_index is not None:
        if spawn_index >= len(spawn_points):
            logger.warning(
                "Spawn index %d out of range (max %d). Using random.",
                spawn_index,
                len(spawn_points) - 1,
            )
            spawn_index = None

    if spawn_index is not None:
        transform = spawn_points[spawn_index]
    else:
        transform = random.choice(spawn_points)

    logger.info(
        "Spawning ego vehicle at (%.1f, %.1f, %.1f) ...",
        transform.location.x,
        transform.location.y,
        transform.location.z,
    )

    vehicle = world.try_spawn_actor(blueprint, transform)

    # Fallback: try other spawn points if the first one is occupied
    if vehicle is None:
        logger.warning("Spawn point occupied. Trying alternatives ...")
        random.shuffle(spawn_points)
        for alt_transform in spawn_points:
            vehicle = world.try_spawn_actor(blueprint, alt_transform)
            if vehicle is not None:
                break

    if vehicle is None:
        raise RuntimeError(
            "Failed to spawn ego vehicle — all spawn points may be occupied."
        )

    logger.info(
        "Ego vehicle spawned: %s (id=%d) at %s",
        vehicle.type_id,
        vehicle.id,
        vehicle.get_location(),
    )

    # Move spectator to the ego vehicle for visual monitoring
    _move_spectator_to(world, transform)

    return vehicle


def _move_spectator_to(world: carla.World, transform: carla.Transform) -> None:
    """Position the spectator camera behind and above the given transform."""
    spectator = world.get_spectator()
    spectator_transform = carla.Transform(
        carla.Location(
            x=transform.location.x - 6.0,
            y=transform.location.y,
            z=transform.location.z + 3.0,
        ),
        carla.Rotation(pitch=-15.0, yaw=transform.rotation.yaw),
    )
    spectator.set_transform(spectator_transform)
    logger.debug("Spectator moved to ego vehicle location.")
