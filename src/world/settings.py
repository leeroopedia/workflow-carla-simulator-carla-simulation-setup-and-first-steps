"""
Configure CARLA world settings (synchronous mode, timestep, rendering).

This module handles Step 2 of the workflow: adjusting the simulation parameters
to match the intended use case.
"""

import logging
from typing import Optional

import carla

logger = logging.getLogger(__name__)


def configure_world(
    world: carla.World,
    synchronous_mode: bool = True,
    fixed_delta_seconds: float = 0.05,
    no_rendering_mode: bool = False,
) -> carla.WorldSettings:
    """Apply world settings and return the original settings for later restoration.

    Args:
        world: The CARLA world instance.
        synchronous_mode: If True, the server waits for a client tick each step.
            Required for reproducible results and proper sensor synchronization.
        fixed_delta_seconds: Simulation timestep in seconds. Common values are
            0.05 (20 Hz) or 0.1 (10 Hz).
        no_rendering_mode: If True, disables rendering for faster simulation.

    Returns:
        The original ``carla.WorldSettings`` so they can be restored on exit.

    Example:
        >>> original = configure_world(world, synchronous_mode=True)
        >>> # ... run simulation ...
        >>> restore_settings(world, original)
    """
    original_settings = world.get_settings()

    new_settings = world.get_settings()
    new_settings.synchronous_mode = synchronous_mode
    new_settings.fixed_delta_seconds = fixed_delta_seconds
    new_settings.no_rendering_mode = no_rendering_mode

    frame_id = world.apply_settings(new_settings)
    logger.info(
        "World settings applied (frame %d): sync=%s, dt=%.3f s, no_render=%s",
        frame_id,
        synchronous_mode,
        fixed_delta_seconds,
        no_rendering_mode,
    )
    return original_settings


def restore_settings(
    world: carla.World, original_settings: carla.WorldSettings
) -> None:
    """Restore previously saved world settings.

    Always call this before disconnecting to avoid leaving the server in an
    unexpected state (e.g. stuck in synchronous mode).

    Args:
        world: The CARLA world instance.
        original_settings: Settings captured by :func:`configure_world`.
    """
    world.apply_settings(original_settings)
    logger.info("Original world settings restored.")
