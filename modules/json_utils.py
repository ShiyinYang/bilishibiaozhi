# File Role:        JSON数据管理
# Dependencies:     json, os, modules.logger
# Related Modules:  main.py, scraper.py
# Public API:       JsonManager, save_main_models(), save_main_models_dedup(), load_main_models(), save_secondary_type1(), save_secondary_type1_dedup(), load_secondary_type1(), save_secondary_type2(), save_secondary_type2_dedup(), load_secondary_type2(), get_stats()

"""
JSON数据管理模块
负责车型数据的JSON文件读写操作
"""

import json
import os
from datetime import datetime
from modules.logger import logger


# JSON数据管理类
class JsonManager:
    
    # 初始化JSON管理器
    def __init__(self, data_dir="data"):
        self.data_dir = data_dir
        self.main_models_file = os.path.join(data_dir, "main_models.json")
        self.secondary_type1_file = os.path.join(data_dir, "secondary_type1.json")
        self.secondary_type2_file = os.path.join(data_dir, "secondary_type2.json")
        self.failed_trims_file = os.path.join(data_dir, "failed_trims.json")
        
        os.makedirs(data_dir, exist_ok=True)
    
    # 保存主车型列表到JSON
    def save_main_models(self, models):
        data = {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "count": len(models),
            "models": models
        }
        
        try:
            with open(self.main_models_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            logger.info(f"已保存 {len(models)} 个主车型到 {self.main_models_file}")
            return True
        except Exception as e:
            logger.error(f"保存主车型失败: {e}")
            return False
    
    # 保存主车型列表到JSON（去重模式）
    def save_main_models_dedup(self, models):
        # 读取已有的车型
        existing_models = self.load_main_models()
        
        # 使用URL去重
        existing_urls = {model['url'] for model in existing_models}
        
        # 只添加新的URL
        new_models = [model for model in models if model['url'] not in existing_urls]
        
        # 合并
        all_models = existing_models + new_models
        
        return self.save_main_models(all_models)
    
    # 从JSON读取主车型列表
    def load_main_models(self):
        try:
            if not os.path.exists(self.main_models_file):
                logger.warning(f"主车型文件不存在: {self.main_models_file}")
                return []
            
            with open(self.main_models_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            models = data.get("models", [])
            logger.info(f"从 {self.main_models_file} 读取到 {len(models)} 个主车型")
            return models
        except Exception as e:
            logger.error(f"读取主车型失败: {e}")
            return []
    
    # 保存二级车型类型1到JSON
    def save_secondary_type1(self, models):
        data = {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "count": len(models),
            "models": models
        }
        
        try:
            with open(self.secondary_type1_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            logger.info(f"已保存 {len(models)} 个二级车型(type1)到 {self.secondary_type1_file}")
            return True
        except Exception as e:
            logger.error(f"保存二级车型(type1)失败: {e}")
            return False
    
    # 保存二级车型类型1到JSON（去重模式）
    def save_secondary_type1_dedup(self, models):
        # 读取已有的车型
        existing_models = self.load_secondary_type1()
        
        # 使用URL去重
        existing_urls = {model['url'] for model in existing_models}
        
        # 只添加新的URL
        new_models = [model for model in models if model['url'] not in existing_urls]
        
        # 合并
        all_models = existing_models + new_models
        
        return self.save_secondary_type1(all_models)
    
    # 从JSON读取二级车型类型1
    def load_secondary_type1(self):
        try:
            if not os.path.exists(self.secondary_type1_file):
                logger.warning(f"二级车型(type1)文件不存在: {self.secondary_type1_file}")
                return []
            
            with open(self.secondary_type1_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            models = data.get("models", [])
            logger.info(f"从 {self.secondary_type1_file} 读取到 {len(models)} 个二级车型(type1)")
            return models
        except Exception as e:
            logger.error(f"读取二级车型(type1)失败: {e}")
            return []
    
    # 保存二级车型类型2到JSON
    def save_secondary_type2(self, models):
        data = {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "count": len(models),
            "models": models
        }
        
        try:
            with open(self.secondary_type2_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            logger.info(f"已保存 {len(models)} 个二级车型(type2)到 {self.secondary_type2_file}")
            return True
        except Exception as e:
            logger.error(f"保存二级车型(type2)失败: {e}")
            return False
    
    # 保存二级车型类型2到JSON（去重模式）
    def save_secondary_type2_dedup(self, models):
        # 读取已有的车型
        existing_models = self.load_secondary_type2()
        
        # 使用URL去重
        existing_urls = {model['url'] for model in existing_models}
        
        # 只添加新的URL
        new_models = [model for model in models if model['url'] not in existing_urls]
        
        # 合并
        all_models = existing_models + new_models
        
        return self.save_secondary_type2(all_models)
    
    # 从JSON读取二级车型类型2
    def load_secondary_type2(self):
        try:
            if not os.path.exists(self.secondary_type2_file):
                logger.warning(f"二级车型(type2)文件不存在: {self.secondary_type2_file}")
                return []
            
            with open(self.secondary_type2_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            models = data.get("models", [])
            logger.info(f"从 {self.secondary_type2_file} 读取到 {len(models)} 个二级车型(type2)")
            return models
        except Exception as e:
            logger.error(f"读取二级车型(type2)失败: {e}")
            return []
    
    # 保存失败的子车型记录
    def save_failed_trims(self, failed_trims):
        existing = self.load_failed_trims()
        
        all_failed = existing + failed_trims
        
        data = {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "count": len(all_failed),
            "failed_trims": all_failed
        }
        
        try:
            with open(self.failed_trims_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            logger.info(f"已保存 {len(failed_trims)} 条失败记录到 {self.failed_trims_file}")
            return True
        except Exception as e:
            logger.error(f"保存失败记录失败: {e}")
            return False
    
    # 读取失败的子车型记录
    def load_failed_trims(self):
        try:
            if not os.path.exists(self.failed_trims_file):
                return []
            
            with open(self.failed_trims_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            return data.get("failed_trims", [])
        except Exception as e:
            return []
    
    # 获取所有文件的统计信息
    def get_stats(self):
        stats = {}
        
        for file_type, file_path in [
            ("主车型", self.main_models_file),
            ("二级车型1", self.secondary_type1_file),
            ("二级车型2", self.secondary_type2_file)
        ]:
            if os.path.exists(file_path):
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        data = json.load(f)
                    stats[file_type] = {
                        "count": data.get("count", 0),
                        "timestamp": data.get("timestamp", "未知"),
                        "file_path": file_path
                    }
                except:
                    stats[file_type] = {"count": 0, "timestamp": "读取失败", "file_path": file_path}
            else:
                stats[file_type] = {"count": 0, "timestamp": "文件不存在", "file_path": file_path}
        
        return stats
