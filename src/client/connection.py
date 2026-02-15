"""
Establish and manage connections to a CARLA simulator server.

This module handles Step 1 of the workflow: creating a carla.Client instance
that communicates with a running CARLA server over TCP.
"""

import logging
from typing import Optional

import carla

logger = logging.getLogger(__name__)


def connect(
    host: str = "localhost",
    port: int = 2000,
    timeout_seconds: float = 10.0,
    worker_threads: int = 0,
) -> carla.Client:
    """Connect to a running CARLA server.

    Args:
        host: IP address of the CARLA server.
        port: TCP port (default 2000). The streaming port is automatically
              assigned as ``port + 1``.
        timeout_seconds: Maximum wait time for server responses.
        worker_threads: Number of async worker threads (0 = automatic).

    Returns:
        A connected ``carla.Client`` instance.

    Raises:
        RuntimeError: If the server is unreachable within the timeout.
    """
    logger.info("Connecting to CARLA server at %s:%d ...", host, port)
    client = carla.Client(host, port, worker_threads)
    set_timeout(client, timeout_seconds)

    # Verify the connection by fetching server version
    server_version = client.get_server_version()
    client_version = client.get_client_version()
    logger.info(
        "Connected — server version: %s, client version: %s",
        server_version,
        client_version,
    )

    if server_version != client_version:
        logger.warning(
            "Version mismatch between server (%s) and client (%s). "
            "This may cause unexpected behavior.",
            server_version,
            client_version,
        )

    return client


def set_timeout(client: carla.Client, timeout_seconds: float) -> None:
    """Update the client timeout.

    Args:
        client: An existing CARLA client.
        timeout_seconds: New timeout in seconds.
    """
    client.set_timeout(timeout_seconds)
    logger.debug("Client timeout set to %.1f s", timeout_seconds)
