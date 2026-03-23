# File Role:        从Peugeot网站采集车型数据
# Dependencies:     playwright, modules.logger, modules.config
# Related Modules:  main.py
# Public API:       PeugeotScraper

"""
数据采集模块
负责从Peugeot网站采集车型数据
"""

import re
import time
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
from modules.logger import logger
from modules.config import SELECTORS, TIMEOUTS, BASE_URL, CONFIGURATOR_URL, ACCORDION_IDS, SIDEBAR_FIELD_MAPPING, RETRY


# Peugeot数据采集类，负责采集车型、子车型和发动机数据
class PeugeotScraper:
    
    BASE_URL = BASE_URL
    CONFIGURATOR_URL = CONFIGURATOR_URL
    SELECTORS = SELECTORS
    TIMEOUTS = TIMEOUTS
    ACCORDION_IDS = ACCORDION_IDS
    SIDEBAR_FIELD_MAPPING = SIDEBAR_FIELD_MAPPING
    
    # 初始化采集器，接收页面对象和超时时间
    def __init__(self, page, timeout=None):
        self.page = page
        self.timeout = timeout or TIMEOUTS["default"]
    
    # 检查弹窗是否可见
    def _is_popup_visible(self):
        try:
            popup = self.page.query_selector(self.SELECTORS["popup"])
            if popup:
                return popup.is_visible()
        except:
            pass
        return False
    
    # 处理Cookie弹窗，多次重试确保关闭
    def handle_popup(self, retries=None):
        retries = retries or RETRY["popup"]
        for attempt in range(retries):
            if not self._is_popup_visible():
                return True
            
            try:
                accept_btn = self.page.query_selector(self.SELECTORS["accept_btn"])
                
                if accept_btn:
                    try:
                        accept_btn.scroll_into_view_if_needed()
                        time.sleep(self.TIMEOUTS["sleep_short"])
                        
                        self.page.evaluate("""
                            const btn = document.querySelector('#_psaihm_id_accept_all_btn');
                            if (btn) { btn.click(); }
                        """)
                        time.sleep(self.TIMEOUTS["sleep_popup"])
                        
                        if not self._is_popup_visible():
                            return True
                    except Exception as e:
                        pass
                
                close_btn = self.page.query_selector(self.SELECTORS["close_btn"])
                if close_btn and self._is_popup_visible():
                    try:
                        self.page.evaluate("""
                            const btn = document.querySelector('#_psaihm_close_button');
                            if (btn) { btn.click(); }
                        """)
                        time.sleep(self.TIMEOUTS["sleep_retry"])
                        
                        if not self._is_popup_visible():
                            return True
                    except Exception as e:
                        pass
                
                if self._is_popup_visible():
                    try:
                        accept_btn = self.page.query_selector(self.SELECTORS["accept_btn"])
                        if accept_btn:
                            accept_btn.click(force=True, timeout=self.TIMEOUTS["popup_click"])
                            time.sleep(self.TIMEOUTS["sleep_popup"])
                            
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
                        time.sleep(self.TIMEOUTS["sleep_scroll"])
                        return True
                    except:
                        pass
                        
            except Exception as e:
                pass
            
            time.sleep(self.TIMEOUTS["sleep_retry"])
        
        return not self._is_popup_visible()
    
    # 从配置页面获取所有车型列表
    def get_car_models(self):
        models = []
        
        self.page.goto(self.CONFIGURATOR_URL, wait_until="domcontentloaded", timeout=self.timeout)
        
        self.handle_popup()
        
        try:
            self.page.wait_for_selector(self.SELECTORS["model_links"], timeout=self.timeout)
        except PlaywrightTimeoutError:
            return models
        
        model_links = self.page.query_selector_all(self.SELECTORS["model_links"])
        seen_urls = set()
        
        for link in model_links:
            try:
                href = link.get_attribute("href")
                
                if href and href not in seen_urls:
                    seen_urls.add(href)
                    
                    parent = link.query_selector("xpath=ancestor::div[contains(@class, 'small-12')]")
                    name = "未知车型"
                    
                    if parent:
                        title_elem = parent.query_selector(".q-title .q-label, .q-title")
                        if title_elem:
                            name = title_elem.inner_text().strip()
                    
                    if not href.startswith("http"):
                        href = self.BASE_URL + href
                    
                    models.append({"name": name, "url": href})
                    
            except Exception as e:
                pass
        
        logger.info(f"找到 {len(models)} 个车型")
        return models
    
    # 获取页面上的所有子车型卡片，显式等待加载
    def get_trim_cards(self):
        try:
            self.page.wait_for_selector(self.SELECTORS["trim_card"], timeout=self.TIMEOUTS["default"])
            return self.page.query_selector_all(self.SELECTORS["trim_card"])
        except PlaywrightTimeoutError:
            return []
    
    # 从子车型卡片中提取名称、价格、燃料类型信息
    def extract_trim_info(self, trim_card):
        info = {"name": None, "price": None, "fuel_types": []}
        
        try:
            name_elem = trim_card.query_selector(self.SELECTORS["trim_name"])
            if name_elem:
                info["name"] = name_elem.inner_text().strip()
            
            price_wrapper = trim_card.query_selector(self.SELECTORS["trim_price"])
            if price_wrapper:
                price_text = price_wrapper.inner_text()
                price_match = re.search(r'[\d.,]+', price_text.replace('\xa0', ' '))
                if price_match:
                    info["price"] = price_match.group()
            
            fuel_icons = trim_card.query_selector_all(self.SELECTORS["fuel_icon"])
            for icon in fuel_icons:
                aria_label = icon.get_attribute("aria-label")
                if aria_label:
                    info["fuel_types"].append(aria_label)
                    
        except Exception as e:
            pass
        
        return info
    
    # 获取页面上的所有发动机卡片，显式等待加载
    def get_engine_cards(self):
        try:
            self.page.wait_for_selector(self.SELECTORS["engine_card"], timeout=self.TIMEOUTS["engine_card"])
            return self.page.query_selector_all(self.SELECTORS["engine_card"])
        except PlaywrightTimeoutError:
            return []
    
    # 检测页面类型：详情页/二级页面/二次确认/车型列表/配置不可用/未适配页面
    def detect_page_type(self, mode="collect"):
        """
        检测页面类型
        
        Args:
            mode: 检测模式
                'collect' - 采集主车型模式：检测列表页、二级页面1/2
                'extract' - 提取子车型模式：检测配置详情页、二次确认页、配置不可用
        
        Returns:
            str: 'detail' - 车型详情页（配置页面）
                 'secondary_type1' - 二级车型页面类型1 (q-bodystyle-link)
                 'secondary_type2' - 二级车型页面类型2 (wlb-button)
                 'confirm' - 进入详情页的二次确认页面
                 'list' - 车型列表页面（16个车型，表示该车型无独立页面）
                 'unavailable' - 配置不可用页面（过时车型）
                 'unknown' - 未适配页面
        """
        current_url = self.page.url
        page_content = self.page.content()
        page_text = self.page.inner_text("body") if self.page.query_selector("body") else ""
        
        if mode == "collect":
            # 采集主车型模式：同时检测列表页、二级页面1/2
            
            # 1. 检测是否为车型列表页面
            if "CONFIGUREZ VOTRE PEUGEOT" in page_text or "CONFIGUREZ VOTRE" in page_text:
                logger.debug("检测到车型列表页面")
                return "list"
            
            # 2. 检测二级页面
            has_selection_hint = "选择" in page_content or "choisir" in page_content.lower() or "sélectionner" in page_content.lower()
            
            if self.page.query_selector("a.q-bodystyle-link") and has_selection_hint:
                logger.debug("检测到二级页面(类型1)")
                return "secondary_type1"
            
            if self.page.query_selector("a.wlb-button-wrapper--element[href*='configurateur']") and has_selection_hint:
                logger.debug("检测到二级页面(类型2)")
                return "secondary_type2"
            
            logger.debug("未检测到已知页面类型")
            return "unknown"
        
        elif mode == "extract":
            # 提取子车型模式：快速检测配置详情页
            # 使用非阻塞查询，避免长时间等待

            # 1. 检测配置详情页（通过页面元素）- 最常见的情况
            if self.page.query_selector(self.SELECTORS["detail_page_indicator"]):
                logger.debug("检测到详情页特征元素")
                return "detail"

            # 2. 检测二次确认页
            if self.page.query_selector("button:has-text('Afficher les résultats')"):
                logger.debug("检测到二次确认页面")
                return "confirm"

            logger.debug("未检测到已知页面类型")
            return "unknown"
        
        else:
            logger.warning(f"未知的检测模式: {mode}")
            return "unknown"
    


    # 获取页面内容的唯一标识（用于去重）
    def get_page_content_key(self):
        variant_names = []
        
        body_links = self.page.query_selector_all("a.q-bodystyle-link .q-label b, a.q-bodystyle-link .q-label")
        for elem in body_links:
            try:
                name = elem.inner_text().strip()
                if name:
                    variant_names.append(name)
            except:
                pass
        
        wl_buttons = self.page.query_selector_all("a.wlb-button-wrapper--element[href*='configurateur'] span")
        for span in wl_buttons:
            try:
                name = span.inner_text().strip()
                if name:
                    variant_names.append(name)
            except:
                pass
        
        variant_names.sort()
        return "|".join(variant_names)
    
    # 从二级车型页面提取所有子车型链接
    def get_secondary_model_links(self, model_name):
        links = []
        seen_hrefs = set()

        # 使用非阻塞查询快速检测页面加载状态
        try:
            # 快速检查内容区域是否存在（不等待）
            if not self.page.query_selector(".ht-content"):
                # 如果内容区域不存在，等待最多5秒
                try:
                    self.page.wait_for_selector(".ht-content", timeout=self.TIMEOUTS["secondary_content"])
                except:
                    pass
        except:
            pass

        body_links = self.page.query_selector_all("a.q-bodystyle-link")
        for link in body_links:
            try:
                href = link.get_attribute("href")
                if href and href not in seen_hrefs:
                    # 只保留包含 derivedModelCode 或 modelCode 的URL
                    if "derivedModelCode" in href or "modelCode" in href:
                        seen_hrefs.add(href)
                        label_elem = link.query_selector(".q-label b, .q-label")
                        variant_name = label_elem.inner_text().strip() if label_elem else "未知变体"
                        full_url = href if href.startswith("http") else self.BASE_URL + href
                        links.append({
                            "name": f"{model_name} - {variant_name}",
                            "url": full_url
                        })
            except:
                pass

        wl_buttons = self.page.query_selector_all("a.wlb-button-wrapper--element[href*='configurateur']")
        for btn in wl_buttons:
            try:
                href = btn.get_attribute("href")
                if href and href not in seen_hrefs:
                    # 只保留包含 derivedModelCode 或 modelCode 的URL
                    if "derivedModelCode" in href or "modelCode" in href:
                        seen_hrefs.add(href)
                        span = btn.query_selector("span")
                        variant_name = span.inner_text().strip() if span else "未知变体"
                        full_url = href if href.startswith("http") else self.BASE_URL + href
                        links.append({
                            "name": f"{model_name} - {variant_name}",
                            "url": full_url
                        })
            except:
                pass

        logger.info(f"二级页面找到 {len(links)} 个子车型链接")
        return links
    
    # 处理进入车型详情页的二次确认
    def handle_secondary_confirmation(self):
        try:
            confirm_btn = self.page.query_selector("button:has-text('Afficher les résultats')")
            if confirm_btn and confirm_btn.is_visible():
                logger.info("检测到二次确认弹窗，点击确认...")
                confirm_btn.click()
                time.sleep(self.TIMEOUTS["sleep_click"])
                return True
        except:
            pass
        return False
    
    # 从侧边栏提取详细参数
    def extract_sidebar_data(self, engine_card):
        sidebar_data = {}
        
        try:
            details_btn = engine_card.query_selector(self.SELECTORS["details_btn"])
            if not details_btn:
                return sidebar_data
            
            details_btn.click(timeout=self.TIMEOUTS["sidebar_click"])
            time.sleep(self.TIMEOUTS["sleep_sidebar"])
            
            try:
                self.page.wait_for_selector(
                    self.SELECTORS["sidebar_content"], 
                    timeout=self.TIMEOUTS["sidebar_wait"]
                )
            except PlaywrightTimeoutError:
                logger.warning("侧边栏加载超时，需要刷新页面")
                raise Exception("SIDEBAR_TIMEOUT")
            
            # 展开需要的accordion
            accordion_ids = [self.ACCORDION_IDS["motorisations"], self.ACCORDION_IDS["capacite"]]
            for accordion_id in accordion_ids:
                try:
                    accordion = self.page.query_selector(f"#{accordion_id}")
                    if accordion:
                        expanded = accordion.get_attribute("aria-expanded")
                        if expanded == "false":
                            # logger.debug(f"展开accordion: {accordion_id}")
                            accordion.click()
                            time.sleep(self.TIMEOUTS["sleep_short"])
                except Exception as e:
                    logger.debug(f"展开accordion失败 {accordion_id}: {str(e)[:50]}")
            
            data_rows = self.page.query_selector_all(self.SELECTORS["sidebar_data_row"])
            
            for row in data_rows:
                try:
                    label_elem = row.query_selector(self.SELECTORS["sidebar_label"])
                    value_elem = row.query_selector(self.SELECTORS["sidebar_value"])
                    
                    if label_elem and value_elem:
                        label = label_elem.inner_text().strip()
                        value = value_elem.inner_text().strip()
                        
                        if label in self.SIDEBAR_FIELD_MAPPING:
                            field_name = self.SIDEBAR_FIELD_MAPPING[label]
                            sidebar_data[field_name] = value
                except:
                    pass
            
            if sidebar_data:
                logger.info(f"侧边栏提取完成: {sidebar_data}")
            else:
                logger.debug("侧边栏未提取到有效数据")
            
            close_sidebar = self.page.query_selector(self.SELECTORS["sidebar_close_btn"])
            if close_sidebar:
                try:
                    close_sidebar.click(timeout=self.TIMEOUTS["sidebar_close"])
                    time.sleep(self.TIMEOUTS["sleep_close"])
                except:
                    pass
                
        except Exception as e:
            if "SIDEBAR_TIMEOUT" in str(e):
                raise
            logger.debug(f"侧边栏提取出错: {str(e)[:100]}")
        
        return sidebar_data
    
    # 从发动机卡片中提取详细数据，包括发动机名称、变速箱、燃料类型、价格等
    def extract_engine_info(self, engine_card, model_name, trim_name, model_url):
        data = {
            "品牌": "PEUGEOT",
            "车型": model_name,
            "子车型": trim_name,
            "型号": None,
            "年款": None,
            "发动机": None,
            "燃料类型": None,
            "变速箱": None,
            "座位数": None,
            "驱动形式": None,
            "价格": None,
            "车型配置网址": model_url,
            "网站来源": self.BASE_URL,
            "数据来源": "比利时_标志"
        }
        
        try:
            name_elem = engine_card.query_selector(self.SELECTORS["engine_name"])
            if name_elem:
                engine_name = name_elem.inner_text().strip()
                data["型号"] = f"{model_name} {trim_name} {engine_name}"
            
            sidebar_data = self.extract_sidebar_data(engine_card)
            data.update(sidebar_data)
            
            price_spans = engine_card.query_selector_all(self.SELECTORS["engine_price"])
            if price_spans:
                price_text = price_spans[0].inner_text().strip()
                data["价格"] = price_text + " €"
            
            tech_lines = engine_card.query_selector_all(self.SELECTORS["tech_line"])
            for line in tech_lines:
                try:
                    label_elem = line.query_selector(self.SELECTORS["tech_label"])
                    value_elem = line.query_selector(self.SELECTORS["tech_value"])
                    
                    if label_elem and value_elem:
                        label = label_elem.inner_text().strip()
                        value = value_elem.inner_text().strip()
                        
                        data[label] = value
                except:
                    pass
                    
        except Exception as e:
            pass
        
        return data
    
    # 从子车型卡片中提取数据（用于无发动机配置的子车型）
    def extract_trim_data(self, model_name, trim_name, model_url, trim_info):
        data = {
            "品牌": "PEUGEOT",
            "车型": model_name,
            "子车型": trim_name,
            "型号": f"{model_name} {trim_name}",
            "年款": None,
            "发动机": None,
            "燃料类型": None,
            "变速箱": None,
            "座位数": None,
            "驱动形式": None,
            "价格": None,
            "车型配置网址": model_url,
            "网站来源": self.BASE_URL,
            "数据来源": "比利时_标志"
        }
        
        if trim_info["price"]:
            data["价格"] = trim_info["price"] + " €"
        
        if trim_info["fuel_types"]:
            data["燃料类型"] = ", ".join(trim_info["fuel_types"])
        
        return data
    
    # 从车型配置页面提取所有数据，遍历子车型和发动机
    def extract_model_data(self, model_name, model_url):
        all_engine_data = []
        failed_trims = []
        
        self.handle_popup()
        
        trim_cards = self.get_trim_cards()
        
        if not trim_cards:
            logger.warning(f"未找到子车型: {model_name}")
            failed_trims.append({
                "车型": model_name,
                "子车型": "无",
                "原因": "未找到子车型卡片",
                "网址": model_url
            })
            return all_engine_data, failed_trims
        
        logger.info(f"找到 {len(trim_cards)} 个子车型")
        
        for i, trim_card in enumerate(trim_cards):
            try:
                trim_info = self.extract_trim_info(trim_card)
                trim_name = trim_info["name"] or f"子车型{i+1}"
                
                logger.info(f"处理子车型 [{i+1}/{len(trim_cards)}]: {trim_name}")
                
                trim_card.click()
                
                time.sleep(self.TIMEOUTS["sleep_click"])
                
                self.handle_popup()
                
                engine_cards = []
                for retry in range(RETRY["navigate"]):
                    try:
                        self.page.wait_for_selector(self.SELECTORS["engine_card"], timeout=self.TIMEOUTS["engine_card"])
                        engine_cards = self.get_engine_cards()
                        if engine_cards:
                            break
                    except PlaywrightTimeoutError:
                        if retry < RETRY["navigate"] - 1:
                            logger.warning(f"发动机卡片加载超时，刷新页面重试 ({retry+1}/{RETRY['navigate']})")
                            self.page.reload(wait_until="load", timeout=self.TIMEOUTS["default"])
                            time.sleep(self.TIMEOUTS["sleep_click"])
                            self.handle_popup()
                        else:
                            logger.warning(f"发动机卡片加载超时，已达最大重试次数: {trim_name}")
                            failed_trims.append({
                                "车型": model_name,
                                "子车型": trim_name,
                                "原因": "发动机卡片加载超时",
                                "网址": model_url
                            })
                            trim_data = self.extract_trim_data(model_name, trim_name, model_url, trim_info)
                            all_engine_data.append(trim_data)
                            continue
                
                if not engine_cards:
                    continue
                    
                logger.info(f"找到 {len(engine_cards)} 个发动机")
                
                for j, engine_card in enumerate(engine_cards):
                    for sidebar_retry in range(RETRY["navigate"]):
                        try:
                            engine_data = self.extract_engine_info(
                                engine_card, model_name, trim_name, model_url
                            )
                            break
                        except Exception as e:
                            if "SIDEBAR_TIMEOUT" in str(e) and sidebar_retry < RETRY["navigate"] - 1:
                                logger.warning(f"侧边栏超时，刷新页面重试 ({sidebar_retry+1}/{RETRY['navigate']})")
                                self.page.reload(wait_until="load", timeout=self.TIMEOUTS["default"])
                                time.sleep(self.TIMEOUTS["sleep_click"])
                                self.handle_popup()
                                engine_cards = self.get_engine_cards()
                                if engine_cards and j < len(engine_cards):
                                    engine_card = engine_cards[j]
                            else:
                                engine_data = {
                                    "品牌": "PEUGEOT",
                                    "车型": model_name,
                                    "子车型": trim_name,
                                    "型号": f"{model_name} {trim_name}",
                                    "车型配置网址": model_url,
                                    "网站来源": self.BASE_URL,
                                    "数据来源": "比利时_标志"
                                }
                                if "SIDEBAR_TIMEOUT" not in str(e):
                                    logger.error(f"提取发动机数据出错: {str(e)[:50]}")
                    
                    if not engine_data["价格"] and trim_info["price"]:
                        engine_data["价格"] = trim_info["price"] + " €"
                    
                    all_engine_data.append(engine_data)
                
            except Exception as e:
                logger.error(f"处理子车型出错: {str(e)[:50]}")
                failed_trims.append({
                    "车型": model_name,
                    "子车型": trim_name if 'trim_name' in dir() else f"子车型{i+1}",
                    "原因": str(e)[:50],
                    "网址": model_url
                })
        
        logger.info(f"提取完成: {model_name} 共 {len(all_engine_data)} 条数据")
        return all_engine_data, failed_trims
