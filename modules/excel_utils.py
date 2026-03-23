# File Role:        Excel文件创建和数据保存
# Dependencies:     openpyxl, modules.logger
# Related Modules:  main.py
# Public API:       ExcelManager

"""
Excel工具模块
使用OpenPyXL处理Excel文件的创建和数据保存（线程安全版）
"""

import os
import threading
from openpyxl import Workbook, load_workbook
from openpyxl.utils import get_column_letter
from modules.logger import logger


# Excel管理类，负责创建Excel文件和保存数据（线程安全）
class ExcelManager:
    
    # 表头定义
    HEADERS = [
        "品牌", "车型", "子车型", "型号", "年款", "发动机",
        "燃料类型", "变速箱", "座位数", "驱动形式", "价格",
        "车型配置网址", "网站来源", "数据来源"
    ]
    
    # 初始化Excel管理器，设置输出目录和文件名
    def __init__(self, output_dir="output", filename="peugeot_data.xlsx"):
        self.output_dir = output_dir
        self.filename = filename
        self.filepath = os.path.join(output_dir, filename)
        self.workbook = None
        self.worksheet = None
        self.current_row = 1
        self._lock = threading.Lock()
        self._init_workbook()
    
    # 初始化工作簿，加载已有文件或创建新文件
    def _init_workbook(self):
        os.makedirs(self.output_dir, exist_ok=True)
        
        if os.path.exists(self.filepath):
            self.workbook = load_workbook(self.filepath)
            self.worksheet = self.workbook.active
            self.current_row = self.worksheet.max_row + 1
        else:
            self.workbook = Workbook()
            self.worksheet = self.workbook.active
            self.worksheet.title = "Peugeot车型数据"
            self._setup_headers()
            self.current_row = 2
    
    # 设置表头样式和列宽
    def _setup_headers(self):
        for col, header in enumerate(self.HEADERS, 1):
            self.worksheet.cell(row=1, column=col, value=header)
        
        column_widths = {
            1: 10, 2: 15, 3: 15, 4: 40, 5: 8, 6: 10,
            7: 12, 8: 15, 9: 10, 10: 10, 11: 15,
            12: 50, 13: 25, 14: 20
        }
        for col, width in column_widths.items():
            self.worksheet.column_dimensions[get_column_letter(col)].width = width
    
    # 保存一条发动机数据（线程安全）
    def save_engine_data(self, data):
        with self._lock:
            for col, header in enumerate(self.HEADERS, 1):
                value = data.get(header, "")
                self.worksheet.cell(row=self.current_row, column=col, value=value)
            
            self.current_row += 1
    
    # 批量保存发动机数据（线程安全）
    def save_engine_data_batch(self, data_list):
        with self._lock:
            for data in data_list:
                self._save_row_unsafe(data)
            
            self.workbook.save(self.filepath)
            logger.info(f"已保存 {len(data_list)} 条数据到Excel")
    
    # 保存单行数据（内部方法，不加锁）
    def _save_row_unsafe(self, data):
        for col, header in enumerate(self.HEADERS, 1):
            value = data.get(header, "")
            self.worksheet.cell(row=self.current_row, column=col, value=value)
        
        self.current_row += 1
    
    # 保存Excel文件（线程安全）
    def _save_file(self):
        with self._lock:
            self.workbook.save(self.filepath)
    
    # 获取统计信息，返回总行数和文件路径
    def get_stats(self):
        with self._lock:
            return {
                "total_rows": self.current_row - 2,
                "file_path": self.filepath
            }
