#!/bin/bash

SESSION="llm-serving"

# 如果session已存在，先提示，不重复创建
tmux has-session -t $SESSION 2>/dev/null
if [ $? -eq 0 ]; then
    echo "会话 '$SESSION' 已经在运行，直接连接："
    echo "  tmux attach -t $SESSION"
    exit 0
fi

echo "正在启动所有服务..."

# 创建session，第一个窗口跑SGLang
tmux new-session -d -s $SESSION -n sglang
tmux send-keys -t $SESSION:sglang "source /mnt/d/sglang-env/bin/activate && python -m sglang.launch_server --model-path Qwen/Qwen2.5-1.5B-Instruct --port 30000 --host 0.0.0.0 --mem-fraction-static 0.7 --enable-metrics" C-m

# 窗口2：FastAPI网关（先等10秒，给SGLang一点启动时间，避免网关起来时SGLang还没准备好）
tmux new-window -t $SESSION -n gateway
tmux send-keys -t $SESSION:gateway "source /mnt/d/sglang-env/bin/activate && cd ~/llm-serving && sleep 15 && fastapi run app/main.py --port 9000" C-m

# 窗口3：Prometheus
tmux new-window -t $SESSION -n prometheus
tmux send-keys -t $SESSION:prometheus "cd /mnt/d/prometheus_setup/prometheus-3.9.0.linux-amd64 && ./prometheus --config.file=prometheus.yml --storage.tsdb.path=/mnt/d/prometheus_setup/data" C-m

# 窗口4：Grafana
tmux new-window -t $SESSION -n grafana
tmux send-keys -t $SESSION:grafana "sudo grafana-server --homepath=/usr/share/grafana --config=/etc/grafana/grafana.ini" C-m

echo "全部启动完成！"
echo ""
echo "查看/切换窗口："
echo "  tmux attach -t $SESSION       # 进入会话"
echo "  Ctrl+b 然后按数字键 0-3        # 切换到对应窗口 (0=sglang,1=gateway,2=prometheus,3=grafana)"
echo "  Ctrl+b 然后按 d                # 退出查看但不关闭服务（detach）"
echo ""
echo "SGLang大约需要1-2分钟启动，网关会自动等待15秒后再启动"
echo ""
echo "服务地址："
echo "  SGLang:     http://localhost:30000"
echo "  网关:       http://localhost:9000"
echo "  Prometheus: http://localhost:9090"
echo "  Grafana:    http://localhost:3000"
