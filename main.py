# File Role:        主程序入口，协调各模块完成数据采集
# Dependencies:     modules.browser, modules.processor, modules.config, modules.scraper, modules.excel_utils, modules.logger
# Related Modules:  browser.py, processor.py, config.py, scraper.py
# Public API:       main(), run_sequential(), run_parallel()

"""
Peugeot车型配置数据采集脚本（模块化重构版）
功能：从Peugeot比利时官网自动采集所有车型的配置数据
"""

import sys
import os
import multiprocessing
from multiprocessing import Pool, Manager

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from modules.config import CONFIG
from modules.browser import WorkerBrowser
from modules.processor import PageProcessor, process_single_model
from modules.scraper import PeugeotScraper
from modules.excel_utils import ExcelManager
from modules.logger import logger
from modules.json_utils import JsonManager


# 顺序采集模式（单浏览器，复用实例）
def run_sequential():
    all_data = []
    
    cache_dir = CONFIG["cache_base_dir"] if CONFIG["use_cache"] else None
    browser = WorkerBrowser(
        worker_id=1,
        headless=CONFIG["headless"],
        use_cache=CONFIG["use_cache"],
        cache_dir=cache_dir,
        timeout=CONFIG["timeout"]
    )
    
    excel_manager = ExcelManager()
    
    try:
        logger.info("启动浏览器...")
        page = browser.start()
        scraper = PeugeotScraper(page, timeout=CONFIG["timeout"])
        
        processor = PageProcessor(
            scraper=scraper,
            excel_manager=excel_manager,
            config=CONFIG
        )

        logger.info("获取车型列表...")
        car_models = scraper.get_car_models()

        if not car_models:
            logger.warning("未找到车型！程序退出...")
            return []

        logger.info(f"开始处理 {len(car_models)} 个车型")

        for i, model in enumerate(car_models):
            if not browser.is_alive():
                logger.error("浏览器已关闭，请勿手动关闭浏览器窗口")
                break

            logger.info(f"[{i+1}/{len(car_models)}] 开始处理: {model['name']} | URL: {model['url']}")
            
            model_data = processor.process_model_page(model['name'], model['url'])
            all_data.extend(model_data)

        logger.info(f"采集完成，共 {len(all_data)} 条数据")

    except KeyboardInterrupt:
        logger.warning("用户中断采集...")
    except Exception as e:
        logger.error(f"程序出错: {e}")
        import traceback
        traceback.print_exc()
    finally:
        browser.close()
        logger.info("浏览器已关闭")
    
    return all_data


# 并行采集模式（使用多进程，每个进程独立的浏览器实例）
def run_parallel():
    temp_browser = WorkerBrowser(
        worker_id=0,
        headless=CONFIG["headless"],
        use_cache=False,
        cache_dir=None,
        timeout=CONFIG["timeout"]
    )
    
    try:
        logger.info("获取车型列表...")
        page = temp_browser.start()
        scraper = PeugeotScraper(page, timeout=CONFIG["timeout"])
        car_models = scraper.get_car_models()
        temp_browser.close()

        if not car_models:
            logger.warning("未找到车型！程序退出...")
            return []

        logger.info(f"并行处理 {len(car_models)} 个车型")
        logger.info(f"并行度: {CONFIG['parallel_workers']} 个进程")

        model_groups = _split_models(car_models, CONFIG["parallel_workers"])
        
        manager = Manager()
        shared_secondary_types = manager.list()
        shared_lock = manager.Lock()
        
        tasks = [
            (i + 1, model_group, CONFIG, shared_secondary_types, shared_lock)
            for i, model_group in enumerate(model_groups)
            if model_group
        ]
        
        with Pool(processes=CONFIG["parallel_workers"]) as pool:
            results = pool.map(_process_model_worker, tasks)
        
        all_data = []
        for result in results:
            if result:
                all_data.extend(result)
        
        logger.info(f"采集完成，共 {len(all_data)} 条数据")
        return all_data

    except KeyboardInterrupt:
        logger.warning("用户中断采集...")
    except Exception as e:
        logger.error(f"程序出错: {e}")
        import traceback
        traceback.print_exc()
    finally:
        logger.info("并行采集结束")
    
    return []


# 将列表分成n份
def _split_models(models, n):
    k, m = divmod(len(models), n)
    return [models[i * k + min(i, m):(i + 1) * k + min(i + 1, m)] for i in range(n)]


# 进程工作函数：采集多个车型数据
def _process_model_worker(args):
    worker_id, models, config, shared_secondary_types, shared_lock = args
    
    from modules.logger import setup_logger
    process_logger = setup_logger(f"Worker{worker_id}")
    
    browser = None
    all_data = []
    
    try:
        cache_dir = None
        if config["use_cache"]:
            cache_dir = os.path.join(config["cache_base_dir"], f"worker_{worker_id}")
        
        browser = WorkerBrowser(
            worker_id=worker_id,
            headless=config["headless"],
            use_cache=config["use_cache"],
            cache_dir=cache_dir,
            timeout=config["timeout"]
        )
        
        process_logger.info(f"[W{worker_id}] 浏览器已启动，处理 {len(models)} 个车型")
        page = browser.start()
        
        for idx, model in enumerate(models):
            try:
                process_logger.info(f"[W{worker_id}] [{idx+1}/{len(models)}] 开始: {model['name']}")
                
                model_data = process_single_model(
                    browser=browser,
                    model=model,
                    config=config,
                    shared_secondary_types=shared_secondary_types,
                    shared_lock=shared_lock,
                    worker_id=worker_id
                )
                all_data.extend(model_data)
                    
            except Exception as e:
                error_msg = str(e)
                if "has been closed" in error_msg or "Target page" in error_msg:
                    process_logger.error(f"[W{worker_id}] 浏览器意外关闭: {model['name']}")
                    break
                else:
                    process_logger.error(f"[W{worker_id}] 错误: {model['name']} - {error_msg[:80]}")
                continue
        
        process_logger.info(f"[W{worker_id}] 进程完成，共采集 {len(all_data)} 条数据")
        return all_data
            
    except Exception as e:
        process_logger.error(f"[W{worker_id}] 进程错误: {str(e)[:80]}")
        return all_data
    finally:
        if browser:
            try:
                browser.close()
                process_logger.info(f"[W{worker_id}] 浏览器已关闭")
            except:
                pass


# 采集16款主车型并保存到JSON
def collect_and_save_main_models():
    json_manager = JsonManager()
    cache_dir = CONFIG["cache_base_dir"] if CONFIG["use_cache"] else None
    browser = WorkerBrowser(
        worker_id=1,
        headless=CONFIG["headless"],
        use_cache=CONFIG["use_cache"],
        cache_dir=cache_dir,
        timeout=CONFIG["timeout"]
    )
    
    try:
        logger.info("启动浏览器...")
        page = browser.start()
        scraper = PeugeotScraper(page, timeout=CONFIG["timeout"])
        
        logger.info("获取主车型列表...")
        car_models = scraper.get_car_models()
        
        if not car_models:
            logger.warning("未找到车型！")
            return False
        
        logger.info(f"找到 {len(car_models)} 个车型")
        
        # 区分主车型和二级车型
        main_models = []
        secondary_models = []
        
        for model in car_models:
            if "derivedModelCode" in model['url']:
                # URL包含derivedModelCode，是主车型
                main_models.append(model)
            elif "modelCode" in model['url'] or "gamme" in model['url'].lower():
                # URL包含modelCode或gamme，是二级车型
                logger.info(f"识别为二级车型: {model['name']}")
                secondary_models.append(model)
            else:
                # 无法识别，默认为主车型
                logger.warning(f"无法识别车型类型，默认为主车型: {model['name']}")
                main_models.append(model)
        
        logger.info(f"主车型: {len(main_models)} 个")
        logger.info(f"二级车型: {len(secondary_models)} 个")
        
        # 保存主车型到JSON
        if main_models and json_manager.save_main_models(main_models):
            logger.info("主车型列表已保存到JSON")
        else:
            logger.warning("没有主车型或保存失败")
        
        # 处理二级车型：访问页面并提取子车型，保存到对应的JSON文件
        if secondary_models:
            logger.info(f"发现 {len(secondary_models)} 个二级车型，开始处理...")
            
            for idx, sec_model in enumerate(secondary_models, 1):
                try:
                    logger.info(f"[{idx}/{len(secondary_models)}] 处理二级车型: {sec_model['name']}")
                    
                    # 访问二级车型页面，使用domcontentloaded快速加载
                    page.goto(sec_model['url'], wait_until="domcontentloaded", timeout=CONFIG["timeout"])
                    scraper.handle_popup()
                    
                    # 检测页面类型（采集模式）
                    page_type = scraper.detect_page_type(mode="collect")
                    logger.info(f"  页面类型: {page_type}")
                    
                    # 提取子车型链接
                    sub_models = scraper.get_secondary_model_links(sec_model['name'])
                    logger.info(f"  提取到 {len(sub_models)} 个子车型")
                    
                    # 保存到对应的JSON文件（使用去重模式）
                    if page_type == "secondary_type1":
                        json_manager.save_secondary_type1_dedup(sub_models)
                        logger.info(f"  已保存 {len(sub_models)} 个子车型到二级车型1 JSON")
                    elif page_type == "secondary_type2":
                        json_manager.save_secondary_type2_dedup(sub_models)
                        logger.info(f"  已保存 {len(sub_models)} 个子车型到二级车型2 JSON")
                    else:
                        logger.warning(f"  未识别的页面类型: {page_type}")
                        
                except Exception as e:
                    logger.error(f"  处理二级车型失败: {sec_model['name']} - {str(e)[:50]}")
                    continue
            
            logger.info("二级车型处理完成")
        
        return True
            
    except Exception as e:
        logger.error(f"采集主车型出错: {e}")
        import traceback
        traceback.print_exc()
        return False
    finally:
        browser.close()
        logger.info("浏览器已关闭")


# 从JSON读取车型并采集数据
def collect_from_json(json_file, model_type_name):
    json_manager = JsonManager()
    
    # 根据类型读取对应的JSON文件
    if model_type_name == "主车型":
        models = json_manager.load_main_models()
    elif model_type_name == "二级车型1":
        models = json_manager.load_secondary_type1()
    elif model_type_name == "二级车型2":
        models = json_manager.load_secondary_type2()
    else:
        logger.error(f"未知的车型类型: {model_type_name}")
        return []
    
    if not models:
        logger.warning(f"未找到{model_type_name}数据，请先采集")
        return []
    
    logger.info(f"从JSON读取到 {len(models)} 个{model_type_name}")
    
    # 开始采集
    cache_dir = CONFIG["cache_base_dir"] if CONFIG["use_cache"] else None
    browser = WorkerBrowser(
        worker_id=1,
        headless=CONFIG["headless"],
        use_cache=CONFIG["use_cache"],
        cache_dir=cache_dir,
        timeout=CONFIG["timeout"]
    )
    
    excel_manager = ExcelManager()
    all_data = []
    
    try:
        logger.info("启动浏览器...")
        page = browser.start()
        scraper = PeugeotScraper(page, timeout=CONFIG["timeout"])
        
        processor = PageProcessor(
            scraper=scraper,
            excel_manager=excel_manager,
            config=CONFIG
        )
        
        logger.info(f"开始处理 {len(models)} 个{model_type_name}")
        
        for i, model in enumerate(models):
            if not browser.is_alive():
                logger.error("浏览器已关闭，请勿手动关闭浏览器窗口")
                break
            
            logger.info(f"[{i+1}/{len(models)}] 开始处理: {model['name']} | URL: {model['url']}")
            
            model_data = processor.process_model_page(model['name'], model['url'])
            all_data.extend(model_data)
        
        logger.info(f"采集完成，共 {len(all_data)} 条数据")
        return all_data
        
    except KeyboardInterrupt:
        logger.warning("用户中断采集...")
    except Exception as e:
        logger.error(f"程序出错: {e}")
        import traceback
        traceback.print_exc()
    finally:
        browser.close()
        logger.info("浏览器已关闭")
    
    return all_data


# 一键采集所有子车型（主车型 + 二级车型1 + 二级车型2）- 多进程版本
def collect_all_sub_models():
    json_manager = JsonManager()
    
    # 读取所有车型列表
    all_models = []
    model_types = [
        ("main_models.json", "主车型", json_manager.load_main_models),
        ("secondary_type1.json", "二级车型1", json_manager.load_secondary_type1),
        ("secondary_type2.json", "二级车型2", json_manager.load_secondary_type2)
    ]
    
    for json_file, model_type_name, load_func in model_types:
        models = load_func()
        if models:
            all_models.extend(models)
        else:
            logger.warning(f"未找到{model_type_name}数据，跳过")
    
    if not all_models:
        logger.warning("没有找到任何车型数据，请先执行选项1采集主车型")
        return []
    
    logger.info(f"总共 {len(all_models)} 个车型待采集")
    logger.info(f"并行度: {CONFIG['parallel_workers']} 个进程")
    
    # 将车型分配给多个进程
    model_groups = _split_models(all_models, CONFIG["parallel_workers"])
    
    # 创建共享变量
    manager = Manager()
    shared_secondary_types = manager.list()
    shared_lock = manager.Lock()
    
    # 准备任务
    tasks = [
        (i + 1, model_group, CONFIG, shared_secondary_types, shared_lock)
        for i, model_group in enumerate(model_groups)
        if model_group
    ]
    
    # 使用多进程池并行处理
    try:
        with Pool(processes=CONFIG["parallel_workers"]) as pool:
            results = pool.map(_process_model_worker, tasks)
        
        # 合并所有结果
        all_data = []
        for result in results:
            if result:
                all_data.extend(result)
        
        logger.info("=" * 80)
        logger.info(f"所有子车型采集完成，共 {len(all_data)} 条数据")
        logger.info("=" * 80)
        
        return all_data
        
    except KeyboardInterrupt:
        logger.warning("用户中断采集...")
    except Exception as e:
        logger.error(f"程序出错: {e}")
        import traceback
        traceback.print_exc()
    finally:
        logger.info("并行采集结束")
    
    return []


# 显示菜单
def show_menu():
    json_manager = JsonManager()
    stats = json_manager.get_stats()
    
    print("\n" + "=" * 80)
    print("Peugeot 车型配置数据采集系统")
    print("=" * 80)
    print("\n【当前数据状态】")
    for model_type, info in stats.items():
        print(f"  {model_type}: {info['count']} 个车型 (更新时间: {info['timestamp']})")
    
    print("\n【请选择操作】")
    print("  1. 采集16款主车型（保存到JSON）")
    print("  2. 一键采集子车型（主车型 + 二级车型1 + 二级车型2）")
    print("  3. 查看数据统计")
    print("  0. 退出")
    print("=" * 80)
    
    choice = input("\n请输入选项 (0-3): ").strip()
    return choice


# 主函数
def main():
    while True:
        choice = show_menu()
        
        if choice == "0":
            logger.info("程序退出")
            break
        
        elif choice == "1":
            logger.info("=" * 80)
            logger.info("开始采集16款主车型...")
            logger.info("=" * 80)
            collect_and_save_main_models()
        
        elif choice == "2":
            logger.info("=" * 80)
            logger.info("开始一键采集所有子车型...")
            logger.info("=" * 80)
            collect_all_sub_models()
        
        elif choice == "3":
            json_manager = JsonManager()
            stats = json_manager.get_stats()
            print("\n" + "=" * 80)
            print("【数据统计】")
            print("=" * 80)
            for model_type, info in stats.items():
                print(f"\n{model_type}:")
                print(f"  数量: {info['count']} 个")
                print(f"  更新时间: {info['timestamp']}")
                print(f"  文件路径: {info['file_path']}")
            print("=" * 80)
        
        else:
            logger.warning("无效选项，请重新选择")
        
        if choice != "0":
            input("\n按回车键继续...")


if __name__ == "__main__":
    multiprocessing.freeze_support()
    main()
