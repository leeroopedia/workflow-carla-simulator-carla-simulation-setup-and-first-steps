"""
Attach and manage sensors on the ego vehicle.

This module handles Steps 6 and 7 of the workflow: creating sensor actors,
attaching them to the ego vehicle, and registering data callbacks.
"""

import logging
import math
import os
import queue
import weakref
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

import carla

logger = logging.getLogger(__name__)

# Map string names to carla.AttachmentType values
_ATTACHMENT_TYPES = {
    "Rigid": carla.AttachmentType.Rigid,
    "SpringArm": carla.AttachmentType.SpringArm,
    "SpringArmGhost": carla.AttachmentType.SpringArmGhost,
}


class SensorManager:
    """Create, attach, and manage a suite of sensors on a vehicle.

    This class owns the sensor lifecycle: spawning, callback registration,
    data collection, and cleanup.

    Args:
        world: The CARLA world instance.
        vehicle: The ego vehicle to attach sensors to.
        output_dir: Directory for saving sensor data. Created if it doesn't exist.

    Example:
        >>> manager = SensorManager(world, vehicle, output_dir="output")
        >>> manager.add_sensor_from_config("rgb_camera", sensor_cfg)
        >>> data = manager.tick()  # collect one frame of data
        >>> manager.destroy_all()
    """

    def __init__(
        self,
        world: carla.World,
        vehicle: carla.Vehicle,
        output_dir: str = "output",
    ) -> None:
        self._world = world
        self._vehicle = vehicle
        self._output_dir = Path(output_dir)
        self._sensors: List[carla.Sensor] = []
        self._queues: Dict[str, queue.Queue] = {}
        self._sensor_names: List[str] = []
        self._frame_count = 0

        self._output_dir.mkdir(parents=True, exist_ok=True)

    @property
    def sensor_count(self) -> int:
        """Number of attached sensors."""
        return len(self._sensors)

    def add_sensor_from_config(
        self, name: str, sensor_cfg: Dict[str, Any]
    ) -> Optional[carla.Sensor]:
        """Spawn and attach a sensor from a configuration dictionary.

        Args:
            name: Human-readable sensor name (used for logging and output dirs).
            sensor_cfg: Dictionary with keys: ``blueprint``, ``transform``,
                ``attributes``, ``attachment_type``. See ``config/default.yaml``.

        Returns:
            The spawned ``carla.Sensor`` actor, or ``None`` if disabled.
        """
        if not sensor_cfg.get("enabled", True):
            logger.debug("Sensor '%s' is disabled — skipping.", name)
            return None

        bp_name = sensor_cfg["blueprint"]
        bp = self._world.get_blueprint_library().find(bp_name)

        # Set blueprint attributes
        for attr_key, attr_val in sensor_cfg.get("attributes", {}).items():
            if bp.has_attribute(attr_key):
                bp.set_attribute(attr_key, str(attr_val))

        # Build the relative transform
        loc_cfg = sensor_cfg.get("transform", {}).get("location", {})
        rot_cfg = sensor_cfg.get("transform", {}).get("rotation", {})
        transform = carla.Transform(
            carla.Location(
                x=float(loc_cfg.get("x", 0)),
                y=float(loc_cfg.get("y", 0)),
                z=float(loc_cfg.get("z", 0)),
            ),
            carla.Rotation(
                pitch=float(rot_cfg.get("pitch", 0)),
                yaw=float(rot_cfg.get("yaw", 0)),
                roll=float(rot_cfg.get("roll", 0)),
            ),
        )

        attachment_str = sensor_cfg.get("attachment_type", "Rigid")
        attachment_type = _ATTACHMENT_TYPES.get(
            attachment_str, carla.AttachmentType.Rigid
        )

        # Spawn
        sensor = self._world.spawn_actor(
            bp,
            transform,
            attach_to=self._vehicle,
            attachment_type=attachment_type,
        )

        # Register callback
        data_queue: queue.Queue = queue.Queue()
        self._queues[name] = data_queue
        weak_q = weakref.ref(data_queue)
        sensor.listen(lambda data, q=weak_q: _enqueue(q, data))

        self._sensors.append(sensor)
        self._sensor_names.append(name)
        logger.info(
            "Sensor '%s' (%s) attached to vehicle (id=%d)",
            name,
            bp_name,
            self._vehicle.id,
        )
        return sensor

    def tick(self, save: bool = False) -> Dict[str, Any]:
        """Collect one frame of data from all sensors.

        In synchronous mode, call ``world.tick()`` before calling this method
        to ensure all sensors have fresh data.

        Args:
            save: If True, save sensor data to disk under ``output_dir``.

        Returns:
            Dictionary mapping sensor name to sensor data object.
        """
        self._frame_count += 1
        frame_data: Dict[str, Any] = {}

        for name, data_queue in self._queues.items():
            try:
                data = data_queue.get(timeout=2.0)
                frame_data[name] = data

                if save:
                    self._save_sensor_data(name, data)

            except queue.Empty:
                logger.warning(
                    "Timeout waiting for data from sensor '%s' (frame %d)",
                    name,
                    self._frame_count,
                )

        return frame_data

    def _save_sensor_data(self, name: str, data: Any) -> None:
        """Save a single sensor data item to disk."""
        sensor_dir = self._output_dir / name
        sensor_dir.mkdir(parents=True, exist_ok=True)

        # Camera images (RGB, depth, segmentation)
        if hasattr(data, "save_to_disk"):
            filepath = sensor_dir / f"{data.frame:06d}.png"
            data.save_to_disk(str(filepath))
            logger.debug("Saved %s frame %d -> %s", name, data.frame, filepath)

        # LiDAR point cloud
        elif hasattr(data, "save_to_disk"):
            filepath = sensor_dir / f"{data.frame:06d}.ply"
            data.save_to_disk(str(filepath))

        # Other sensor data (collision, GNSS, IMU) — log to file
        else:
            filepath = sensor_dir / "log.txt"
            with open(filepath, "a") as f:
                f.write(f"frame={data.frame} timestamp={data.timestamp} {data}\n")

    def destroy_all(self) -> None:
        """Stop and destroy all managed sensors.

        Always call this during cleanup, preferably in a ``finally`` block.
        """
        for sensor in self._sensors:
            try:
                sensor.stop()
            except Exception:
                pass
            try:
                sensor.destroy()
            except Exception as e:
                logger.warning("Error destroying sensor: %s", e)

        self._sensors.clear()
        self._queues.clear()
        self._sensor_names.clear()
        logger.info("All sensors destroyed.")


def _enqueue(weak_q: weakref.ref, data: Any) -> None:
    """Callback that places sensor data into a queue (via weak reference)."""
    q = weak_q()
    if q is not None:
        q.put(data)
