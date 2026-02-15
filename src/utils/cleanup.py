"""
Actor cleanup utilities.

Ensures all spawned actors are properly destroyed when the simulation ends.
"""

import logging
from typing import List

import carla

logger = logging.getLogger(__name__)


def cleanup_actors(
    world: carla.World,
    actors: List[carla.Actor],
    original_settings: carla.WorldSettings = None,
) -> None:
    """Destroy a list of actors and optionally restore world settings.

    Args:
        world: The CARLA world instance.
        actors: List of actors to destroy (vehicles, sensors, etc.).
        original_settings: If provided, restore these settings after cleanup.
    """
    logger.info("Cleaning up %d actors ...", len(actors))

    for actor in actors:
        if actor is not None and actor.is_alive:
            try:
                actor.destroy()
                logger.debug("Destroyed actor %d (%s)", actor.id, actor.type_id)
            except Exception as e:
                logger.warning(
                    "Failed to destroy actor %d: %s", actor.id, e
                )

    if original_settings is not None:
        try:
            world.apply_settings(original_settings)
            logger.info("Original world settings restored.")
        except Exception as e:
            logger.warning("Failed to restore world settings: %s", e)
