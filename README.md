# SGLang Inference Serving Platform

Production-grade LLM inference serving system built with **SGLang**, **FastAPI**, and **Docker** — featuring RadixAttention prefix-caching benchmarks, Prometheus/Grafana monitoring, and structured output/function calling support.

## Overview

This project deploys [Qwen2.5-1.5B-Instruct](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct) using [SGLang](https://github.com/sgl-project/sglang) as the inference engine, wrapped in a FastAPI gateway layer, fully containerized with Docker Compose, and monitored with Prometheus + Grafana.

## Architecture

```
Client
  │
  ▼
FastAPI Gateway (validation, streaming, latency tracking)
  │
  ▼
SGLang Inference Server (RadixAttention, CUDA Graph)
  │
  ▼
GPU (RTX 4060, 8GB VRAM)

Prometheus ──(scrapes metrics)──> SGLang
Grafana    ──(visualizes)───────> Prometheus
```

## Key Features

| Feature | Description |
|---|---|
| High-performance inference | SGLang with RadixAttention prefix caching |
| FastAPI gateway | Request validation, streaming (SSE), latency instrumentation |
| Structured output | JSON schema-constrained generation via `response_format` |
| Function calling | Schema-based tool-use routing for agentic applications |
| Containerized deployment | Docker Compose orchestration with GPU passthrough |
| Observability | Prometheus metrics + Grafana dashboards (throughput, TTFT, queue time) |

## Benchmark Results

### RadixAttention Impact (shared-prefix workload)

| Metric | RadixAttention ON | RadixAttention OFF | Improvement |
|---|---|---|---|
| Mean TTFT | 79.69 ms | 256.58 ms | **69% lower** |
| P90 TTFT | 117.16 ms | 712.32 ms | **~6x lower** |
| Request throughput | 2.60 req/s | 2.34 req/s | +11% |

Tested with 20 requests sharing a common system prompt, concurrency=4, using SGLang's built-in `bench_serving` tool with the `generated-shared-prefix` dataset.

### SGLang vs vLLM

Comparative benchmarking was performed against vLLM on identical hardware/model. Notably, vLLM's newer runner (`GPUModelRunnerV2`) failed under WSL2 due to unavailable UVA (Unified Virtual Addressing) support, requiring a fallback via `VLLM_USE_V2_MODEL_RUNNER=0`. This is a known WSL2-specific limitation, not representative of native Linux performance — raw throughput numbers from this comparison are reported for completeness but not used as headline metrics.

## Project Structure

```
llm-serving/
├── app/
│   └── main.py                  # FastAPI gateway
├── docker/
│   └── Dockerfile               # SGLang serving image
├── compose/
│   └── prometheus/
│       └── prometheus.yml       # Prometheus scrape config
├── docker-compose.yml            # Full stack orchestration
├── scripts/
│   ├── start_all.sh              # tmux-based local dev launcher
│   └── stop_all.sh
├── bench_gateway_ttft.py         # Gateway-level TTFT load test
├── structured_output_demo.py     # JSON schema-constrained generation
├── function_calling_demo.py      # Tool-use routing demo
└── PROGRESS.md                   # Development log
```

## Getting Started

### Prerequisites

- Docker Desktop with WSL2 backend and GPU support enabled
- NVIDIA GPU with CUDA-capable driver

### Run the full stack

```bash
docker compose up -d
```

This starts three services:

- **SGLang** — `http://localhost:30000` (inference API)
- **Prometheus** — `http://localhost:9090` (metrics)
- **Grafana** — `http://localhost:3000` (dashboards, default login `admin` / `admin`)

### Query the model

```bash
curl http://localhost:30000/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{"model": "Qwen/Qwen2.5-1.5B-Instruct", "messages": [{"role": "user", "content": "Hello"}]}'
```

### Structured output example

```bash
python3 structured_output_demo.py
```

Forces the model to emit schema-conformant JSON (e.g., `{"name": ..., "age": ..., "occupation": ..., "skills": [...]}`) using SGLang's `xgrammar`-backed constrained decoding.

### Function calling example

```bash
python3 function_calling_demo.py
```

Demonstrates schema-based tool selection: the model decides which function to call (or none) based on user intent, with parameter extraction.

## Monitoring

Grafana dashboards track:

- Request throughput (req/s)
- Mean TTFT (time to first token)
- Queue time / request backlog

Metrics are scraped every 5 seconds from SGLang's native `/metrics` endpoint (Prometheus format), exposed via `--enable-metrics`.

## Development Notes

This project was developed and tested on **WSL2 (Ubuntu) with an RTX 4060 (8GB VRAM)**. Several WSL2-specific issues were encountered and resolved during development, documented in [PROGRESS.md](./PROGRESS.md), including:

- CUDA Toolkit / `nvcc` setup for JIT kernel compilation
- vLLM UVA incompatibility under WSL2
- Docker Desktop disk image storage relocation (C: → D: drive)
- WSL distro migration to resolve disk space constraints

## License

This is a personal learning/portfolio project. SGLang is licensed under Apache 2.0.

