#!/bin/bash
# 启动短信转发程序的脚本

echo "启动短信转发程序..."

# 检查是否安装了termux-api
if ! command -v termux-sms-inbox &> /dev/null; then
    echo "错误: 未找到termux-api，请先安装termux-api包"
    echo "运行以下命令安装:"
    echo "pkg install termux-api"
    exit 1
fi

# 检查Python依赖
if ! python -c "import requests" &> /dev/null; then
    echo "错误: 未找到requests库，请先安装Python依赖"
    echo "运行以下命令安装:"
    echo "pip install requests"
    exit 1
fi

# 启动程序
python sms_forwarder.py