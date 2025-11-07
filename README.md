# Termux短信转发程序

这是一个使用Termux API的短信转发程序，支持自定义关键字和转发内容格式。

## 功能特性

- 基于关键字过滤短信
- 支持多个关键字
- 可自定义转发内容格式
- 支持转发到Webhook或指定手机号码
- 可配置轮询间隔

## 安装要求

1. 安装Termux应用
2. 安装必要的Termux包：
   ```bash
   pkg install python termux-api
   ```
3. 安装Python依赖：
   ```bash
   pip install requests
   ```

## 配置说明

配置文件为`config.json`，包含以下参数：

- `keywords`: 关键字列表，用于过滤需要转发的短信
- `forward_format`: 转发内容的格式模板
- `webhook_url`: Webhook地址（可选）
- `phone_numbers`: 转发目标手机号码列表（可选）
- `polling_interval`: 轮询间隔（秒）

## 使用方法

1. 修改`config.json`配置文件，设置关键字和转发格式
2. 运行程序：
   ```bash
   python sms_forwarder.py
   ```

## 格式化参数

在`forward_format`中可以使用以下占位符：

- `{time}`: 当前时间
- `{sender}`: 发件人姓名（如果可用）
- `{content}`: 短信内容
- `{number}`: 发件人号码

## 示例配置

```json
{
  "keywords": ["验证码", "通知", "重要"],
  "forward_format": "【短信转发】{time} - 来自 {sender}: {content}",
  "webhook_url": "https://your-webhook-url.com",
  "phone_numbers": ["+8613800138000"],
  "polling_interval": 5
}
```

## 权限说明

程序需要以下权限：

- SMS权限：读取短信
- PHONE权限：发送短信（如果配置了转发到手机号码）

在Termux中可以通过以下命令授予权限：
```bash
termux-setup-storage
```