#!/usr/bin/env python3
"""
Generate gRPC Python stubs from controller.proto.
Run this script once after install:
    python generate_proto.py
"""
import subprocess
import sys
import os

PROTO_FILE = "proto/controller.proto"
OUT_DIR = "src/matrix_sdk"

os.makedirs(OUT_DIR, exist_ok=True)

cmd = [
    sys.executable, "-m", "grpc_tools.protoc",
    "-I", "proto",
    f"--python_out={OUT_DIR}",
    f"--grpc_python_out={OUT_DIR}",
    PROTO_FILE,
]

result = subprocess.run(cmd)
if result.returncode == 0:
    print(f"✅ Proto stubs generated into {OUT_DIR}/")
else:
    print("❌ Proto generation failed. Make sure grpcio-tools is installed.")
    sys.exit(1)
