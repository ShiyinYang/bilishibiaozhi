# Peugeot车型配置数据采集项目

当前还有部分问题：

识别太慢了，一个规则识别超时，好几个规则 

二级车型有部分车型进入详情页是过时车型，没有做适配检测，会显示未找到子车型

采集时还有一部分弹窗未解决

## 项目结构

```
biaozhi-crawler/
├── main.py                          # 主程序入口（234行）
│   ├── run_sequential()             # 顺序采集模式
│   ├── run_parallel()               # 并行采集模式
│   └── main()                       # 主函数
├── modules/                         # 功能模块目录
│   ├── __init__.py                  # 模块包初始化
│   ├── config.py                    # 配置管理模块（新增）
│   │   ├── CONFIG                   # 全局配置字典
│   │   ├── get_config()             # 获取配置值
│   │   └── update_config()          # 更新配置值
│   ├── browser.py                   # 浏览器管理模块（增强）
│   │   ├── BrowserManager           # 浏览器管理类
│   │   ├── WorkerBrowser            # Worker浏览器类（从main.py迁移）
│   │   └── BrowserPool              # 浏览器实例池管理器（新增）
│   ├── processor.py                 # 页面处理器模块（新增）
│   │   ├── PageProcessor            # 页面处理器类
│   │   └── process_single_model()   # 单车型处理函数
│   ├── scraper.py                   # 数据采集模块
│   │   └── PeugeotScraper           # 数据采集类
│   ├── excel_utils.py               # Excel工具模块
│   │   └── ExcelManager             # Excel管理类
│   └── logger.py                    # 日志模块
│       └── setup_logger()           # 日志配置函数
├── output/                          # 输出目录
│   └── peugeot_data.xlsx            # 采集数据Excel文件
├── logs/                            # 日志目录
│   └── scraper_YYYYMMDD_HHMMSS.log  # 日志文件
├── browser_cache/                   # 浏览器缓存目录
│   └── worker_N/                    # Worker缓存目录
└── docs/                            # 参考文档目录
```

## 模块说明

### 1. main.py - 主程序

# File Role:        主程序入口，协调各模块完成数据采集

# Dependencies:     modules.browser, modules.processor, modules.config

# Related Modules:  browser.py, processor.py, config.py

# Public API:       main(), run_sequential(), run_parallel()

| 类/函数               | 功能             |
| -------------------- | -------------- |
| `run_sequential()`   | 顺序采集模式（单浏览器） |
| `run_parallel()`     | 并行采集模式（多浏览器） |
| `_split_models()`    | 将车型列表分成n份     |
| `_process_model_worker()` | 进程工作函数      |
| `main()`             | 主函数入口         |

### 2. modules/config.py - 配置管理（新增）

# File Role:        配置参数管理

# Dependencies:     无

# Related Modules:  main.py, browser.py, processor.py

# Public API:       CONFIG, get_config(), update_config()

| 函数/变量            | 功能        |
| ---------------- | --------- |
| `CONFIG`         | 全局配置字典    |
| `get_config()`   | 获取配置值     |
| `update_config()` | 更新配置值    |
| `get_browser_args()` | 获取浏览器启动参数 |

### 3. modules/browser.py - 浏览器管理（增强）

# File Role:        浏览器启动、弹窗处理、资源优化

# Dependencies:     playwright, modules.config, modules.logger

# Related Modules:  scraper.py, main.py

# Public API:       BrowserManager, WorkerBrowser, BrowserPool

| 类/方法                      | 功能                      |
| ------------------------- | ----------------------- |
| `BrowserManager`          | 浏览器管理类                  |
| `BrowserManager.start()`  | 启动Playwright浏览器（带缓存持久化） |
| `BrowserManager.close()`  | 关闭浏览器和Playwright        |
| `BrowserManager.is_alive()` | 检查浏览器是否有效（新增）        |
| `WorkerBrowser`           | Worker浏览器类（从main.py迁移）  |
| `WorkerBrowser.start()`   | 启动浏览器                   |
| `WorkerBrowser.close()`   | 关闭浏览器                   |
| `WorkerBrowser.is_alive()` | 检查浏览器是否有效             |
| `BrowserPool`             | 浏览器实例池管理器（新增）          |
| `BrowserPool.get_browser()` | 获取指定worker的浏览器实例      |
| `BrowserPool.close_all()` | 关闭所有浏览器实例               |

### 4. modules/processor.py - 页面处理器（新增）

# File Role:        页面类型检测与处理

# Dependencies:     modules.scraper, modules.excel_utils, modules.logger

# Related Modules:  main.py, scraper.py

# Public API:       PageProcessor, process_single_model()

| 类/方法                          | 功能              |
| ----------------------------- | --------------- |
| `PageProcessor`               | 页面处理器类          |
| `PageProcessor.process_model_page()` | 处理单个车型页面 |
| `PageProcessor._handle_detail_page()` | 处理详情页    |
| `PageProcessor._handle_secondary_page()` | 处理二级页面 |
| `PageProcessor._handle_confirm_page()` | 处理确认页面  |
| `process_single_model()`      | 单车型处理函数（并行模式使用） |

### 5. modules/scraper.py - 数据采集

# File Role:        从Peugeot网站采集车型数据

# Dependencies:     playwright, modules.logger

# Related Modules:  main.py, processor.py

# Public API:       PeugeotScraper

| 方法                      | 功能            |
| ----------------------- | ------------- |
| `get_car_models()`      | 从配置页面获取所有车型列表 |
| `get_trim_cards()`      | 获取页面上的子车型卡片   |
| `extract_trim_info()`   | 从子车型卡片提取信息    |
| `get_engine_cards()`    | 获取页面上的发动机卡片   |
| `extract_engine_info()` | 从发动机卡片提取详细数据  |
| `extract_model_data()`  | 提取车型的所有发动机数据  |
| `handle_popup()`        | 处理Cookie弹窗    |
| `detect_page_type()`    | 检测页面类型（detail/secondary/confirm/list/unavailable/unknown） |

### 6. modules/excel_utils.py - Excel工具

# File Role:        Excel文件创建和数据保存

# Dependencies:     openpyxl, modules.logger

# Related Modules:  main.py, processor.py

# Public API:       ExcelManager

| 方法                         | 功能              |
| -------------------------- | --------------- |
| `_init_workbook()`         | 初始化或加载Excel工作簿  |
| `_setup_headers()`         | 设置表头样式和列宽       |
| `save_engine_data()`       | 保存单条发动机数据       |
| `save_engine_data_batch()` | 批量保存发动机数据（线程安全） |
| `get_stats()`              | 获取采集统计信息        |

### 7. modules/logger.py - 日志模块

# File Role:        彩色日志输出

# Dependencies:     colorlog

# Related Modules:  main.py, scraper.py, excel_utils.py, browser.py, processor.py

# Public API:       setup_logger(), logger

| 函数/变量            | 功能        |
| ---------------- | --------- |
| `setup_logger()` | 配置彩色日志记录器 |
| `logger`         | 全局日志记录器实例 |

**日志格式：**

- 控制台：`[HH:MM:SS][LEVEL][Module:Line] Message`（彩色）
- 文件：`[YYYY-MM-DD HH:MM:SS][LEVEL][Module:Line] Message`

## 采集字段

| 字段     | 说明          | 数据来源          |
| ------ | ----------- | ------------- |
| 品牌     | 汽车品牌        | 固定值 "PEUGEOT" |
| 车型     | 车型名称        | 车型列表页面        |
| 子车型    | 配置版本        | Finition卡片    |
| 型号     | 车型+子车型+发动机配置名 | 组合生成       |
| 年款     | 年份          | 未采集           |
| 发动机    | 发动机排量        | 侧边栏详情页       |
| 燃料类型   | 燃料类型        | 侧边栏详情页       |
| 变速箱    | 变速箱类型       | 侧边栏详情页       |
| 座位数    | 座位数量        | 侧边栏详情页       |
| 驱动形式   | 驱动方式        | 未采集           |
| 价格     | 欧元价格        | 发动机卡片/子车型卡片  |
| 车型配置网址 | 配置页面URL     | 当前页面          |
| 网站来源   | 数据来源网站      | 固定值           |
| 数据来源   | 采集方式        | 固定值 "比利时_标志" |

## 配置参数

```python
CONFIG = {
    "headless": False,          # 有头模式（显示浏览器）
    "parallel_workers": 5,      # 并行浏览器数量
    "use_cache": True,          # 使用浏览器缓存
    "block_resources": False,   # 禁用资源加载
    "timeout": 30000,           # 超时时间（毫秒）
    "cache_base_dir": "browser_cache",  # 缓存基础目录
    "log_dir": "logs",          # 日志目录
}
```

## 运行方式

```bash
# 安装依赖
pip install playwright openpyxl colorlog

# 安装Playwright浏览器
playwright install chromium

# 运行采集程序
python main.py
```

## 重构说明

### 重构前后对比

| 文件                   | 重构前  | 重构后  | 变化    |
| -------------------- | ---- | ---- | ----- |
| main.py              | 565  | 234  | -331  |
| modules/browser.py   | 198  | 326  | +128  |
| modules/config.py    | 0    | 39   | +39   |
| modules/processor.py | 0    | 220  | +220  |
| modules/scraper.py   | 487  | 487  | 0     |
| **总计**               | 1250 | 1306 | +56   |

### 重构收益

1. **职责分离**：main.py 从 565 行精简到 234 行，只保留协调逻辑
2. **消除重复**：WorkerBrowser 类统一迁移到 browser.py
3. **提高复用**：页面处理逻辑封装到 processor.py，消除重复代码
4. **便于测试**：每个模块职责单一，便于单元测试
5. **符合分形文档结构**：所有模块都有清晰的文件头声明

## 优化说明

### 优化前后对比

| 项目 | 优化前 | 优化后 | 提升 |
|------|--------|--------|------|
| 页面类型检测速度 | 15-20秒 | 2-3秒 | **85%** |
| 过时车型识别 | 未识别，导致"未找到子车型" | 正确识别为 unavailable | **新增功能** |

### 优化内容

1. **移除不必要的等待** - 删除 `detect_page_type()` 中的 `wait_for_load_state("networkidle")`，节省最多15秒
2. **使用快速查询** - 用 `query_selector` 代替 `query_selector_all`，找到第一个即返回
3. **添加过时车型检测** - 检测"CONFIGURATION NON DISPONIBLE"页面，返回 `unavailable` 类型
4. **提前返回** - 对 `unavailable` 类型提前返回，避免无效的数据提取

### 功能完善

- ✅ 正确识别"配置不可用"页面
- ✅ 避免对过时车型进行无效的数据提取
- ✅ 减少超时错误日志
