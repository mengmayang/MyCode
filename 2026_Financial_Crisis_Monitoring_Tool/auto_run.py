import os
import sys
import json
import logging
import datetime
import traceback
import time
import schedule
from pathlib import Path
from dotenv import load_dotenv

# -------------------------- 1. 配置初始化 --------------------------
# 项目根目录
PROJECT_ROOT = Path(__file__).parent
# 日志配置
LOG_FILE = PROJECT_ROOT / f"finance_report_{datetime.date.today().strftime('%Y%m%d')}.log"
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler(LOG_FILE, encoding='utf-8'),  # 日志写入文件
        logging.StreamHandler(sys.stdout)  # 日志输出到控制台
    ]
)
logger = logging.getLogger(__name__)

# 导入子模块（原有功能）
sys.path.append(str(PROJECT_ROOT))
try:
    # 导入原有脚本的核心函数（假设原有脚本叫 publish_finance_report.py）
    from publish import Publisher
    from financial_data_collector import FinancialDataCollector
except ImportError as e:
    logger.error(f"导入子模块失败：{e}")
    sys.exit(1)

load_dotenv()
APP_ID = os.getenv("WECHAT_APP_ID")
APP_SECRET = os.getenv("WECHAT_APP_SECRET")
COVER_MEDIA_ID = os.getenv("COVER_MEDIA_ID")  # 你的封面图MediaID，建议写在.env里
SCHEDULE_TIME = "11:00"

# -------------------------- 3. 核心业务类（封装逻辑） --------------------------
class FinanceReportPublisher:
    """金融报告发布器，封装所有核心逻辑"""
    def __init__(self):
        print("初始化核心业务类...")
    def collect_data(self):
        try:
            logger.info("开始数据采集...")
            collector = FinancialDataCollector(cache_expire=300)
            report = collector.generate_comprehensive_report()
        finally:
            # 3. 统一关闭session（必须执行，避免资源泄漏）
            logger.info("统一关闭session")
            collector.close()
    def publish_report(self, json_file):
        """发布报告到公众号草稿箱"""
        try:
            logger.info("发布报告到公众号草稿箱...")
            publisher = Publisher()
            publisher.push(json_file)
        except Exception as e:
            logger.error(f"发布报告失败：{str(e)}\n{traceback.format_exc()}")
            return None

    def run_scheduled_task(self):
        """定时任务执行函数（被schedule调用）"""
        try:
            self.collect_data()
            time.sleep(60)
            self.publish_report("金融市场综合报告.json")
        except Exception as e:
            logger.error(f"定时任务执行失败：{str(e)}\n{traceback.format_exc()}")

# -------------------------- 4. 定时任务配置 --------------------------
def start_scheduler(publisher):
    """启动定时任务"""
    # 读取定时配置
    schedule_time = SCHEDULE_TIME
    # 设置定时任务：每天指定时间执行
    schedule.every().day.at(schedule_time).do(publisher.run_scheduled_task)
    
    logger.info(f"========== 定时任务已启动 ==========")
    logger.info(f"定时运行时间：每天 {schedule_time}")
    logger.info(f"按 Ctrl+C 停止定时任务")
    logger.info("====================================\n")
    
    # 保持程序运行，轮询定时任务
    try:
        while True:
            schedule.run_pending()  # 检查是否有任务需要执行
            time.sleep(60)  # 每分钟检查一次（减少资源占用）
    except KeyboardInterrupt:
        logger.info("\n========== 定时任务已手动停止 ==========")
        sys.exit(0)

# -------------------------- 6. 程序启动 --------------------------
if __name__ == "__main__":
    try:
        publisher = FinanceReportPublisher()
        start_scheduler(publisher)
    except Exception as e:
        logger.critical(f"外层程序崩溃：{str(e)}\n{traceback.format_exc()}")
        sys.exit(1)