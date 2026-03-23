# File Role:        浏览器启动、弹窗处理、资源优化
# Dependencies:     playwright, modules.config, modules.logger
# Related Modules:  scraper.py, main.py
# Public API:       BrowserManager, WorkerBrowser, BrowserPool

"""
浏览器管理模块
处理浏览器启动、弹窗关闭、资源优化等
"""

import os
import threading
from playwright.sync_api import sync_playwright
from modules.config import get_config, get_browser_args
from modules.logger import logger


# 浏览器管理类，负责浏览器启动、页面管理、弹窗处理和性能优化
class BrowserManager:
    
    # 弹窗选择器
    POPUP_SELECTOR = "#_psaihm_main_div"
    ACCEPT_BUTTON_SELECTOR = "#_psaihm_id_accept_all_btn"
    CLOSE_BUTTON_SELECTOR = "#_psaihm_close_button"
    
    # 禁用的资源类型
    BLOCKED_RESOURCE_TYPES = ["image", "font", "stylesheet", "media"]
    
    # 初始化浏览器管理器，设置运行模式和缓存选项
    def __init__(self, headless=True, timeout=30000, block_resources=True, use_cache=True, cache_dir=None):
        self.headless = headless
        self.timeout = timeout
        self.block_resources = block_resources
        self.use_cache = use_cache
        self.cache_dir = cache_dir
        self.playwright = None
        self.browser = None
        self.context = None
        self.page = None
    
    # 拦截并阻止不必要的资源加载
    def _block_resources_route(self, route):
        if route.request.resource_type in self.BLOCKED_RESOURCE_TYPES:
            route.abort()
        else:
            route.continue_()
    
    # 启动浏览器，支持缓存持久化
    def start(self):
        self.playwright = sync_playwright().start()
        
        if self.use_cache:
            if self.cache_dir:
                actual_cache_dir = self.cache_dir
            else:
                actual_cache_dir = "browser_cache"
            
            os.makedirs(actual_cache_dir, exist_ok=True)
            
            self.context = self.playwright.chromium.launch_persistent_context(
                user_data_dir=actual_cache_dir,
                headless=self.headless,
                args=get_browser_args(),
                ignore_default_args=["--enable-automation"],
                ignore_https_errors=True,
            )
        else:
            self.browser = self.playwright.chromium.launch(
                headless=self.headless,
                args=get_browser_args(),
                ignore_default_args=["--enable-automation"],
            )
            self.context = self.browser.new_context(ignore_https_errors=True)
        
        if self.block_resources:
            self.context.route("**/*", self._block_resources_route)
        
        self.page = self.context.new_page()
        self.page.set_default_timeout(self.timeout)
        
        return self.page
    
    # 关闭浏览器，缓存会自动保存
    def close(self):
        try:
            if self.page:
                self.page.close()
            if self.context:
                self.context.close()
            if self.browser:
                self.browser.close()
            if self.playwright:
                self.playwright.stop()
        except Exception as e:
            pass
    
    # 检查浏览器是否仍然有效
    def is_alive(self):
        try:
            if self.page is None or self.context is None:
                return False
            self.page.evaluate("1")
            return True
        except Exception as e:
            logger.debug(f"浏览器检查失败: {e}")
            return False
    
    # 检查弹窗是否可见
    def _is_popup_visible(self):
        try:
            popup = self.page.query_selector(self.POPUP_SELECTOR)
            if popup:
                return popup.is_visible()
        except:
            pass
        return False
    
    # 处理Cookie弹窗，多次重试确保关闭
    def handle_cookie_popup(self, timeout=15000, retries=5):
        import time
        for attempt in range(retries):
            if not self._is_popup_visible():
                return True
            
            try:
                accept_btn = self.page.query_selector(self.ACCEPT_BUTTON_SELECTOR)
                
                if accept_btn:
                    try:
                        accept_btn.scroll_into_view_if_needed()
                        time.sleep(0.3)
                        
                        self.page.evaluate("""
                            const btn = document.querySelector('#_psaihm_id_accept_all_btn');
                            if (btn) { btn.click(); }
                        """)
                        time.sleep(2)
                        
                        if not self._is_popup_visible():
                            return True
                    except Exception as e:
                        pass
                
                close_btn = self.page.query_selector(self.CLOSE_BUTTON_SELECTOR)
                if close_btn and self._is_popup_visible():
                    try:
                        self.page.evaluate("""
                            const btn = document.querySelector('#_psaihm_close_button');
                            if (btn) { btn.click(); }
                        """)
                        time.sleep(1)
                        
                        if not self._is_popup_visible():
                            return True
                    except Exception as e:
                        pass
                
                if self._is_popup_visible():
                    try:
                        accept_btn = self.page.query_selector(self.ACCEPT_BUTTON_SELECTOR)
                        if accept_btn:
                            accept_btn.click(force=True, timeout=3000)
                            time.sleep(2)
                            
                            if not self._is_popup_visible():
                                return True
                    except:
                        pass
                
                if self._is_popup_visible():
                    try:
                        self.page.evaluate("""
                            const popup = document.querySelector('#_psaihm_main_div');
                            if (popup) { popup.style.display = 'none'; }
                        """)
                        time.sleep(0.5)
                        return True
                    except:
                        pass
                        
            except Exception as e:
                pass
            
            time.sleep(1)
        
        return not self._is_popup_visible()
    
    # 访问URL并处理可能的弹窗
    def goto_url(self, url, wait_until="domcontentloaded"):
        try:
            self.page.goto(url, wait_until=wait_until, timeout=self.timeout)
        except Exception as e:
            logger.warning(f"页面加载警告: {e}")
        
        self.handle_cookie_popup()
    
    # 创建新的标签页，用于并行采集
    def create_new_page(self):
        new_page = self.context.new_page()
        new_page.set_default_timeout(self.timeout)
        return new_page


# Worker浏览器类，每个线程独立的浏览器实例
class WorkerBrowser:
    
    # 初始化Worker浏览器
    def __init__(self, worker_id, headless=True, use_cache=True, cache_dir=None, timeout=30000):
        self.worker_id = worker_id
        self.headless = headless
        self.use_cache = use_cache
        self.cache_dir = cache_dir
        self.timeout = timeout
        
        self.playwright = None
        self.browser = None
        self.context = None
        self.page = None
    
    # 启动浏览器
    def start(self):
        self.playwright = sync_playwright().start()
        
        if self.use_cache and self.cache_dir:
            os.makedirs(self.cache_dir, exist_ok=True)
            self.context = self.playwright.chromium.launch_persistent_context(
                user_data_dir=self.cache_dir,
                headless=self.headless,
                args=get_browser_args(),
                ignore_default_args=["--enable-automation"],
                ignore_https_errors=True,
            )
        else:
            self.browser = self.playwright.chromium.launch(
                headless=self.headless,
                args=get_browser_args(),
                ignore_default_args=["--enable-automation"],
            )
            self.context = self.browser.new_context(ignore_https_errors=True)
        
        self.page = self.context.new_page()
        self.page.set_default_timeout(self.timeout)
        return self.page
    
    # 关闭浏览器（确保数据保存）
    def close(self):
        try:
            if self.page:
                self.page.close()
            if self.context:
                self.context.close()
            if self.browser:
                self.browser.close()
            if self.playwright:
                self.playwright.stop()
        except Exception as e:
            pass
    
    # 检查浏览器是否仍然有效
    def is_alive(self):
        try:
            if self.page is None or self.context is None:
                return False
            self.page.evaluate("1")
            return True
        except Exception as e:
            logger.debug(f"[W{self.worker_id}] 浏览器检查失败: {e}")
            return False


# 浏览器实例池管理器，管理多个Worker浏览器实例
class BrowserPool:
    
    # 初始化浏览器池
    def __init__(self, max_workers=5, headless=True, use_cache=True, cache_base_dir="browser_cache", timeout=30000):
        self.max_workers = max_workers
        self.headless = headless
        self.use_cache = use_cache
        self.cache_base_dir = cache_base_dir
        self.timeout = timeout
        
        self._browsers = {}
        self._lock = threading.Lock()
    
    # 获取指定 worker_id 的浏览器实例
    def get_browser(self, worker_id):
        with self._lock:
            if worker_id not in self._browsers:
                cache_dir = None
                if self.use_cache:
                    cache_dir = os.path.join(self.cache_base_dir, f"worker_{worker_id}")
                
                browser = WorkerBrowser(
                    worker_id=worker_id,
                    headless=self.headless,
                    use_cache=self.use_cache,
                    cache_dir=cache_dir,
                    timeout=self.timeout
                )
                browser.start()
                self._browsers[worker_id] = browser
                logger.info(f"[W{worker_id}] 浏览器已启动")
            
            return self._browsers[worker_id]
    
    # 关闭所有浏览器实例
    def close_all(self):
        with self._lock:
            for worker_id, browser in self._browsers.items():
                try:
                    browser.close()
                    logger.info(f"[W{worker_id}] 浏览器已关闭")
                except Exception as e:
                    logger.error(f"[W{worker_id}] 关闭浏览器失败: {e}")
            self._browsers.clear()
    
    # 获取所有活跃的浏览器实例
    def get_all_browsers(self):
        with self._lock:
            return list(self._browsers.items())
    
    # 获取浏览器数量
    def count(self):
        with self._lock:
            return len(self._browsers)
