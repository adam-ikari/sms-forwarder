# IFLOW.md - SMS Forwarder Project

## 项目概述

这是一个使用Termux API的短信转发程序，允许用户根据自定义关键字过滤短信，并按照指定格式转发到其他目标（如Webhook或指定手机号码）。

**项目类型：** Python应用程序
**主要功能：**
- 监听设备上的短信
- 根据配置的关键字过滤短信
- 按照自定义格式转发符合条件的短信
- 支持转发到Webhook URL或指定手机号码

## 项目结构

- `sms_forwarder.py` - 主程序文件，包含短信转发的核心逻辑
- `config.json` - 配置文件，用于设置关键字、转发格式等参数
- `requirements.txt` - Python依赖文件
- `start.sh` - 启动脚本，检查依赖并运行主程序
- `README.md` - 项目说明文档
- `sms_forwarder.log` - 程序运行日志文件

## 核心功能

### 1. 短信接收功能
- 使用`termux-sms-inbox`命令获取短信
- 解析短信内容，提取发件人、内容等信息

### 2. 关键字过滤功能
- 支持配置多个关键字（`keywords`数组）
- 检查短信内容是否包含任一关键字
- 只有包含关键字的短信才会被处理

### 3. 自定义转发内容格式
- 支持使用占位符自定义转发内容格式
- 占位符包括：`{time}`, `{sender}`, `{content}`, `{number}`
- 格式在`forward_format`配置项中定义

### 4. 转发功能
- 支持转发到Webhook URL（通过HTTP POST请求）
- 支持转发到指定手机号码（使用`termux-sms-send`命令）

## 配置说明

`config.json`文件包含以下配置项：

- `keywords`: 关键字数组，用于过滤短信
- `forward_format`: 转发内容的格式模板
- `webhook_url`: Webhook URL（可选）
- `phone_numbers`: 目标手机号码数组（可选）
- `polling_interval`: 轮询间隔（秒）

## 运行方式

### 依赖安装
```bash
pkg install python termux-api
pip install requests
```

### 启动程序
```bash
./start.sh
```

或者直接运行：
```bash
python sms_forwarder.py
```

## 开发约定

- 使用Python 3编写
- 代码使用UTF-8编码
- 遵循PEP 8代码风格
- 使用logging模块进行日志记录
- 使用JSON格式存储配置

## 使用场景

- 监控特定关键词的短信（如验证码、银行通知等）
- 将重要短信转发到其他设备或平台
- 自动处理和分发短信内容