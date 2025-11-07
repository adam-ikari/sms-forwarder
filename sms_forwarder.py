#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Termux短信转发程序
支持自定义关键字和转发内容格式
"""

import os
import sys
import time
import subprocess
import json
import re
import logging
from datetime import datetime
import requests

class SMSForwarder:
    """短信转发器类"""
    
    def __init__(self, config_file="config.json"):
        self.config_file = config_file
        self.setup_logging()  # 先设置日志
        self.load_config()
        
    def setup_logging(self):
        """设置日志"""
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler('sms_forwarder.log', encoding='utf-8'),
                logging.StreamHandler(sys.stdout)
            ]
        )
        self.logger = logging.getLogger(__name__)
        
    def load_config(self):
        """加载配置文件"""
        default_config = {
            "keywords": ["关键词1", "关键词2"],  # 转发关键字列表
            "forward_format": "【短信转发】时间: {time}, 发件人: {sender}, 内容: {content}",  # 转发格式
            "webhook_url": "",  # Webhook URL用于转发
            "phone_numbers": [],  # 指定手机号码转发
            "polling_interval": 5  # 轮询间隔(秒)
        }
        
        if os.path.exists(self.config_file):
            with open(self.config_file, 'r', encoding='utf-8') as f:
                config = json.load(f)
                # 使用默认配置中的键，但保留用户配置的值
                for key, value in default_config.items():
                    if key not in config:
                        config[key] = value
        else:
            config = default_config
            # 创建默认配置文件
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(config, f, ensure_ascii=False, indent=2)
                
        self.config = config
        self.logger.info(f"配置已加载: {self.config_file}")
        
    def get_sms(self):
        """获取短信"""
        try:
            # 使用termux-sms-inbox获取短信
            result = subprocess.run(['termux-sms-inbox'], capture_output=True, text=True, timeout=10)
            if result.returncode == 0:
                return json.loads(result.stdout)
            else:
                self.logger.error(f"获取短信失败: {result.stderr}")
                return []
        except subprocess.TimeoutExpired:
            self.logger.error("获取短信超时")
            return []
        except Exception as e:
            self.logger.error(f"获取短信异常: {e}")
            return []
            
    def check_keywords(self, message):
        """检查短信内容是否包含关键字"""
        content = message.get('body', '').lower()
        for keyword in self.config['keywords']:
            if keyword.lower() in content:
                return True
        return False
        
    def format_message(self, message):
        """格式化短信内容"""
        formatted = self.config['forward_format'].format(
            time=datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            sender=message.get('sender', '未知'),
            content=message.get('body', ''),
            number=message.get('number', '')
        )
        return formatted
        
    def forward_message(self, formatted_message):
        """转发短信"""
        success = True
        
        # 如果配置了Webhook URL，则发送到Webhook
        if self.config.get('webhook_url'):
            try:
                response = requests.post(
                    self.config['webhook_url'],
                    json={'message': formatted_message},
                    timeout=10
                )
                if response.status_code == 200:
                    self.logger.info(f"Webhook转发成功: {formatted_message}")
                else:
                    self.logger.error(f"Webhook转发失败，状态码: {response.status_code}")
                    success = False
            except Exception as e:
                self.logger.error(f"Webhook转发异常: {e}")
                success = False
                
        # 如果配置了手机号码，则发送短信到这些号码
        if self.config.get('phone_numbers'):
            for number in self.config['phone_numbers']:
                try:
                    # 发送短信到指定号码
                    subprocess.run([
                        'termux-sms-send',
                        '-n', number
                    ], input=formatted_message, text=True, timeout=10)
                    self.logger.info(f"短信转发到 {number} 成功: {formatted_message}")
                except Exception as e:
                    self.logger.error(f"短信转发到 {number} 失败: {e}")
                    success = False
                    
        return success
        
    def run(self):
        """运行主程序"""
        self.logger.info("短信转发程序启动")
        self.logger.info(f"监听关键字: {', '.join(self.config['keywords'])}")
        
        while True:
            try:
                # 获取所有短信
                sms_list = self.get_sms()
                
                for sms in sms_list:
                    # 检查是否包含关键字
                    if self.check_keywords(sms):
                        # 格式化消息
                        formatted_msg = self.format_message(sms)
                        
                        # 转发消息
                        if self.forward_message(formatted_msg):
                            self.logger.info(f"成功转发短信: {sms.get('body', '')[:50]}...")
                        else:
                            self.logger.error(f"转发失败: {sms.get('body', '')[:50]}...")
                
                # 等待指定时间后再次检查
                time.sleep(self.config['polling_interval'])
                
            except KeyboardInterrupt:
                self.logger.info("程序被用户中断")
                break
            except Exception as e:
                self.logger.error(f"程序运行出错: {e}")
                time.sleep(5)  # 出错后等待5秒再继续

def main():
    """主函数"""
    forwarder = SMSForwarder()
    forwarder.run()

if __name__ == "__main__":
    main()