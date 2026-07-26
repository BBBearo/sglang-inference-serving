# 项目进度记录

## Week 1 完成情况

### 1. SGLang RadixAttention 实验
- 场景：共享system prompt的多请求（模拟客服/助手场景）
- 开启RadixAttention: TTFT 79.69ms
- 关闭RadixAttention: TTFT 256.58ms
- 结论：TTFT降低约69%，P90尾部延迟降低约6倍

### 2. vLLM 对比实验
- 同模型（Qwen2.5-1.5B）、同数据集对比
- SGLang明显更快，但发现vLLM在WSL2环境下因UVA特性不可用被迫降级（V1 runner，可能禁用CUDA graph）
- 结论：数字不直接采用倍数对比，改用"分析根因"作为面试素材

### 3. FastAPI网关封装
- 实现请求校验、流式转发、健康检查、延迟记录
- 端口9000，转发至SGLang(30000)

### 4. 端到端压测（网关层）
- P50 TTFT: 188.62ms（达标 <200ms）
- P90/P99 TTFT: ~24700ms（明显异常，怀疑并发下的KV Cache抢占/排队）
- 待办：后续有空可以深挖SGLang日志里的queue-req指标定位根因

## 环境信息
- WSL2 Ubuntu，Ubuntu本体+venv均已迁移至D盘
- SGLang venv: /mnt/d/sglang-env
- vLLM venv: /mnt/d/vllm-env
- GPU: RTX 4060 8GB, CUDA 13.1驱动

## Week 2 完成情况

### Prometheus + Grafana 监控系统
- SGLang 加 `--enable-metrics` 参数，打开 `/metrics` 端点（Prometheus格式）
- Prometheus 部署在D盘（`/mnt/d/prometheus_setup`），配置5秒间隔抓取SGLang metrics
- Grafana 部署（WSL2无systemd，改用 `grafana-server` 直接命令启动+后台运行）
- Dashboard搭建完成，包含3个面板：
  1. 请求吞吐量 (req/s) — `rate(sglang:num_requests_total[1m])`
  2. 平均TTFT (秒) — `rate(sglang:time_to_first_token_seconds_sum[1m]) / rate(sglang:time_to_first_token_seconds_count[1m])`
  3. 排队请求数/排队耗时 — `sglang:queue_time_seconds_sum`

### 关键发现：排除了"请求排队"作为TTFT异常尖峰的根因
- Week 1压测中发现P90/P99 TTFT从~200ms异常飙升至25秒
- 最初怀疑是并发请求排队导致（queue_time假设）
- 通过Grafana实时监控验证：压测期间 queue_time_seconds_sum 增量仅约0.0125秒，远不足以解释25秒的延迟异常
- **排队假设被排除**，重新定位怀疑方向：
  1. KV Cache显存不足触发的抢占重算（preemption）——发生在处理中途，不计入queue_time
  2. WSL2虚拟化层的资源调度开销（与此前CUDA graph、UVA问题同源）
  3. FastAPI网关层在高并发下的转发开销
- 结论：该异常大概率是WSL2本地开发环境的特有限制，非生产Linux环境的典型行为；已用监控数据完成根因排除、缩小问题范围，作为系统排查能力的实证素材保留

### 环境信息补充
- Prometheus: v3.9.0, 存储路径 `/mnt/d/prometheus_setup/data`
- Grafana: v13.1.0, 无systemd环境下手动启动

## Week 3 完成情况

### 结构化输出 + Function Calling
- 用SGLang的response_format（json_schema）实现强制JSON输出
- 踩坑记录：response_format必须放在请求体顶层，不能像OpenAI SDK那样包在extra_body里
- Function calling demo验证：3个测试case（查天气/找餐厅/闲聊）全部正确路由到对应函数或识别为无需调用

### Docker化
- Dockerfile基于nvcr.io/nvidia/pytorch:24.10-py3，装SGLang，GPU直通验证通过，CUDA graph正常启用（无性能损失）
- 踩坑记录：Docker Desktop默认把镜像数据存C盘，一次build（~15GB镜像）导致C盘再次爆满；已将存储位置迁移至D盘
- docker-compose编排SGLang+Prometheus+Grafana三个服务，容器间用服务名通信（非localhost）
- 用具名卷(hf-cache)持久化模型权重，容器重启无需重新下载
- 一条命令 `docker compose up -d` 拉起完整系统

### 关键学习
- Docker解决的是"环境一致性、可移植性"问题，不解决硬件资源（显存/算力）限制本身
- 容器内外网络寻址方式不同：浏览器访问用localhost+端口映射，容器间通信用服务名
