# File Role:        配置参数管理
# Dependencies:     无
# Related Modules:  main.py, browser.py, processor.py, scraper.py
# Public API:       CONFIG, SELECTORS, TIMEOUTS, get_config()

"""
配置模块
管理采集器的全局配置参数、选择器、超时时间
"""

# ============================================================
# 基础URL配置
# ============================================================
BASE_URL = "https://www.peugeot.be"
CONFIGURATOR_URL = "https://www.peugeot.be/fr/tools/configurer.html"

# ============================================================
# 全局配置参数
# ============================================================
CONFIG = {
    "headless": False,              # 是否无头模式
    "parallel_workers": 2 ,          # 并行工作进程数
    "use_cache": True,              # 是否使用缓存
    "block_resources": False,       # 是否阻塞资源加载
    "timeout": 60000,               # 请求超时时间（毫秒）
    "cache_base_dir": "browser_cache",  # 缓存基础目录
    "log_dir": "logs",              # 日志目录
}

# ============================================================
# 超时/等待配置（单位：毫秒，sleep为秒）
# ============================================================
TIMEOUTS = {
    "default": 30000,               # 默认超时
    "popup_click": 3000,            # 弹窗点击超时
    "sidebar_click": 5000,          # 侧边栏点击超时
    "sidebar_wait": 30000,          # 侧边栏等待超时
    "sidebar_close": 5000,          # 侧边栏关闭超时
    "engine_card": 30000,           # 发动机卡片等待
    "secondary_content": 5000,      # 二级页面内容等待
    "page_load": 30000,             # 页面加载检测超时
    "sleep_popup": 1,               # 弹窗处理后等待
    "sleep_click": 1,               # 点击后等待
    "sleep_sidebar": 1,             # 侧边栏点击后等待
    "sleep_close": 0.3,             # 关闭后等待
    "sleep_short": 0.3,             # 短暂等待
    "sleep_scroll": 0.5,            # 滚动后等待
    "sleep_retry": 1,               # 重试间隔
    "nav_retry_interval": 2,        # 导航重试间隔（秒）
}

# ============================================================
# 重试配置
# ============================================================
RETRY = {
    "navigate": 3,                  # 页面导航重试次数
    "popup": 5,                     # 弹窗处理重试次数
}

# ============================================================
# 页面元素选择器
# ============================================================
SELECTORS = {
    # 车型列表页
    "model_links": "a.q-button.button.primary[href*='configurator'], a.q-button.button.primary[href*='configurateur']",
    
    # 子车型卡片
    "trim_card": "[class*='TrimCardContainer']",          # 子车型卡片容器
    "trim_name": "p[type='bodyLBold']",                   # 子车型名称
    "trim_price": "[class*='PriceViewerWrapper']",        # 子车型价格
    "fuel_icon": "svg[aria-label]",                       # 燃料类型图标
    
    # 发动机卡片
    "engine_card": "[class*='EngineCardContainer']",      # 发动机卡片容器
    "engine_name": "p[type='bodyLBold']",                 # 发动机名称
    "engine_price": "[class*='PriceViewerWrapper'] span[type='heading7']",  # 发动机价格
    
    # 技术参数行（发动机卡片上的油耗、CO2等）
    "tech_line": "[class*='EngineCardTechnicalDataLine']",  # 技术参数行容器
    "tech_label": "span[type='bodyMRegular']:last-child",   # 技术参数标签
    "tech_value": "span[type='bodyMRegular']:first-of-type", # 技术参数值
    
    # 侧边栏详情
    "details_btn": "button[data-adobe='content:car-selector:technical-details']",  # Details按钮
    "sidebar_content": "[class*='AccordionContent']",     # 侧边栏内容容器
    "sidebar_data_row": "[class*='DataRow']",             # 侧边栏数据行
    "sidebar_label": "p[type='bodyRegular']:first-child", # 侧边栏标签
    "sidebar_value": "p[type='bodyRegular']:last-child",  # 侧边栏值
    "sidebar_close_btn": "button[data-testid='cy-engine-detail-modal-close']",  # 关闭按钮
    
    # Cookie弹窗
    "popup": "#_psaihm_main_div",                         # 弹窗容器
    "accept_btn": "#_psaihm_id_accept_all_btn",           # 接受按钮
    "close_btn": "#_psaihm_close_button",                 # 关闭按钮
    
    # 页面类型检测
    "detail_page_indicator": "[class*='BottomElemGroup'], [data-adobe*='car-selector'], svg[aria-label*='Dimensions'], svg[aria-label*='configuration']",
    
    # 页面加载检测（用于wait_for_selector）
    "page_load_indicators": "[class*='TrimCardContainer'], [class*='EngineCardContainer'], a.q-bodystyle-link, button:has-text('Afficher'), [class*='BottomElemGroup']",
}

# ============================================================
# 侧边栏Accordion ID配置
# ============================================================
ACCORDION_IDS = {
    "motorisations": "accordion-id-Motorisations",        # 发动机信息
    "capacite": "accordion-id-Capacité",                  # 容量信息（座位数等）
}

# ============================================================
# 侧边栏字段映射（法语 → 中文）
# ============================================================
SIDEBAR_FIELD_MAPPING = {
    "Rapports": "变速箱",
    "Carburant": "燃料类型",
    "Cylindrée (cm3)": "发动机",
    "Nombre de places": "座位数",
}

# ============================================================
# 配置访问函数
# ============================================================

# 获取配置值，支持单个键或全部配置
def get_config(key=None):
    if key is None:
        return CONFIG.copy()
    return CONFIG.get(key)

# 更新配置值
def update_config(**kwargs):
    CONFIG.update(kwargs)

# 获取选择器
def get_selector(key):
    return SELECTORS.get(key)

# 获取超时配置
def get_timeout(key):
    return TIMEOUTS.get(key)

# 获取重试配置
def get_retry(key):
    return RETRY.get(key)

# 获取浏览器启动参数
def get_browser_args():
    return [
        "--disable-blink-features=AutomationControlled",
        "--disable-dev-shm-usage",
        "--no-sandbox",
    ]
