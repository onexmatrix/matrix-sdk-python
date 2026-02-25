# matrix-sdk-python

<p align="center">
  <img src="https://img.shields.io/badge/Matrix-SDK%20Python-3776AB?style=for-the-badge" alt="Python SDK">
  <img src="https://img.shields.io/badge/Python-3.9+-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.9+">
  <img src="https://img.shields.io/badge/gRPC-1.63-00ADD8?style=for-the-badge" alt="gRPC">
  <img src="https://img.shields.io/badge/License-MIT-green?style=for-the-badge" alt="License">
</p>

> **Matrix 生态的 Python SDK** — 让 Python 服务（Flask/FastAPI/Django）快速接入 Matrix 服务注册与心跳体系。

---

## 架构设计

```
你的 Python 服务 (Flask / FastAPI / Django)
        │
        │ from matrix_sdk import MatrixClient
        ▼
┌──────────────────────────────────────────────┐
│            matrix-sdk-python                  │
│                                              │
│  client.register(id, name, ep, proto)        │ ─→ gRPC
│  client.start_heartbeat(id, interval)        │ ─→ gRPC  matrix-controller
│  client.deregister(id)                       │ ─→ gRPC  :13000
│                                              │
│  后台线程: threading.Thread (daemon=True)    │
│  底层: grpcio + protobuf                    │
└──────────────────────────────────────────────┘
```

### Proto Stubs 生成

```bash
# 安装 grpcio-tools 后运行一次
python generate_proto.py
# 输出: src/matrix_sdk/controller_pb2.py
#       src/matrix_sdk/controller_pb2_grpc.py
```

---

## 功能特性

- 🐍 **纯 Python**：无 native 编译依赖，`pip install` 即用
- 🔌 **上下文管理器**：支持 `with MatrixClient(...) as client:` 自动关闭
- 💓 **后台心跳线程**：`start_heartbeat(id, interval)` 使用 `threading.Thread(daemon=True)` 后台运行，`stop_heartbeat()` 可随时停止
- 🛡 **异常隔离**：gRPC 错误只写日志，不中断主服务
- 📝 **标准 logging**：集成 `logging.getLogger("matrix_sdk")`，项目自行决定 handler

---

## 目录结构

```
matrix-sdk-python/
├── pyproject.toml          # 包配置
├── generate_proto.py       # Proto Stubs 生成脚本
├── proto/
│   └── controller.proto    # gRPC 服务定义
└── src/
    └── matrix_sdk/
        ├── __init__.py     # 公开 MatrixClient
        ├── client.py       # 核心实现
        └── example.py      # 使用示例
```

---

## 快速开始

### 安装

```bash
# 从源码安装（开发模式）
pip install -e .

# 生成 proto stubs（首次或 proto 更新后）
python generate_proto.py
```

### 使用示例

```python
from matrix_sdk import MatrixClient

# 作为上下文管理器（推荐）
with MatrixClient("127.0.0.1:13000") as client:
    client.register("py-svc-001", "my-flask-app", "127.0.0.1:5000", "http")
    client.start_heartbeat("py-svc-001", interval=10)
    # 在此运行你的 Flask/FastAPI 应用...
```

### FastAPI 集成示例

```python
from contextlib import asynccontextmanager
from fastapi import FastAPI
from matrix_sdk import MatrixClient

matrix = MatrixClient("127.0.0.1:13000")

@asynccontextmanager
async def lifespan(app: FastAPI):
    matrix.register("fastapi-001", "my-fastapi", "127.0.0.1:8000", "http")
    matrix.start_heartbeat("fastapi-001", interval=10)
    yield
    matrix.stop_heartbeat()
    matrix.deregister("fastapi-001")
    matrix.close()

app = FastAPI(lifespan=lifespan)
```

### 运行示例

```bash
python -m matrix_sdk.example
```

---

## License

MIT © OneX Matrix
