# File Role:        彩色日志输出
# Dependencies:     colorlog
# Related Modules:  main.py, scraper.py, excel_utils.py
# Public API:       setup_logger(), logger

"""
日志模块
使用colorlog实现彩色日志输出
"""

import logging
import os
from datetime import datetime
from colorlog import ColoredFormatter


# 设置彩色日志记录器，支持控制台和文件输出
def setup_logger(name="PeugeotScraper", log_dir="logs", level=logging.DEBUG):
    os.makedirs(log_dir, exist_ok=True)
    
    logger = logging.getLogger(name)
    logger.setLevel(level)
    
    if logger.handlers:
        return logger
    
    console_format = (
        "%(log_color)s[%(asctime)s][%(levelname)s][%(name)s:%(lineno)d] %(message)s%(reset)s"
    )
    
    file_format = "[%(asctime)s][%(levelname)s][%(name)s:%(lineno)d] %(message)s"
    
    log_colors = {
        'DEBUG': 'cyan',
        'INFO': 'green',
        'WARNING': 'yellow',
        'ERROR': 'red',
        'CRITICAL': 'red,bg_white',
    }
    
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.DEBUG)
    console_formatter = ColoredFormatter(
        console_format,
        datefmt="%H:%M:%S",
        log_colors=log_colors
    )
    console_handler.setFormatter(console_formatter)
    logger.addHandler(console_handler)
    
    log_filename = os.path.join(
        log_dir, 
        f"scraper_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
    )
    file_handler = logging.FileHandler(log_filename, encoding='utf-8')
    file_handler.setLevel(logging.DEBUG)
    file_formatter = logging.Formatter(file_format, datefmt="%Y-%m-%d %H:%M:%S")
    file_handler.setFormatter(file_formatter)
    logger.addHandler(file_handler)
    
    return logger


# 创建全局日志记录器
logger = setup_logger()
