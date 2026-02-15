"""
Browse and configure the CARLA Blueprint Library.

This module handles Step 4 of the workflow: discovering available actor types,
filtering them, and configuring blueprint attributes.
"""

import logging
import random
from typing import List, Optional

import carla

logger = logging.getLogger(__name__)


def browse_blueprints(
    world: carla.World, filter_pattern: str = "vehicle.*"
) -> List[carla.ActorBlueprint]:
    """Filter the blueprint library by a wildcard pattern.

    Args:
        world: The CARLA world instance.
        filter_pattern: Wildcard filter (e.g. ``"vehicle.*"``,
            ``"sensor.camera.*"``, ``"walker.pedestrian.*"``).

    Returns:
        A list of matching ``ActorBlueprint`` objects.
    """
    bps = list(world.get_blueprint_library().filter(filter_pattern))
    logger.info(
        "Found %d blueprints matching '%s'", len(bps), filter_pattern
    )
    return bps


def get_vehicle_blueprint(
    world: carla.World,
    blueprint_filter: str = "vehicle.tesla.model3",
    role_name: str = "hero",
    color: Optional[str] = None,
) -> carla.ActorBlueprint:
    """Select and configure a vehicle blueprint.

    Args:
        world: The CARLA world instance.
        blueprint_filter: Specific blueprint ID or wildcard. If the filter
            matches multiple blueprints, one is chosen at random.
        role_name: Actor role name. Use ``"hero"`` to mark as ego vehicle
            so that the Traffic Manager treats it specially.
        color: RGB color string (e.g. ``"255,0,0"``). If ``None``, a random
            recommended color is chosen.

    Returns:
        A configured ``ActorBlueprint`` ready for spawning.

    Raises:
        ValueError: If no blueprints match the filter.
    """
    candidates = browse_blueprints(world, blueprint_filter)
    if not candidates:
        raise ValueError(f"No blueprints match filter '{blueprint_filter}'")

    blueprint = random.choice(candidates)
    logger.info("Selected blueprint: %s", blueprint.id)

    # Set role name
    if blueprint.has_attribute("role_name"):
        blueprint.set_attribute("role_name", role_name)

    # Set color
    if blueprint.has_attribute("color"):
        if color is not None:
            blueprint.set_attribute("color", color)
        else:
            recommended = blueprint.get_attribute("color").recommended_values
            if recommended:
                blueprint.set_attribute("color", random.choice(recommended))

    return blueprint
