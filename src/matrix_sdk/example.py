#!/usr/bin/env python3
"""
Example: register a Python service with matrix-controller.

Run:
    python -m matrix_sdk.example
"""
import logging
import signal
import sys
import time

from matrix_sdk import MatrixClient

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")

INSTANCE_ID = "py-svc-001"

def main() -> None:
    client = MatrixClient("127.0.0.1:13000")

    # Register
    client.register(INSTANCE_ID, "my-python-service", "127.0.0.1:5000", "http")

    # Heartbeat every 10 s
    client.start_heartbeat(INSTANCE_ID, interval=10)

    def _shutdown(sig, frame):
        print("\nShutting down...")
        client.stop_heartbeat()
        client.deregister(INSTANCE_ID)
        client.close()
        sys.exit(0)

    signal.signal(signal.SIGINT, _shutdown)
    signal.signal(signal.SIGTERM, _shutdown)

    print("Service running. Press Ctrl+C to stop.")
    while True:
        time.sleep(1)


if __name__ == "__main__":
    main()
