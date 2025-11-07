#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Test script for SMS access
"""

import subprocess
import json
import logging
import sys

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def test_sms_access():
    """Test SMS access with improved error handling"""
    try:
        # Using termux-sms-list to get SMS (new command replaces termux-sms-inbox)
        result = subprocess.run(['termux-sms-list', '--message-limit=10'], capture_output=True, text=True, timeout=10)
        if result.returncode == 0:
            logger.info("Successfully accessed SMS")
            try:
                sms_data = json.loads(result.stdout)
                logger.info(f"Retrieved {len(sms_data)} SMS messages")
            except json.JSONDecodeError:
                logger.error("Failed to parse SMS data as JSON")
        else:
            # Check if it's a permission error
            error_output = result.stderr.lower()
            logger.info(f"Error output: {result.stderr}")
            if "permission" in error_output or "denied" in error_output:
                logger.error("SMS access failed: Permission denied. Please ensure Termux:API app is installed and granted SMS permissions.")
                logger.error("Please manually grant SMS permissions to Termux:API in Android settings.")
            elif "no such file" in error_output or "not found" in error_output:
                logger.error("SMS access failed: termux-sms-list command not found. Please ensure termux-api package is installed.")
            elif "replaced by termux-sms-list" in result.stderr:
                logger.error("SMS access failed: termux-sms-inbox command has been replaced by termux-sms-list.")
            else:
                logger.error(f"SMS access failed: {result.stderr}")
    except FileNotFoundError:
        logger.error("SMS access failed: termux-sms-list command not found. Please ensure termux-api package is installed.")
    except subprocess.TimeoutExpired:
        logger.error("SMS access timed out")
    except Exception as e:
        logger.error(f"SMS access failed with exception: {e}")

if __name__ == "__main__":
    test_sms_access()