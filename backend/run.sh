#!/bin/bash
# 启动基金策略决策 API 服务
cd "$(dirname "$0")"
export PYTHONPATH="$(dirname "$0")/..:$(dirname "$0")/../abu-master:$PYTHONPATH"
python3 main.py
