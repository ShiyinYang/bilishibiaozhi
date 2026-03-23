# File Role:        页面类型检测与处理
# Dependencies:     modules.scraper, modules.excel_utils, modules.logger, modules.config
# Related Modules:  main.py, scraper.py
# Public API:       PageProcessor, process_model_page()

"""
页面处理器模块
处理不同类型的页面：详情页、二级页面、确认页面等
"""

import time
from modules.logger import logger
from modules.config import get_config, SELECTORS, TIMEOUTS, RETRY
from modules.json_utils import JsonManager


# 页面处理器，处理不同类型的页面
class PageProcessor:
    
    # 初始化页面处理器
    def __init__(self, scraper, excel_manager, config=None, processed_types=None, worker_id=None):
        self.scraper = scraper
        self.excel_manager = excel_manager
        self.config = config or get_config()
        self.processed_secondary_types = processed_types if processed_types is not None else set()
        self.worker_id = worker_id
        self._log_prefix = f"[W{worker_id}] " if worker_id else ""
    
    # 获取日志前缀
    def _log(self, level, msg):
        getattr(logger, level)(f"{self._log_prefix}{msg}")
    
    # 页面导航，带重试机制
    def _navigate_with_retry(self, url, max_retries=None):
        page = self.scraper.page
        max_retries = max_retries or RETRY["navigate"]
        
        for attempt in range(max_retries):
            try:
                page.goto(url, wait_until="load", timeout=self.config["timeout"])
                
                try:
                    page.wait_for_selector(
                        SELECTORS["page_load_indicators"],
                        timeout=TIMEOUTS["page_load"]
                    )
                except:
                    pass
                
                time.sleep(1)
                
                return True
            except Exception as e:
                if attempt < max_retries - 1:
                    self._log("warning", f"导航失败 (尝试 {attempt+1}/{max_retries}): {str(e)[:50]}")
                    time.sleep(TIMEOUTS["nav_retry_interval"])
                else:
                    self._log("error", f"导航失败，已达最大重试次数: {str(e)[:50]}")
                    raise e
        return False
    
    # 处理单个车型页面，支持递归处理二级页面
    def process_model_page(self, model_name, model_url, depth=0):
        page = self.scraper.page
        
        try:
            self._navigate_with_retry(model_url)
            
            self.scraper.handle_popup()
            
            # 检测页面类型（提取模式）
            page_type = self.scraper.detect_page_type(mode="extract")
            self._log("info", f"页面类型: {page_type} | {model_name}")
            
            if page_type == "unavailable":
                self._log("warning", f"车型已下架（配置不可用）: {model_name}")
                return []
            
            if page_type in ("secondary_type1", "secondary_type2"):
                return self._handle_secondary_page(model_name, model_url, page_type, depth)
            
            elif page_type == "confirm":
                return self._handle_confirm_page(model_name, model_url)
            
            elif page_type == "detail":
                return self._handle_detail_page(model_name, model_url)
            
            elif page_type == "list":
                self._log("warning", f"页面跳转回车型列表，跳过: {model_name}")
                return []
            
            else:
                self._log("warning", f"未适配页面，跳过: {model_name}")
                return []
                
        except Exception as e:
            error_msg = str(e)
            if "has been closed" in error_msg or "Target page" in error_msg:
                self._log("error", "浏览器意外关闭，请勿手动关闭浏览器窗口")
            else:
                self._log("error", f"错误: {model_name} - {error_msg[:50]}")
            return []
    
    # 处理详情页
    def _handle_detail_page(self, model_name, model_url):
        self.scraper.handle_secondary_confirmation()
        
        model_data, failed_trims = self.scraper.extract_model_data(model_name, model_url)
        
        if failed_trims:
            json_manager = JsonManager()
            json_manager.save_failed_trims(failed_trims)
        
        if model_data:
            self.excel_manager.save_engine_data_batch(model_data)
            self._log("info", f"完成: {model_name} ({len(model_data)} 条数据)")
        else:
            self._log("warning", f"无数据: {model_name}")
        
        return model_data or []
    
    # 处理二级页面
    def _handle_secondary_page(self, model_name, model_url, page_type, depth):
        if page_type in self.processed_secondary_types:
            self._log("info", f"二级页面类型 {page_type} 已处理过，跳过: {model_name}")
            return []
        
        self.processed_secondary_types.add(page_type)
        self._log("info", f"首次处理二级页面类型: {page_type}")
        
        secondary_links = self.scraper.get_secondary_model_links(model_name)
        self._log("info", f"二级页面包含 {len(secondary_links)} 个子车型")
        
        # 保存二级车型到JSON（使用去重模式）
        if secondary_links:
            json_manager = JsonManager()
            if page_type == "secondary_type1":
                # 使用去重模式保存，避免重复URL
                json_manager.save_secondary_type1_dedup(secondary_links)
            elif page_type == "secondary_type2":
                # 使用去重模式保存，避免重复URL
                json_manager.save_secondary_type2_dedup(secondary_links)
        
        all_data = []
        for sub_model in secondary_links:
            sub_data = self.process_model_page(
                sub_model['name'], 
                sub_model['url'], 
                depth + 1
            )
            all_data.extend(sub_data)
        
        return all_data
    
    # 处理确认页面
    def _handle_confirm_page(self, model_name, model_url):
        self._log("info", f"检测到二次确认页面，点击确认按钮...")
        
        if self.scraper.handle_secondary_confirmation():
            time.sleep(2)
            page_type = self.scraper.detect_page_type()
            self._log("info", f"确认后页面类型: {page_type}")
            
            if page_type == "detail":
                return self._handle_detail_page(model_name, model_url)
            else:
                self._log("warning", f"确认后页面类型异常: {page_type}")
        else:
            self._log("warning", f"无法处理二次确认页面: {model_name}")
        
        return []


# 处理单个车型（用于并行模式的工作函数）
def process_single_model(browser, model, config, shared_secondary_types, shared_lock, worker_id):
    """
    处理单个车型数据（用于并行模式）
    
    Args:
        browser: WorkerBrowser 实例
        model: 车型信息字典 {"name": ..., "url": ...}
        config: 配置字典
        shared_secondary_types: 进程间共享的二级页面类型集合
        shared_lock: 进程间共享的锁
        worker_id: Worker ID
        
    Returns:
        list: 采集的数据列表
    """
    from modules.scraper import PeugeotScraper
    from modules.excel_utils import ExcelManager
    
    page = browser.page
    scraper = PeugeotScraper(page, timeout=config["timeout"])
    excel_manager = ExcelManager()
    
    processed_types = set()
    
    processor = PageProcessor(
        scraper=scraper,
        excel_manager=excel_manager,
        config=config,
        processed_types=processed_types,
        worker_id=worker_id
    )
    
    try:
        for nav_attempt in range(RETRY["navigate"]):
            try:
                page.goto(model['url'], wait_until="load", timeout=config["timeout"])
                
                try:
                    page.wait_for_selector(
                        SELECTORS["page_load_indicators"],
                        timeout=TIMEOUTS["page_load"]
                    )
                except:
                    pass
                
                time.sleep(1)
                break
            except Exception as nav_e:
                if nav_attempt < RETRY["navigate"] - 1:
                    logger.warning(f"[W{worker_id}] 导航失败 (尝试 {nav_attempt+1}/{RETRY['navigate']}): {str(nav_e)[:50]}")
                    time.sleep(TIMEOUTS["nav_retry_interval"])
                else:
                    raise nav_e
        
        scraper.handle_popup()
        
        # 检测页面类型（提取模式）
        page_type = scraper.detect_page_type(mode="extract")
        logger.info(f"[W{worker_id}] 页面类型: {page_type} | {model['name']}")
        
        if page_type == "unavailable":
            logger.warning(f"[W{worker_id}] 车型已下架（配置不可用）: {model['name']}")
            return []
        
        if page_type == "list":
            logger.warning(f"[W{worker_id}] 页面跳转回车型列表，跳过: {model['name']}")
            return []
        
        elif page_type in ("secondary_type1", "secondary_type2"):
            with shared_lock:
                if page_type in shared_secondary_types:
                    logger.info(f"[W{worker_id}] 二级页面类型 {page_type} 已处理过，跳过: {model['name']}")
                    return []
                shared_secondary_types.append(page_type)
                logger.info(f"[W{worker_id}] 首次处理二级页面类型: {page_type}")
            
            secondary_links = scraper.get_secondary_model_links(model['name'])
            logger.info(f"[W{worker_id}] 二级页面包含 {len(secondary_links)} 个子车型")
            
            all_data = []
            for sub_idx, sub_model in enumerate(secondary_links):
                try:
                    logger.info(f"[W{worker_id}] [{sub_idx+1}] 子车型: {sub_model['name']}")
                    
                    sub_data = processor.process_model_page(
                        sub_model['name'], 
                        sub_model['url']
                    )
                    all_data.extend(sub_data)
                    
                except Exception as sub_e:
                    logger.error(f"[W{worker_id}] 子车型错误: {sub_model['name']} - {str(sub_e)[:50]}")
            
            return all_data
        
        elif page_type == "confirm":
            logger.info(f"[W{worker_id}] 检测到二次确认页面，点击确认...")
            if scraper.handle_secondary_confirmation():
                time.sleep(2)
                # 检测页面类型（提取模式）
                page_type = scraper.detect_page_type(mode="extract")
                logger.info(f"[W{worker_id}] 确认后页面类型: {page_type}")
                
                if page_type == "detail":
                    model_data, failed_trims = scraper.extract_model_data(model['name'], model['url'])
                    if failed_trims:
                        json_manager = JsonManager()
                        json_manager.save_failed_trims(failed_trims)
                    if model_data:
                        excel_manager.save_engine_data_batch(model_data)
                        logger.info(f"[W{worker_id}] 完成: {model['name']} ({len(model_data)} 条)")
                        return model_data
                    else:
                        logger.warning(f"[W{worker_id}] 无数据: {model['name']}")
            else:
                logger.warning(f"[W{worker_id}] 无法处理二次确认页面: {model['name']}")
            return []
        
        elif page_type == "detail":
            model_data, failed_trims = scraper.extract_model_data(model['name'], model['url'])
            
            if failed_trims:
                json_manager = JsonManager()
                json_manager.save_failed_trims(failed_trims)
            
            if model_data:
                excel_manager.save_engine_data_batch(model_data)
                logger.info(f"[W{worker_id}] 完成: {model['name']} ({len(model_data)} 条)")
            else:
                logger.warning(f"[W{worker_id}] 无数据: {model['name']}")
            
            return model_data or []
        
        else:
            logger.warning(f"[W{worker_id}] 未适配页面，跳过: {model['name']}")
            return []
            
    except Exception as e:
        error_msg = str(e)
        if "has been closed" in error_msg or "Target page" in error_msg:
            logger.error(f"[W{worker_id}] 浏览器意外关闭: {model['name']}")
        else:
            logger.error(f"[W{worker_id}] 错误: {model['name']} - {error_msg[:80]}")
        return []
