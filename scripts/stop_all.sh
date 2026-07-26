#!/bin/bash
SESSION="llm-serving"
tmux kill-session -t $SESSION 2>/dev/null && echo "已停止所有服务" || echo "没有正在运行的服务"
