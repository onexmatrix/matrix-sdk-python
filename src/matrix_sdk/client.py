"""
matrix_sdk — Python SDK for Matrix Controller.

Usage:
    from matrix_sdk import MatrixClient
    import time

    client = MatrixClient("127.0.0.1:13000")
    client.register("py-svc-001", "my-python-service", "127.0.0.1:5000", "http")
    client.start_heartbeat("py-svc-001", interval=10)
    # ... on shutdown:
    client.stop_heartbeat()
    client.deregister("py-svc-001")
    client.close()
"""

from __future__ import annotations

import logging
import threading
import time
from typing import Optional

import grpc

# These are generated from proto/controller.proto via generate_proto.py
# Run: python generate_proto.py
try:
    from matrix_sdk import controller_pb2, controller_pb2_grpc
except ImportError:
    # Fallback import prefix when installed as package
    from . import controller_pb2, controller_pb2_grpc  # type: ignore

logger = logging.getLogger("matrix_sdk")


class MatrixClient:
    """
    Python client for the Matrix Controller gRPC API.

    Provides service registration, heartbeat keepalive and deregistration.
    """

    def __init__(self, target: str) -> None:
        """
        Connect to matrix-controller.

        Args:
            target: host:port of matrix-controller, e.g. "127.0.0.1:13000"
        """
        self._channel = grpc.insecure_channel(target)
        self._stub = controller_pb2_grpc.RegistryStub(self._channel)
        self._heartbeat_thread: Optional[threading.Thread] = None
        self._heartbeat_stop = threading.Event()
        logger.info("[MatrixClient] Connected to %s", target)

    # ── Registration ──────────────────────────────────────────────────────────

    def register(
        self,
        instance_id: str,
        service_name: str,
        endpoint: str,
        protocol: str = "http",
        weight: int = 100,
    ) -> bool:
        """
        Register a service instance with matrix-controller.

        Returns:
            True if registration succeeded, False otherwise.
        """
        instance = controller_pb2.Instance(
            id=instance_id,
            service_name=service_name,
            endpoint=endpoint,
            protocol=protocol,
            weight=weight,
            status=controller_pb2.InstanceStatus.UP,
        )
        try:
            resp = self._stub.RegisterInstance(
                controller_pb2.RegisterInstanceRequest(instance=instance)
            )
            if resp.success:
                logger.info(
                    "[MatrixClient] Registered %s (%s) at %s",
                    service_name, instance_id, endpoint,
                )
            else:
                logger.warning("[MatrixClient] Register failed: %s", resp.message)
            return resp.success
        except grpc.RpcError as e:
            logger.error("[MatrixClient] gRPC error on register: %s", e)
            return False

    def deregister(self, instance_id: str) -> bool:
        """
        Remove the instance from matrix-controller.

        Returns:
            True if deregistration succeeded, False otherwise.
        """
        try:
            resp = self._stub.DeregisterInstance(
                controller_pb2.DeregisterInstanceRequest(instance_id=instance_id)
            )
            logger.info("[MatrixClient] Deregistered %s: %s", instance_id, resp.message)
            return resp.success
        except grpc.RpcError as e:
            logger.error("[MatrixClient] gRPC error on deregister: %s", e)
            return False

    # ── Heartbeat ─────────────────────────────────────────────────────────────

    def start_heartbeat(self, instance_id: str, interval: float = 10.0) -> None:
        """
        Start sending periodic heartbeats in a background thread.

        Args:
            instance_id: the ID of the registered instance
            interval:    heartbeat interval in seconds (default 10)
        """
        if self._heartbeat_thread and self._heartbeat_thread.is_alive():
            logger.warning("[MatrixClient] Heartbeat already running.")
            return

        self._heartbeat_stop.clear()

        def _heartbeat_loop() -> None:
            while not self._heartbeat_stop.wait(timeout=interval):
                try:
                    self._stub.Heartbeat(
                        controller_pb2.HeartbeatRequest(instance_id=instance_id)
                    )
                    logger.debug("[MatrixClient] Heartbeat sent for %s", instance_id)
                except grpc.RpcError as e:
                    logger.warning("[MatrixClient] Heartbeat error: %s", e)

        self._heartbeat_thread = threading.Thread(
            target=_heartbeat_loop, daemon=True, name="matrix-heartbeat"
        )
        self._heartbeat_thread.start()
        logger.info(
            "[MatrixClient] Heartbeat started for %s every %.1fs", instance_id, interval
        )

    def stop_heartbeat(self) -> None:
        """Stop the background heartbeat thread."""
        self._heartbeat_stop.set()
        if self._heartbeat_thread:
            self._heartbeat_thread.join(timeout=5)
        logger.info("[MatrixClient] Heartbeat stopped.")

    # ── Lifecycle ─────────────────────────────────────────────────────────────

    def close(self) -> None:
        """Close the gRPC channel and stop heartbeat."""
        self.stop_heartbeat()
        self._channel.close()
        logger.info("[MatrixClient] Connection closed.")

    def __enter__(self) -> "MatrixClient":
        return self

    def __exit__(self, *_: object) -> None:
        self.close()
