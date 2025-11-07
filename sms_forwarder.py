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
        self.processed_sms = set()  # 已处理短信的ID集合
        self.sms_timestamps = {}  # 短信处理时间戳
        self.processed_sms_file = 'processed_sms.json'  # 已处理短信的持久化文件
        self.own_phone_number = None  # 本机号码
        self.load_processed_sms()  # 启动时加载已处理的短信记录
        self.get_own_phone_number()  # 获取本机号码
        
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
        
    def load_processed_sms(self):
        """加载已处理的短信记录"""
        try:
            if os.path.exists(self.processed_sms_file):
                with open(self.processed_sms_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.processed_sms = set(data.get('processed_sms', []))
                    self.sms_timestamps = data.get('sms_timestamps', {})
                    # 转换时间戳字符串为浮点数
                    for key in self.sms_timestamps:
                        self.sms_timestamps[key] = float(self.sms_timestamps[key])
                self.logger.info(f"已加载 {len(self.processed_sms)} 条已处理短信记录")
            else:
                self.logger.info("未找到已处理短信记录文件，将创建新文件")
        except Exception as e:
            self.logger.error(f"加载已处理短信记录失败: {e}")
            self.processed_sms = set()
            self.sms_timestamps = {}
            
    def save_processed_sms(self):
        """保存已处理的短信记录"""
        try:
            data = {
                'processed_sms': list(self.processed_sms),
                'sms_timestamps': self.sms_timestamps
            }
            with open(self.processed_sms_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            self.logger.error(f"保存已处理短信记录失败: {e}")
        
    def load_processed_sms(self):
        """加载已处理的短信记录"""
        try:
            if os.path.exists(self.processed_sms_file):
                with open(self.processed_sms_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.processed_sms = set(data.get('processed_sms', []))
                    self.sms_timestamps = data.get('sms_timestamps', {})
                    # 转换时间戳为浮点数
                    for key in self.sms_timestamps:
                        self.sms_timestamps[key] = float(self.sms_timestamps[key])
                self.logger.info(f"已加载 {len(self.processed_sms)} 条已处理短信记录")
            else:
                self.logger.info("未找到已处理短信记录文件，将创建新文件")
        except Exception as e:
            self.logger.error(f"加载已处理短信记录失败: {e}")
            self.processed_sms = set()
            self.sms_timestamps = {}
            
    def get_own_phone_number(self):
        """获取本机号码"""
        try:
            # 尝试从配置文件中获取转发号码作为可能的本机号码
            configured_numbers = self.config.get('phone_numbers', [])
            if configured_numbers:
                self.own_phone_number = configured_numbers[0]
                self.logger.info(f"从配置文件获取可能的本机号码: {self.own_phone_number}")
                return
                
            # 如果配置文件中没有，尝试从联系人列表中获取
            result = subprocess.run(['termux-contact-list'], capture_output=True, text=True, timeout=10)
            if result.returncode == 0:
                contacts = json.loads(result.stdout)
                for contact in contacts:
                    if contact.get('name') == "Z.D. Chen":
                        self.own_phone_number = contact.get('number')
                        self.logger.info(f"从联系人获取本机号码: {self.own_phone_number}")
                        return
                        
            self.logger.warning("无法获取本机号码，将仅通过短信类型过滤自己发送的短信")
        except Exception as e:
            self.logger.error(f"获取本机号码失败: {e}")
        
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
            # 使用termux-sms-list获取短信 (新的命令替换旧的termux-sms-inbox)
            # 同时获取收件箱和发件箱的短信
            result = subprocess.run(['termux-sms-list', '--message-limit=20'], capture_output=True, text=True, timeout=10)
            if result.returncode == 0:
                all_sms = json.loads(result.stdout)
                
                # 获取已发送的短信，以便能够识别自己发送的短信
                sent_result = subprocess.run(['termux-sms-list', '--message-selection="type == 2"', '--message-limit=10'], capture_output=True, text=True, timeout=10)
                if sent_result.returncode == 0:
                    sent_sms = json.loads(sent_result.stdout)
                    # 将已发送短信也加入列表
                    all_sms.extend(sent_sms)
                
                return all_sms
            else:
                # Check if it's a permission error
                error_output = result.stderr.lower()
                if "permission" in error_output or "denied" in error_output:
                    self.logger.error("获取短信失败: 权限被拒绝。请确保Termux:API应用已安装并授予SMS权限。")
                    self.logger.error("请在Android设置中找到Termux:API应用，手动授予SMS相关权限。")
                elif "no such file" in error_output or "not found" in error_output:
                    self.logger.error("获取短信失败: 未找到termux-sms-list命令。请确保已安装termux-api包。")
                elif "replaced by termux-sms-list" in result.stderr:
                    self.logger.error("获取短信失败: termux-sms-list命令已被弃用，请使用termux-sms-list。")
                else:
                    self.logger.error(f"获取短信失败: {result.stderr}")
                return []
        except subprocess.TimeoutExpired:
            self.logger.error("获取短信超时")
            return []
        except FileNotFoundError:
            self.logger.error("获取短信失败: 未找到termux-sms-list命令。请确保已安装termux-api包。")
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
        # 获取短信收到时间，如果没有则使用当前时间
        received_time = message.get('received', datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
        
        formatted = self.config['forward_format'].format(
            time=datetime.now().strftime('%Y-%m-%d %H:%M:%S'),  # 转发时间
            sender=message.get('sender', '未知'),
            content=message.get('body', ''),
            number=message.get('number', ''),
            received_time=received_time  # 短信接收时间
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
        
        # Track consecutive failures to provide better error messages
        consecutive_failures = 0
        max_consecutive_failures = 3
        
        while True:
            try:
                # 获取所有短信
                sms_list = self.get_sms()
                
                # Check if we're consistently failing to get SMS
                if not sms_list:
                    consecutive_failures += 1
                    if consecutive_failures == max_consecutive_failures:
                        self.logger.warning("连续多次无法获取短信，请检查:")
                        self.logger.warning("1. Termux:API应用是否已安装")
                        self.logger.warning("2. Termux:API应用是否已授予SMS权限")
                        self.logger.warning("3. 在Android设置中手动授予SMS权限")
                        self.logger.warning("4. 重启Termux应用后重试")
                        consecutive_failures = 0  # Reset counter
                else:
                    consecutive_failures = 0  # Reset on success
                
                for sms in sms_list:
                    sms_id = sms.get('_id', None)
                    if sms_id is None:
                        continue  # 无法获取短信ID，跳过
                    
                    # 检查是否已处理过该短信
                    if sms_id in self.processed_sms:
                        continue  # 已处理过，跳过
                    
                    # 检查短信是否在5分钟内
                    received_time_str = sms.get('received', '')
                    if received_time_str:
                        try:
                            received_time = datetime.strptime(received_time_str, '%Y-%m-%d %H:%M:%S')
                            current_time = datetime.now()
                            time_diff = current_time - received_time
                            
                            # 如果短信超过5分钟，则跳过
                            if time_diff.total_seconds() > 300:  # 300秒 = 5分钟
                                continue
                        except ValueError:
                            # 如果时间格式不正确，跳过此短信
                            continue
                    
                    # 检查是否包含关键字
                    if self.check_keywords(sms):
                        # 检查是否是自己发送的短信
                        sender_number = sms.get('sender', '')
                        # 处理号码格式，去除可能的国家代码前缀
                        clean_sender_number = sender_number.replace('+86', '').replace('-', '').replace(' ', '')
                        clean_own_number = self.own_phone_number.replace('+86', '').replace('-', '').replace(' ', '') if self.own_phone_number else None
                        
                        # 检查短信类型是否为已发送
                        message_type = sms.get('type', 1)  # 1 = inbox, 2 = sent
                        
                        # 检查是否为本机发送的短信
                        is_own_sms = False
                        
                        # 最可靠的判断方式：短信类型为已发送 (type=2)
                        if message_type == 2:
                            is_own_sms = True
                        # 检查发件人是否为 "You" (这表示是自己发送的短信)
                        elif sender_number == "You":
                            is_own_sms = True
                        # 检查发件人是否为本机号码（如果已知）
                        elif self.own_phone_number and (sender_number == self.own_phone_number or 
                                                      clean_sender_number == clean_own_number):
                            is_own_sms = True
                        # 检查是否包含转发标记且发件人为本机号码或"You"
                        elif "【短信转发】" in sms.get('body', '') and (sender_number == "You" or 
                                (self.own_phone_number and (sender_number == self.own_phone_number or 
                                clean_sender_number == clean_own_number))):
                            is_own_sms = True
                            
                        if is_own_sms:
                            self.logger.info(f"跳过自己发送的短信: {sms.get('body', '')[:50]}...")
                            # 标记为已处理以避免重复检查
                            self.processed_sms.add(sms_id)
                            self.sms_timestamps[sms_id] = time.time()
                            self.save_processed_sms()  # 保存已处理短信记录
                            continue
                        
                        # 格式化消息
                        formatted_msg = self.format_message(sms)
                        
                        # 转发消息
                        if self.forward_message(formatted_msg):
                            # 标记为已处理
                            self.processed_sms.add(sms_id)
                            self.sms_timestamps[sms_id] = time.time()
                            self.save_processed_sms()  # 保存已处理短信记录
                            self.logger.info(f"成功转发短信: {sms.get('body', '')[:50]}...")
                        else:
                            self.logger.error(f"转发失败: {sms.get('body', '')[:50]}...")
                
                # 清理超过5分钟的已处理短信记录，防止内存泄漏
                current_time = time.time()
                expired_sms = []
                for sms_id, timestamp in self.sms_timestamps.items():
                    if current_time - timestamp > 300:  # 5分钟
                        expired_sms.append(sms_id)
                
                for sms_id in expired_sms:
                    self.sms_timestamps.pop(sms_id, None)
                    self.processed_sms.discard(sms_id)
                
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