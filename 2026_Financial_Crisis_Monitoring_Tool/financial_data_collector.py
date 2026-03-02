# ===================== 完整的金融数据采集类 =====================
import requests
import time
import json
import os
import re
import warnings
import traceback
import pandas as pd
import akshare as ak
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from datetime import datetime

# 忽略无关警告
warnings.filterwarnings('ignore')

class FinancialDataCollector:
    """金融数据采集类 - 统一管理session，复用连接，统一关闭"""
    
    def __init__(self, cache_expire=300):
        """
        初始化采集器
        :param cache_expire: 缓存过期时间（秒），默认5分钟
        """
        # 初始化配置
        self.cache_expire = cache_expire
        self.HEADERS = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
            "Referer": "https://www.eastmoney.com/"
        }
        self.PMI_THRESHOLD = 50  # PMI荣枯线
        # 核心：创建全局session，所有接口复用
        self.session = self._create_super_session()
        print("✅ 金融数据采集器初始化完成，session已创建")
    
    def _create_super_session(self):
        """内部方法：创建极致伪装的请求会话"""
        retry_strategy = Retry(
            total=5,
            backoff_factor=2,
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["GET"]
        )
        adapter = HTTPAdapter(max_retries=retry_strategy, pool_connections=20, pool_maxsize=20)
        
        session = requests.Session()
        session.mount("https://", adapter)
        session.mount("http://", adapter)
        
        # 完整的浏览器请求头
        session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36",
            "Referer": "https://quote.eastmoney.com/forex/XAUUSD.html",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
            "Accept-Language": "zh-CN,zh;q=0.9,en-US;q=0.8,en;q=0.7",
            "Accept-Encoding": "gzip, deflate, br, zstd",
            "Connection": "keep-alive",
            "Upgrade-Insecure-Requests": "1",
            "Sec-Fetch-Dest": "document",
            "Sec-Fetch-Mode": "navigate",
            "Sec-Fetch-Site": "same-origin",
            "Sec-Fetch-User": "?1",
            "Cache-Control": "max-age=0",
            "Cookie": "EMFUND1=null; EMFUND2=null; EMFUND3=null; EMFUND4=null; EMFUND5=null; EMFUND6=null; EMFUND7=null; EMFUND8=null; EMFUND0=null; st_si=99999999999999; st_asi=delete"
        })
        session.headers["Connection"] = "close"
        return session
    
    # ===================== 缓存工具方法 =====================
    def _get_cached_data(self, cache_key):
        """读取本地缓存数据"""
        cache_file = f"{cache_key}_cache.json"
        if os.path.exists(cache_file):
            with open(cache_file, "r", encoding="utf-8") as f:
                cache = json.load(f)
            if time.time() - cache["timestamp"] < self.cache_expire:
                return cache["data"]
        return None

    def _save_cached_data(self, cache_key, data):
        """保存数据到本地缓存"""
        cache_file = f"{cache_key}_cache.json"
        with open(cache_file, "w", encoding="utf-8") as f:
            json.dump({"timestamp": time.time(), "data": data}, f)

    # ===================== 数据采集接口方法 =====================
    def get_hs300_change(self):
        """获取沪深300涨跌幅"""
        cached = self._get_cached_data("hs300_change")
        if cached:
            return cached
        try:
            # 预热东方财富首页（提升接口成功率）
            try:
                self.session.get("https://www.eastmoney.com/", timeout=10)
                time.sleep(2)
            except:
                pass
            url = "https://push2.eastmoney.com/api/qt/stock/get"
            params = {
                "invt": 2,
                "fltt": 1,
                "fields": "f58,f107,f57,f43,f59,f169,f170,f152,f46,f60,f44,f45,f47,f48,f19,f532,f39,f161,f49,f171,f50,f86,f600,f601,f154,f84,f85,f168,f108,f116,f167,f164,f92,f71,f117,f292,f113,f114,f115,f119,f120,f121,f122,f296",
                "secid": "1.000300",
                "ut": "fa5fd1943c7b386f172d6893dbfba10b",
                "wbp2u": "|0|0|0|web",
                "dect": 1
            }
            # 复用类内session
            response = self.session.get(url, params=params, timeout=10)
            response.encoding = 'utf-8'
            json_str = re.search(r'\{.*\}', response.text).group()
            data = json.loads(json_str)

            if data.get('rc') != 0:
                return {"状态": "失败", "原因": "接口返回错误"}
            
            inner_data = data['data']
            hs300_index = round(inner_data['f43'] / 100, 2)
            hs300_change_pct = float(inner_data['f170']) / 100

            return {"沪深300指数": hs300_index, "沪深300涨跌幅(%)": round(hs300_change_pct, 3)}
        except Exception as e:
            print(f"获取沪深300失败: {e}")
            return {"沪深300指数": 0.0, "沪深300涨跌幅(%)": 0.0}

    def get_sp500(self):
        """获取标普500数据"""
        cached = self._get_cached_data("sp500")
        if cached:
            return cached
        # 预热东方财富首页（提升接口成功率）
        try:
            self.session.get("https://www.eastmoney.com/", timeout=10)
            time.sleep(2)
        except:
            pass
        url = "https://push2.eastmoney.com/api/qt/clist/get"
        params = {
            "np": "1", "fltt": "1", "invt": "2",
            "fs": "i:100.DJIA,i:100.SPX,i:100.NDX,i:100.TSX,i:100.BVSP,i:100.MXX",
            "fields": "f12,f13,f14,f292,f1,f2,f4,f3,f152,f17,f18,f15,f16,f7,f124",
            "fid": "f3", "pn": "1", "pz": "20", "po": "1", "dect": "1",
            "ut": "fa5fd1943c7b386f172d6893dbfba10b",
            "wbp2u": "|0|0|0|web"
        }
        try:
            response = self.session.get(url, params=params, timeout=10)
            response.encoding = 'utf-8'
            json_str = re.search(r'\{.*\}', response.text).group()
            data = json.loads(json_str)
            
            if data.get('rc') != 0:
                return {"状态": "失败", "原因": "接口返回错误"}
                
            for item in data.get('data', {}).get('diff', []):
                if item.get('f12') == "SPX":
                    latest_price = item.get('f2')
                    prev_close = item.get('f18')
                    change_pct = ((latest_price - prev_close) / prev_close) * 100 if (latest_price and prev_close and prev_close != 0) else None
                    
                    return {
                        "标普500最新价": latest_price,
                        "标普500涨跌幅(%)": f"{round(change_pct, 2)} %" if change_pct else "未知",
                        "标普500昨日收盘价": prev_close
                    }
            return {"状态": "失败", "原因": "未找到标普500数据"}
        except Exception as e:
            print(f"获取标普500失败: {e}")
            return {"状态": "失败", "原因": str(e)}

    def get_us10y(self):
        """获取美国10年期国债收益率（修复版：使用更稳定的基础行情接口）"""
        cached = self._get_cached_data("us10y")
        if cached:
            return cached
        
        # 预热东方财富首页（提升接口成功率）
        try:
            self.session.get("https://www.eastmoney.com/", timeout=10)
            time.sleep(2)
        except:
            pass
        
        # 使用更稳定的基础行情接口，移除失效的wbp2u参数
        url = "https://push2.eastmoney.com/api/qt/stock/get"
        params = {
            "secid": "171.US10Y",          # 美国10年期国债收益率的secid
            "fields": "f43,f60,f170,f59",  # 最新价、昨日收盘价、涨跌幅、小数位数
            "ut": "fa5fd1943c7b386f172d6893dbfba10b",
            "invt": "2",
            "fltt": "1",
            "dect": "1",
            "_": str(int(time.time() * 1000))  # 时间戳防缓存
        }
        try:
            # 增加超时时间，关闭重定向，提升稳定性
            response = self.session.get(
                url, 
                params=params, 
                timeout=20, 
                allow_redirects=False,
                verify=False  # 临时关闭SSL验证（解决部分环境的证书问题）
            )
            response.encoding = 'utf-8'
            # 处理可能的jQuery包裹响应
            raw_text = response.text.strip()
            json_str = raw_text[raw_text.find('({')+1 : raw_text.rfind('})')+1] if raw_text.startswith("jQuery") else raw_text
            data = json.loads(json_str)
        
            if data.get('rc') != 0 or not data.get('data'):
                raise Exception(f"接口返回错误：{data.get('msg', '未知错误')}")
            
            # 解析核心数据
            data = data['data']
            decimal_divisor = 10 ** int(data.get('f59', 2))  # 根据小数位计算除数
            latest_yield = float(data['f43']) / decimal_divisor  # 最新收益率
            prev_close = float(data['f60']) / decimal_divisor    # 昨日收盘价
            change_pct = float(data['f170']) / 100               # 涨跌幅（%）

            # 新增：风险评估
            risk_level, risk_status, investment_suggestion = self._assess_us10y_risk(latest_yield)
            
            result = {
                "美国10年期国债收益率": f"{latest_yield:.4f} %",
                "国债收益率涨跌幅(%)": f"{round(change_pct, 2)} %",
                "国债收益率昨日值": f"{prev_close:.4f} %",
                # "原始数据验证": f"最新值={data['f43']}, 小数位={data['f59']}"  # 调试用，可删除
                "风险等级": risk_level,
                "收益率状态": risk_status,
                "投资建议": investment_suggestion
            }
            
            self._save_cached_data("us10y", result)
            return result
        except Exception as e:
            error_msg = f"获取美国10年期国债收益率失败: {str(e)}"
            print(error_msg)
            
            # 提供兜底默认值（保证程序不中断）
            default_data = {
                "美国10年期国债收益率": "0.00 %",
                "国债收益率涨跌幅(%)": "0.00 %",
                "国债收益率昨日值": "0.00 %",
                "风险等级": "⚠️ 数据异常",
                "收益率状态": "接口调用失败，使用兜底值评估",
                "投资建议": investment_suggestion,
                "状态": "失败",
                "原因": error_msg
            }
            self._save_cached_data("us10y", default_data)
            return default_data
    def get_cybzh(self):
        """获取创业板指数据"""
        url = "https://push2his.eastmoney.com/api/qt/stock/kline/get"
        params = {
            "secid": "0.399006", "ut": "fa5fd1943c7b386f172d6893dbfba10b",
            "fields1": "f1,f2,f3,f4,f5,f6",
            "fields2": "f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61",
            "klt": "101", "fqt": "1", "end": "20500101", "lmt": "1"
        }
        try:
            response = self.session.get(url, params=params, timeout=10)
            response.encoding = 'utf-8'
            json_str = re.search(r'\{.*\}', response.text).group()
            data = json.loads(json_str)
            
            if data.get('rc') != 0:
                return {"状态": "失败", "原因": "接口返回错误"}
            
            kline_data = data.get('data', {})
            pre_close = kline_data.get('preKPrice')
            klines = kline_data.get('klines', [])
            
            if not klines:
                return {"状态": "失败", "原因": "未获取到K线数据"}
            
            last_kline = klines[-1]
            parts = last_kline.split(',')
            close = float(parts[4])
            change_pct = float(parts[8])
            
            return {
                "创业板指最新价": close,
                "创业板指涨跌幅(%)": f"{change_pct} %",
                "创业板指昨日收盘价": pre_close
            }
        except Exception as e:
            print(f"获取创业板指失败: {e}")
            return {"状态": "失败", "原因": str(e)}
    
    def get_gold(self):
        """获取黄金数据（复用session+缓存）"""
        cached = self._get_cached_data("gold")
        if cached:
            return cached
        
        try:
            time.sleep(3)
            url = "https://push2.eastmoney.com/api/qt/stock/get"
            params = {
                "invt": "2",
                "fltt": "1",
                "fields": "f43,f44,f45,f46,f47,f60,f170",  # 精简到我们需要的字段
                "secid": "122.XAU",                    # 黄金的secid
                "ut": "fa5fd1943c7b386f172d6893dbfba10b",
                "wbp2u": "|0|0|0|web",
                "dect": "1"
            }
            response = self.session.get(url, params=params, timeout=15)
            response.encoding = 'utf-8'
            json_str = re.search(r'\{.*\}', response.text).group()
            result = json.loads(json_str)
            
            if result.get("data"):
                data = result["data"]
                gold_data = {
                    "黄金最新价(美元/盎司)": round(data["f43"] / 100, 2),
                    "黄金涨跌幅(%)": round(data["f170"] / 100, 2),
                    "黄金昨日收盘价(美元/盎司)": round(data["f60"] / 100, 2)
                }
                self._save_cached_data("gold", gold_data)
                return gold_data
        except Exception as e:
            print(f"获取黄金数据失败: {e}")
        
        # 兜底值
        default_data = {"黄金最新价(美元/盎司)": 0.00, "黄金涨跌幅(%)": 0.00, "黄金昨日收盘价(美元/盎司)": 0.00}
        self._save_cached_data("gold", default_data)
        return default_data
    
    def get_silver(self):
        """获取白银数据（复用session+缓存）"""
        cached = self._get_cached_data("silver")
        if cached:
            return cached
        
        try:
            time.sleep(3)  # 防反爬等待
            url = "https://push2.eastmoney.com/api/qt/stock/get"
            params = {
                "invt": "2", "fltt": "1",
                "fields": "f43,f44,f45,f46,f47,f60,f59,f170",
                "secid": "122.XAG",
                "ut": "fa5fd1943c7b386f172d6893dbfba10b",
                "wbp2u": "|0|0|0|web", "dect": "1"
            }
            response = self.session.get(url, params=params, timeout=20, allow_redirects=False)
            raw_text = response.text.strip()
            
            # 处理jQuery包裹的响应
            json_str = raw_text[raw_text.find('({')+1 : raw_text.rfind('})')+1] if raw_text.startswith("jQuery") else raw_text
            result = json.loads(json_str)
            
            if result.get("data"):
                data = result["data"]
                decimal_divisor = 100 if data.get("f59", 2) == 2 else 1
                silver_data = {
                    "白银最新价(美元/盎司)": round(data["f43"] / decimal_divisor, 2),
                    "白银涨跌幅(%)": round(data["f170"] / 100, 2),
                    "白银昨日收盘价(美元/盎司)": round(data["f60"] / decimal_divisor, 2)
                }
                self._save_cached_data("silver", silver_data)
                return silver_data
        except Exception as e:
            print(f"获取白银数据失败: {e}")
        
        # 兜底默认值
        default_data = {
            "白银最新价(美元/盎司)": 0.00,
            "白银涨跌幅(%)": 0.00,
            "白银昨日收盘价(美元/盎司)": 0.00,
            
        }
        self._save_cached_data("silver", default_data)
        return default_data
    
    def get_bank_index(self):
        """获取中证银行指数(399986)实时数据"""
        cached = self._get_cached_data("bank_index")
        if cached:
            return cached

        try:
            time.sleep(3)
            url = "https://push2.eastmoney.com/api/qt/stock/get"
            params = {
                "secid": "0.399986",
                "fields": "f43,f60,f47,f169,f170,f59",
                "ut": "6d2ffaa6a585d612eda28417681d58fb",
                "invt": "2", "_": str(int(time.time() * 1000))  # 时间戳防缓存
            }
            
            response = self.session.get(url, params=params, timeout=20, allow_redirects=False)
            raw_text = response.text.strip()
            json_str = raw_text[raw_text.find('({')+1 : raw_text.rfind('})')+1] if raw_text.startswith("jQuery") else raw_text
            result = json.loads(json_str)
            
            if result.get("data"):
                data = result["data"]
                latest_raw = data.get('f43')
                prev_close_raw = data.get('f60')
                decimal = data.get('f59', 2)
                
                latest = latest_raw / (10 ** decimal) if latest_raw else None
                prev_close = prev_close_raw / (10 ** decimal) if prev_close_raw else None
                
                change_raw = data.get('f170') or data.get('f169')
                change_pct = change_raw / 100 if change_raw is not None else None
                change_pct_str = f"{change_pct} %" if change_pct is not None else None
                
                bank_data = {
                    "中证银行最新价": latest,
                    "中证银行涨跌幅(%)": change_pct_str,
                    "中证银行昨日收盘价": prev_close
                }
                self._save_cached_data("bank_index", bank_data)
                return bank_data
        except Exception as e:
            print(f"获取中证银行指数失败: {e}")
        
        return {"状态": "失败", "原因": "接口调用失败"}
    
    # ===================== PMI风险评估 =====================
    def get_pmi_risk_report(self):
        """生成近3个月PMI风险监控报告"""
        try:
            pmi_df = ak.macro_china_pmi()
            if pmi_df.empty:
                return {"状态": "失败", "原因": "获取PMI数据为空"}
            
            latest_3months = pmi_df.head(min(3, len(pmi_df))).reset_index(drop=True)
            month_count = len(latest_3months)
            
            def get_status(pmi_val):
                """判断PMI状态"""
                if pd.isna(pmi_val) or not isinstance(pmi_val, (int, float)):
                    return "📛 数据缺失", "数据缺失"
                return ("✅ 健康（扩张）", "健康") if pmi_val >= self.PMI_THRESHOLD else ("❌ 不健康（收缩）", "不健康")
            
            month_details = []
            manufacturing_values = []
            non_manufacturing_values = []
            
            for idx in range(month_count):
                row = latest_3months.iloc[idx]
                month = row.get("月份", "未知月份")
                manufacturing = row.get("制造业-指数", None)
                non_manufacturing = row.get("非制造业-指数", None)
                
                manu_status, manu_status_text = get_status(manufacturing)
                non_manu_status, non_manu_status_text = get_status(non_manufacturing)
                
                # 风险提示
                risk_tip = ""
                if manu_status_text != "数据缺失" and non_manu_status_text != "数据缺失":
                    if manu_status_text == "不健康" and non_manu_status_text == "不健康":
                        risk_tip = "双行业同步收缩，经济活跃度下降"
                    elif manu_status_text == "健康" and non_manu_status_text == "健康":
                        risk_tip = "双行业同步扩张，经济活跃度提升"
                    elif manu_status_text == "健康" and non_manu_status_text == "不健康":
                        risk_tip = "制造业扩张、非制造业收缩，结构分化"
                    else:
                        risk_tip = "制造业收缩、非制造业扩张，结构分化"
                else:
                    risk_tip = "部分数据缺失，无法完整评估"
                
                month_detail = {
                    "月份": month,
                    "制造业PMI": manufacturing,
                    "制造业状态": manu_status,
                    "非制造业PMI": non_manufacturing,
                    "非制造业状态": non_manu_status,
                    "风险提示": risk_tip
                }
                month_details.append(month_detail)
                
                # 收集有效数值
                if isinstance(manufacturing, (int, float)) and not pd.isna(manufacturing):
                    manufacturing_values.append(manufacturing)
                if isinstance(non_manufacturing, (int, float)) and not pd.isna(non_manufacturing):
                    non_manufacturing_values.append(non_manufacturing)
            
            def analyze_trend_and_risk(values, name):
                """分析趋势和风险等级"""
                if len(values) < 2:
                    return f"{name}数据不足（仅{len(values)}个月），无法分析趋势", "无评级"
                
                # 趋势判断
                if all(values[i] > values[i+1] for i in range(len(values)-1)):
                    trend = f"{name}连续{len(values)}个月下降"
                elif all(values[i] < values[i+1] for i in range(len(values)-1)):
                    trend = f"{name}连续{len(values)}个月上升"
                elif values[0] < self.PMI_THRESHOLD and values[-1] >= self.PMI_THRESHOLD:
                    trend = f"{name}从收缩转为扩张"
                elif values[0] >= self.PMI_THRESHOLD and values[-1] < self.PMI_THRESHOLD:
                    trend = f"{name}从扩张转为收缩"
                elif all(v < self.PMI_THRESHOLD for v in values):
                    trend = f"{name}连续{len(values)}个月收缩"
                elif all(v >= self.PMI_THRESHOLD for v in values):
                    trend = f"{name}连续{len(values)}个月扩张"
                else:
                    trend = f"{name}近{len(values)}个月波动回落"
                
                # 风险等级
                risk_level = "中等风险"
                if "连续3个月收缩" in trend or "扩张转为收缩" in trend:
                    risk_level = "高风险"
                elif "连续3个月扩张" in trend or "收缩转为扩张" in trend:
                    risk_level = "低风险"
                elif all(v >= 51 for v in values):
                    risk_level = "无风险"
                
                return trend, risk_level
            
            # 分析制造业/非制造业趋势和风险
            manu_trend, manu_risk = analyze_trend_and_risk(manufacturing_values, "制造业PMI")
            non_manu_trend, non_manu_risk = analyze_trend_and_risk(non_manufacturing_values, "非制造业PMI")
            
            # 整体风险等级
            if manu_risk == "高风险" and non_manu_risk == "高风险":
                overall_risk = "高风险"
            elif manu_risk == "低风险" and non_manu_risk == "低风险":
                overall_risk = "低风险"
            elif manu_risk == "无风险" and non_manu_risk == "无风险":
                overall_risk = "无风险"
            else:
                overall_risk = "中等风险"
            
            # 关键结论
            conclusion_1 = ""
            if len(manufacturing_values) >= 2:
                if manufacturing_values[0] < self.PMI_THRESHOLD and manufacturing_values[-1] >= self.PMI_THRESHOLD:
                    conclusion_1 = "复苏回暖：制造业从收缩转为扩张"
                elif all(v >= self.PMI_THRESHOLD for v in manufacturing_values):
                    conclusion_1 = "持续扩张：制造业连续多月处于扩张区间"
                elif all(v < self.PMI_THRESHOLD for v in manufacturing_values):
                    conclusion_1 = "持续收缩：制造业连续多月处于收缩区间"
                else:
                    conclusion_1 = "波动走势：制造业PMI呈现震荡格局"
            else:
                conclusion_1 = "数据不足：制造业PMI数据少于2个月，无法判断趋势"
            
            conclusion_2 = f"同步走势：制造业与非制造业风险等级均为{manu_risk}" if manu_risk == non_manu_risk else f"结构分化：制造业({manu_risk}) vs 非制造业({non_manu_risk})"
            conclusion_3 = "风险预警：经济景气度偏弱，需关注后续走势" if overall_risk in ["高风险", "中等风险"] else "无明显风险：经济处于健康扩张区间"
            
            return {
                "状态": "成功",
                "月度详情": month_details,
                "制造业风险": {"趋势": manu_trend, "等级": manu_risk},
                "非制造业风险": {"趋势": non_manu_trend, "等级": non_manu_risk},
                "整体风险等级": overall_risk,
                "关键结论": [conclusion_1, conclusion_2, conclusion_3]
            }
        except Exception as e:
            error_msg = f"PMI报告生成失败：{str(e)}\n详细报错：{traceback.format_exc()}"
            print(error_msg)
            return {"状态": "失败", "原因": error_msg}
    
    def get_hs300_2022_low(self):
        """获取沪深300指数2022年的历史最低点位（固定参考值）"""
        return 3495.78
    
    def _assess_us_stock_risk(self, week_change, two_week_change, month_change):
        """
        内部方法：评估美股单指数的波动风险等级和投资建议
        :param week_change: 周涨跌幅（%）
        :param two_week_change: 连续两周涨跌幅（%）
        :param month_change: 月度涨跌幅（%）
        :return: 风险等级、波动状态、投资建议
        """
        # 转换为浮点数
        try:
            week_change = float(week_change)
            two_week_change = float(two_week_change)
            month_change = float(month_change)
        except (ValueError, TypeError):
            return {
                "风险等级": "❓ 无法评估",
                "波动状态": "数据异常，无法判断波动情况",
                "投资建议": "无法给出建议，请检查数据"
            }
        
        # 风险等级判断
        if abs(week_change) <= 2:
            risk_level = "✅ 正常"
            status = f"周波动{week_change:.2f}%，处于正常区间（±2%）"
            suggestion = "维持正常投资配置，无需调整"
        elif week_change < -5:  # 单周跌＞5%
            risk_level = "⚠️ 预警"
            status = f"单周下跌{abs(week_change):.2f}%（＞5%），进入预警区间"
            suggestion = "不再加仓美股相关资产，观望为主"
        elif two_week_change < -8:  # 连续两周跌＞8%
            risk_level = "🔴 危险"
            status = f"连续两周下跌{abs(two_week_change):.2f}%（＞8%），进入危险区间"
            suggestion = "清仓题材股、垃圾股、高负债公司股票"
        elif month_change < -15:  # 1个月跌＞15%
            risk_level = "🟥 极端"
            status = f"1个月下跌{abs(month_change):.2f}%（＞15%），进入极端风险区间"
            suggestion = "进入「危机模式」，仅保留核心优质资产，大幅降低仓位"
        else:
            risk_level = "🟡 关注"
            status = f"周波动{week_change:.2f}%（2%-5%），需关注后续走势"
            suggestion = "适度控制仓位，避免追高"
        
        return {
            "风险等级": risk_level,
            "波动状态": status,
            "投资建议": suggestion
        }
    
    def _assess_us10y_risk(self, yield_value):
        """
        内部方法：评估美国10年期国债收益率风险等级和投资建议
        :param yield_value: 浮点数，国债收益率数值（如4.25）
        :return: 风险等级、状态描述、投资建议
        """
        # 转换为浮点数（处理字符串格式）
        try:
            if isinstance(yield_value, str):
                # 提取数字部分（如"4.2500 %" → 4.25）
                yield_value = float(re.search(r'(\d+\.\d+)', yield_value).group(1))
            else:
                yield_value = float(yield_value)
        except (ValueError, AttributeError, TypeError):
            return "无法评估", "收益率数据异常", "无法给出建议"
        
        # 风险等级判断
        if 3.5 <= yield_value <= 4.2:
            risk_level = "✅ 正常"
            status = "收益率处于合理区间（3.5%～4.2%）"
            suggestion = "维持正常投资配置，无需调整"
        elif 4.2 < yield_value <= 4.5:
            risk_level = "⚠️ 关注"
            status = "收益率偏高（4.2%～4.5%），接近预警线"
            suggestion = "适度降低高风险资产仓位，观望为主"
        elif 4.5 < yield_value <= 4.8:
            risk_level = "🔴 预警"
            status = "收益率持续＞4.5%，进入预警区间"
            suggestion = "停止买入股票、基金等风险资产"
        elif 4.8 < yield_value <= 5.2:
            risk_level = "🟥 危险"
            status = "收益率单日暴涨突破4.8%，进入危险区间"
            suggestion = "减仓所有高风险资产（股票/基金/可转债等）"
        elif yield_value > 5.2:
            risk_level = "🟪 极端"
            status = "收益率突破5.2%，进入极端风险区间"
            suggestion = "仅保留现金 + 黄金，清仓所有风险资产"
        else:  # < 3.5%
            risk_level = "🟢 低利率"
            status = "收益率＜3.5%，低利率环境"
            suggestion = "可适度增加权益类资产配置"
        
        return risk_level, status, suggestion
    
    def _assess_precious_metal_risk(self, gold_price, gold_change, silver_price, silver_change, us10y_yield):
        """
        内部方法：贵金属风险 + 金银比危机预警
        :param gold_price: 黄金最新价
        :param gold_change: 黄金涨跌幅(%)
        :param silver_price: 白银最新价
        :param silver_change: 白银涨跌幅(%)
        :param us10y_yield: 美国10年期国债收益率
        :return: 黄金风险、白银风险、综合评估(含金银比危机等级)
        """
        try:
            gold_price = float(gold_price)
            gold_change = float(gold_change)
            silver_price = float(silver_price)
            silver_change = float(silver_change)

            # 处理美债收益率字符串格式："4.2500 %" → 4.25
            if isinstance(us10y_yield, str):
                us10y_yield = float(re.search(r'(\d+\.\d+)', us10y_yield).group(1))
            else:
                us10y_yield = float(us10y_yield)
        except:
            gold_risk = {"风险等级": "❓ 无法评估", "价格状态": "数据异常", "投资建议": "等待数据正常"}
            silver_risk = {"风险等级": "❓ 无法评估", "价格状态": "数据异常", "投资建议": "等待数据正常"}
            comprehensive = {
                "综合风险等级": "❓ 无法评估",
                "金银比": None,
                "危机等级": "数据异常",
                "核心逻辑": "数据异常",
                "配置建议": "观望"
            }
            return gold_risk, silver_risk, comprehensive

        # ===================== 金银比（金融危机核心指标） =====================
        if silver_price <= 0:
            gold_silver_ratio = 80
        else:
            gold_silver_ratio = gold_price / silver_price

        # 危机等级（你指定的标准）
        if gold_silver_ratio > 120:
            crisis_level = "🟪 极端危机区间（金融危机）"
        elif gold_silver_ratio > 100:
            crisis_level = "🟥 危险区间（危机信号）"
        elif gold_silver_ratio > 80:
            crisis_level = "⚠️ 预警区间（避险升温）"
        else:
            crisis_level = "✅ 正常区间"

        # ===================== 黄金风险 =====================
        gold_risk_level = "✅ 正常"
        gold_status = ""
        gold_suggestion = "黄金正常配置 5%~10%"

        # 波动率
        if abs(gold_change) > 3:
            gold_risk_level = "⚠️ 波动加剧"
            gold_status = f"单日波动 {gold_change:.2f}%，超3%阈值"
            gold_suggestion = "不追涨杀跌，观望为主"
        elif abs(gold_change) > 5:
            gold_risk_level = "🔴 剧烈波动"
            gold_status = f"单日波动 {gold_change:.2f}%，超5%阈值"
            gold_suggestion = "减仓避险，锁定部分仓位"

        # 美债收益率背离（宏观强信号）
        if us10y_yield > 4.5 and gold_change > 2:
            gold_risk_level = "🟥 高风险（背离）"
            gold_status = f"收益率{us10y_yield:.2f}%>4.5%，黄金却强势上涨，强避险信号"
            gold_suggestion = "可持有黄金避险，但不再加仓"
        elif us10y_yield < 3.8 and gold_change < -1:
            gold_risk_level = "🟢 低风险"
            gold_status = f"收益率<3.8%，黄金偏强，配置价值高"
            gold_suggestion = "可逢低配置黄金"

        gold_risk = {
            "风险等级": gold_risk_level,
            "价格状态": gold_status,
            "投资建议": gold_suggestion
        }

        # ===================== 白银风险 =====================
        silver_risk_level = "✅ 正常"
        silver_status = f"金银比 {gold_silver_ratio:.1f}"
        silver_suggestion = "白银配置 2%~5%"

        if abs(silver_change) > 5:
            silver_risk_level = "⚠️ 波动过热"
            silver_status = f"单日波动{silver_change:.2f}%，超5% | 金银比{gold_silver_ratio:.1f}"
            silver_suggestion = "白银波动大，严格止盈止损"
        elif abs(silver_change) > 8:
            silver_risk_level = "🔴 极端波动"
            silver_status = f"单日波动{silver_change:.2f}%，超8% | 金银比{gold_silver_ratio:.1f}"
            silver_suggestion = "大幅减仓白银"

        # 金银比给出白银明确建议
        if gold_silver_ratio > 100:
            silver_suggestion = "金银比极高，白银被严重低估，可小额定投"
        elif gold_silver_ratio < 60:
            silver_suggestion = "金银比偏低，白银偏贵，不建议加仓"

        silver_risk = {
            "风险等级": silver_risk_level,
            "价格状态": silver_status,
            "投资建议": silver_suggestion
        }

        # ===================== 综合 =====================
        risk_map = {
            "✅ 正常": 0,
            "🟢 低风险": 0,
            "⚠️ 波动加剧": 1,
            "⚠️ 波动过热": 1,
            "🔴 剧烈波动": 2,
            "🔴 极端波动": 2,
            "🟥 高风险（背离）": 3
        }
        max_risk = max(gold_risk_level, silver_risk_level, key=lambda x: risk_map.get(x, 0))

        # 最终配置建议
        if "危机" in crisis_level:
            config_suggestion = "危机区间：增持黄金，减持风险资产，白银可小额定投"
        elif "危险" in crisis_level:
            config_suggestion = "危险区间：黄金为主，白银谨慎"
        elif "预警" in crisis_level:
            config_suggestion = "预警区间：适当提高黄金避险比例"
        else:
            config_suggestion = "正常区间：黄金5%-10%，白银2%-5%"

        comprehensive = {
            "综合风险等级": max_risk,
            "金银比": round(gold_silver_ratio, 1),
            "危机等级": crisis_level,
            "核心逻辑": "金银比是金融危机领先指标",
            "配置建议": config_suggestion
        }

        return gold_risk, silver_risk, comprehensive
    
    def get_brent_crude_oil(self):
        """获取布伦特原油（使用你提供的官方接口：secid=112.B00Y）"""
        cached = self._get_cached_data("brent_oil")
        if cached:
            return cached

        try:
            time.sleep(1)
            url = "https://push2.eastmoney.com/api/qt/stock/get"
            
            # 完全按照你给的参数写，一字不差
            params = {
                "cb": "jQuery35109087443218470418_1772352363496",
                "ut": "6d2ffaa6a585d612eda28417681d58fb",
                "fields": "f57,f58,f59,f152,f43,f169,f170,f60,f44,f45,f168,f50,f47,f48,f49,f46,f78,f85,f86,f169,f117,f107,f111,f116,f117,f118,f163,f171,f113,f114,f115,f161,f162,f164,f168,f172,f177,f180,f181,f292,f751,f752",
                "secid": "112.B00Y",  # 你给的真实secid ✅
                "invt": 2,
                "_": "1772352363499"
            }

            response = self.session.get(
                url, 
                params=params, 
                timeout=15, 
                verify=False
            )
            response.encoding = 'utf-8'
            raw = response.text.strip()

            # 提取 jQuery 包裹里的 JSON
            left = raw.find('({')
            right = raw.rfind('})')
            json_str = raw[left+1 : right+1]
            data = json.loads(json_str)

            if data.get("rc") != 0 or not data.get("data"):
                raise Exception("接口返回异常")

            d = data["data"]
            decimal = 10 ** int(d.get("f59", 2))  # 小数位 f59=2 → 除以100

            latest = round(d["f43"] / decimal, 2)       # 最新价
            prev_close = round(d["f60"] / decimal, 2)  # 昨收
            change_pct = round(d["f170"] / 100, 2)      # 涨跌幅%

            oil_data = {
                "布伦特原油最新价(美元/桶)": latest,
                "布伦特原油涨跌幅(%)": change_pct,
                "布伦特原油昨日收盘价": prev_close
            }

            self._save_cached_data("brent_oil", oil_data)
            return oil_data

        except Exception as e:
            print(f"❌ 获取布伦特原油失败: {e}")

        # 兜底
        return {
            "布伦特原油最新价(美元/桶)": 0.00,
            "布伦特原油涨跌幅(%)": 0.00,
            "布伦特原油昨日收盘价": 0.00
        }
    
    def _assess_oil_crisis_risk(self, oil_price, oil_change, gold_price):
        """
        【新增】石油危机风险评估（含金油比）
        标准：布伦特原油 + 波动率 + 金油比危机等级
        """
        try:
            price = float(oil_price)
            change = float(oil_change)
            gold = float(gold_price)
        except:
            return {
                "风险等级": "❓ 无法评估",
                "价格状态": "数据异常",
                "危机等级": "无法判断",
                "金油比": None,
                "金油比状态": "数据异常",
                "投资建议": "等待数据正常"
            }

        # ===================== 金油比计算 =====================
        gold_oil_ratio = gold / price if price > 0 else 0
        # ===================== 石油危机阈值 =====================
        if price >= 150:
            risk_level = "🟪 极端危机"
            status = f"油价{price:.0f}美元/桶 | 全球经济衰退风险"
            crisis_level = "🔴 极端石油危机"
            suggestion = "清仓高风险资产，持有现金+黄金"
        elif price >= 120:
            risk_level = "🔴 危险"
            status = f"油价{price:.0f}美元/桶 | 滞胀风险飙升"
            crisis_level = "⚠️ 石油危机确认"
            suggestion = "降低股票/基金仓位，回避能源依赖型行业"
        elif price >= 100:
            risk_level = "⚠️ 预警"
            status = f"油价{price:.0f}美元/桶 | 通胀压力上升"
            crisis_level = "⚠️ 危机预警"
            suggestion = "谨慎加仓，关注能源、黄金板块"
        else:
            risk_level = "✅ 正常"
            status = f"油价{price:.0f}美元/桶 | 能源市场稳定"
            crisis_level = "✅ 无石油危机"
            suggestion = "正常配置，无需避险"

        # 波动率叠加
        if abs(change) > 5:
            risk_level = "⚠️ 波动过热"
            status += f" | 单日暴涨暴跌{change:.1f}%"

        # ===================== 金油比危机等级 =====================
        if gold_oil_ratio > 50:
            go_status = "🟪 极端危机（金融危机）"
            go_suggestion = "金油比>50，极度恐慌，增持黄金避险"
        elif gold_oil_ratio > 30:
            go_status = "🟥 危险区间（危机信号）"
            go_suggestion = "金油比>30，历史危机预警区间，警惕油价补涨"
        elif gold_oil_ratio > 25:
            go_status = "⚠️ 预警区间（避险升温）"
            go_suggestion = "金油比>25，经济衰退预期增强"
        else:
            go_status = "✅ 正常区间"
            go_suggestion = "金油比正常，经济稳定"

        return {
            "风险等级": risk_level,
            "价格状态": status,
            "危机等级": crisis_level,
            "金油比": round(gold_oil_ratio, 1),
            "金油比状态": go_status,
            "投资建议": "单从油价看：" + suggestion + " | 从金油比看：" + go_suggestion
        }
    # ===================== 综合报告 =====================
    def generate_comprehensive_report(self):
        """生成包含所有数据的统一综合报告"""
        print("="*100)
        print("📈 金融市场与经济数据综合监控报告")
        print(f"📅 生成时间：{time.strftime('%Y-%m-%d %H:%M:%S')}")
        print("="*100)
        
        # 1. 批量获取所有数据
        print("\n🔍 正在获取市场数据...")
        hs300_data = self.get_hs300_change()
        sp500_data = self.get_sp500()
        us10y_data = self.get_us10y()
        cybzh_data = self.get_cybzh()
        gold_data = self.get_gold()
        silver_data = self.get_silver()
        bank_index_data = self.get_bank_index()
        oil_data = self.get_brent_crude_oil()
        pmi_data = self.get_pmi_risk_report()
        us_stock_vol_data = self.get_us_stock_weekly_monthly_data()  # 新增：美股波动数据
        oil_risk = self._assess_oil_crisis_risk(
            oil_data.get("布伦特原油最新价(美元/桶)", 0),
            oil_data.get("布伦特原油涨跌幅(%)", 0),
            gold_data.get("黄金最新价(美元/盎司)", 0)  # 新增参数
        )
        
        # 2. 打印结构化报告
        # 2.1 A股市场
        print("\n" + "-"*80)
        print("1️⃣ A股市场数据")
        print("-"*80)
        print(f"沪深300指数：{hs300_data.get('沪深300指数', '未知')}")
        print(f"沪深300涨跌幅：{hs300_data.get('沪深300涨跌幅(%)', '未知')} %")
        print(f"创业板指最新价：{cybzh_data.get('创业板指最新价', '未知')} | 涨跌幅：{cybzh_data.get('创业板指涨跌幅(%)', '未知')}")
        print(f"中证银行最新价：{bank_index_data.get('中证银行最新价', '未知')} | 涨跌幅：{bank_index_data.get('中证银行涨跌幅(%)', '未知')}")
        print(f"沪深300的2022年最低点参考值：{self.get_hs300_2022_low()} 点")
        
        # 2.2 美股与国债
        print("\n" + "-"*80)
        print("2️⃣ 美股与海外市场数据")
        print("-"*80)
        # 标普500详细数据
        print("📈 标普500：")
        print(f"   最新价：{us_stock_vol_data['标普500']['最新价']}")
        print(f"   周涨跌幅：{us_stock_vol_data['标普500']['周涨跌幅(%)']} % | 连续两周涨跌幅：{us_stock_vol_data['标普500']['连续两周涨跌幅(%)']} % | 月度涨跌幅：{us_stock_vol_data['标普500']['月度涨跌幅(%)']} %")
        print(f"   风险等级：{us_stock_vol_data['标普500']['风险等级']}")
        print(f"   波动状态：{us_stock_vol_data['标普500']['波动状态']}")
        print(f"   投资建议：{us_stock_vol_data['标普500']['投资建议']}")

        # 纳斯达克详细数据
        print("\n📈 纳斯达克：")
        print(f"   最新价：{us_stock_vol_data['纳斯达克']['最新价']}")
        print(f"   周涨跌幅：{us_stock_vol_data['纳斯达克']['周涨跌幅(%)']} % | 连续两周涨跌幅：{us_stock_vol_data['纳斯达克']['连续两周涨跌幅(%)']} % | 月度涨跌幅：{us_stock_vol_data['纳斯达克']['月度涨跌幅(%)']} %")
        print(f"   风险等级：{us_stock_vol_data['纳斯达克']['风险等级']}")
        print(f"   波动状态：{us_stock_vol_data['纳斯达克']['波动状态']}")
        print(f"   投资建议：{us_stock_vol_data['纳斯达克']['投资建议']}")

        # 综合评估
        print("\n📊 美股大盘综合评估：")
        print(f"   综合风险等级：{us_stock_vol_data['美股大盘综合评估']['综合风险等级']}")
        print(f"   核心投资建议：{us_stock_vol_data['美股大盘综合评估']['核心投资建议']}")

        # 原有国债数据
        print("\n💹 美国10年期国债：")
        print(f"   收益率：{us10y_data.get('美国10年期国债收益率', '未知')} | 涨跌幅：{us10y_data.get('国债收益率涨跌幅(%)', '未知')}")
        print(f"   风险等级：{us10y_data.get('风险等级', '未知')}")
        print(f"   状态说明：{us10y_data.get('收益率状态', '未知')}")
        print(f"   投资建议：{us10y_data.get('投资建议', '未知')}")

        # 2.3 贵金属
        print("\n" + "-"*80)
        print("3️⃣ 贵金属")
        print("-"*80)
        # print(f"黄金最新价：{gold_data.get('黄金最新价(美元/盎司)', '未知')} 美元/盎司 | 涨跌幅：{gold_data.get('黄金涨跌幅(%)', '未知')} %")
        # print(f"白银最新价：{silver_data.get('白银最新价(美元/盎司)', '未知')} 美元/盎司 | 涨跌幅：{silver_data.get('白银涨跌幅(%)', '未知')} %")
        gold_price    = gold_data.get('黄金最新价(美元/盎司)', 0)
        gold_change   = gold_data.get('黄金涨跌幅(%)', 0)
        silver_price  = silver_data.get('白银最新价(美元/盎司)', 0)
        silver_change = silver_data.get('白银涨跌幅(%)', 0)
        us10y_yield   = us10y_data.get('美国10年期国债收益率', 0)

        gold_risk, silver_risk, metal_comprehensive = self._assess_precious_metal_risk(
            gold_price, gold_change,
            silver_price, silver_change,
            us10y_yield
        )

        print(f"📈 黄金：{gold_price} 美元 | 涨跌幅：{gold_change}%")
        print(f"   风险：{gold_risk['风险等级']}")
        print(f"   状态：{gold_risk['价格状态']}")
        print(f"   建议：{gold_risk['投资建议']}")

        print(f"\n🥈 白银：{silver_price} 美元 | 涨跌幅：{silver_change}%")
        print(f"   风险：{silver_risk['风险等级']}")
        print(f"   状态：{silver_risk['价格状态']}")
        print(f"   建议：{silver_risk['投资建议']}")

        print(f"\n📊 综合危机预警：")
        print(f"   金银比：{metal_comprehensive['金银比']}")
        print(f"   危机等级：{metal_comprehensive['危机等级']}")
        print(f"   配置建议：{metal_comprehensive['配置建议']}")

        # 2.4 石油
        print("\n" + "-"*80)
        print("4️⃣ 国际原油 & 石油危机监控（含金油比）")
        print("-"*80)
        oil_price = oil_data.get("布伦特原油最新价(美元/桶)", 0)
        oil_change = oil_data.get("布伦特原油涨跌幅(%)", 0)
        print(f"🛢️ 布伦特原油：{oil_price} 美元/桶 | 涨跌幅：{oil_change}%")
        print(f"   风险等级：{oil_risk['风险等级']}")
        print(f"   价格状态：{oil_risk['价格状态']}")
        print(f"   危机等级：{oil_risk['危机等级']}")
        print(f"   金油比：{oil_risk['金油比']} | {oil_risk['金油比状态']}")
        print(f"   投资建议：{oil_risk['投资建议']}")


        # 2.4 PMI风险报告
        print("\n" + "-"*80)
        print("5️⃣ PMI指数风险评估")
        print("-"*80)
        if pmi_data.get("状态") == "成功":
            # 打印月度详情
            print("\n📊 近3个月PMI详情：")
            for detail in pmi_data["月度详情"]:
                manu_pmi = detail['制造业PMI'] if not pd.isna(detail['制造业PMI']) else "--"
                non_manu_pmi = detail['非制造业PMI'] if not pd.isna(detail['非制造业PMI']) else "--"
                print(f"   {detail['月份']}：制造业 {manu_pmi} ({detail['制造业状态']}) | 非制造业 {non_manu_pmi} ({detail['非制造业状态']}) | 提示：{detail['风险提示']}")
            
            # 打印风险评估
            print("\n⚠️ 风险评估：")
            print(f"   制造业趋势：{pmi_data['制造业风险']['趋势']} | 风险等级：{pmi_data['制造业风险']['等级']}")
            print(f"   非制造业趋势：{pmi_data['非制造业风险']['趋势']} | 风险等级：{pmi_data['非制造业风险']['等级']}")
            print(f"   整体经济风险等级：{pmi_data['整体风险等级']}")
            
            # 打印关键结论
            print("\n🎯 关键结论：")
            for i, conclusion in enumerate(pmi_data["关键结论"], 1):
                print(f"   {i}. {conclusion}")
        else:
            print(f"   ❌ PMI数据获取失败：{pmi_data.get('原因', '未知错误')}")
        
        # 3. 保存报告到文件
        report_data = {
            "生成时间": time.strftime('%Y-%m-%d %H:%M:%S'),
            "A股市场": {**hs300_data, **cybzh_data, **bank_index_data, "沪深3002022低点": self.get_hs300_2022_low()},
            "美股与国债": {**sp500_data, **us10y_data},
            "贵金属": {
                **gold_data, 
                **silver_data,
                "黄金风险评估": gold_risk,
                "白银风险评估": silver_risk,
                "贵金属综合评估": metal_comprehensive
            },
            "石油": {
                **oil_data,
                "石油风险评估": oil_risk
            },
            "PMI风险评估": pmi_data
        }
        
        with open("金融市场综合报告.json", "w", encoding="utf-8") as f:
            json.dump(report_data, f, ensure_ascii=False, indent=4)
        
        # 把每天的数据保存下来
        today_date = datetime.now().strftime("%Y%m%d")
        datalog_file_name = f"./datalog/{today_date}.json"
        with open(datalog_file_name, "w", encoding="utf-8") as f:
            json.dump(report_data, f, ensure_ascii=False, indent=4)
        
        print("\n" + "="*100)
        print("✅ 综合报告生成完成！")
        print("📁 报告已保存为：金融市场综合报告.json")
        print("="*100)
        
        return report_data
    
    # ===================== 资源释放 =====================
    def close(self):
        """统一关闭session，释放资源"""
        if hasattr(self, 'session') and self.session:
            self.session.close()
            print("✅ session已关闭，资源释放完成")
        else:
            print("⚠️ 无可用session需要关闭")

    def get_us_stock_weekly_monthly_data(self):
        """
        获取标普500/纳斯达克周度、月度波动数据（基于东方财富接口，不依赖akshare特定版本）
        :return: 包含波动幅度和风险评估的字典
        """
        cached = self._get_cached_data("us_stock_volatility")
        if cached:
            return cached

        # 定义美股指数的东方财富secid
        index_config = {
            "标普500": {"secid": "100.SPX", "name": "标普500"},
            "纳斯达克": {"secid": "100.NDX", "name": "纳斯达克"}
        }
        
        # 存储最终数据
        result_data = {}
        overall_risk_level = "✅ 正常"
        overall_suggestion = "维持正常投资配置，无需调整"

        try:
            # 预热东方财富首页
            self.session.get("https://www.eastmoney.com/", timeout=10)
            time.sleep(2)

            for index_name, config in index_config.items():
                # 获取历史K线数据（近30天，日K）
                url = "https://push2his.eastmoney.com/api/qt/stock/kline/get"
                params = {
                    "secid": config["secid"],
                    "ut": "fa5fd1943c7b386f172d6893dbfba10b",
                    "fields1": "f1,f2,f3,f4,f5,f6",
                    "fields2": "f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61",
                    "klt": "101",  # 日K
                    "fqt": "1",    # 前复权
                    "end": pd.Timestamp.now().strftime("%Y%m%d"),
                    "lmt": "30",   # 获取近30天数据
                    "_": str(int(time.time() * 1000))
                }

                response = self.session.get(url, params=params, timeout=20, verify=False)
                response.encoding = 'utf-8'
                
                # 处理响应数据
                raw_text = response.text.strip()
                json_str = raw_text[raw_text.find('({')+1 : raw_text.rfind('})')+1] if raw_text.startswith("jQuery") else raw_text
                data = json.loads(json_str)

                if data.get("rc") != 0 or not data.get("data", {}).get("klines"):
                    raise Exception(f"{index_name} K线数据为空")

                # 解析K线数据
                klines = data["data"]["klines"]
                df = pd.DataFrame([line.split(',') for line in klines], 
                                columns=["date", "open", "high", "low", "close", "volume", "amount", "change", "change_pct", "ma5", "ma10"])
                
                # 数据类型转换
                df["date"] = pd.to_datetime(df["date"])
                df["close"] = df["close"].astype(float)
                df = df.sort_values("date").reset_index(drop=True)

                # 获取最新价和历史价格
                latest_close = df.iloc[-1]["close"]
                today = pd.Timestamp.now()

                # 1. 周波动（近7天）
                week_ago = today - pd.Timedelta(days=7)
                week_data = df[df["date"] >= week_ago]
                week_start_close = week_data.iloc[0]["close"] if not week_data.empty else latest_close * 0.99
                week_change = ((latest_close - week_start_close) / week_start_close) * 100

                # 2. 连续两周波动（近14天）
                two_week_ago = today - pd.Timedelta(days=14)
                two_week_data = df[df["date"] >= two_week_ago]
                two_week_start_close = two_week_data.iloc[0]["close"] if not two_week_data.empty else latest_close * 0.98
                two_week_change = ((latest_close - two_week_start_close) / two_week_start_close) * 100

                # 3. 月度波动（近30天）
                month_ago = today - pd.Timedelta(days=30)
                month_data = df[df["date"] >= month_ago]
                month_start_close = month_data.iloc[0]["close"] if not month_data.empty else latest_close * 0.95
                month_change = ((latest_close - month_start_close) / month_start_close) * 100

                # 风险评估
                risk_info = self._assess_us_stock_risk(week_change, two_week_change, month_change)
                
                # 存储单指数数据
                result_data[index_name] = {
                    "最新价": round(latest_close, 2),
                    "周涨跌幅(%)": round(week_change, 2),
                    "连续两周涨跌幅(%)": round(two_week_change, 2),
                    "月度涨跌幅(%)": round(month_change, 2),
                    "风险等级": risk_info["风险等级"],
                    "波动状态": risk_info["波动状态"],
                    "投资建议": risk_info["投资建议"]
                }

            # 计算综合风险等级
            risk_level_map = {"✅ 正常": 0, "⚠️ 预警": 1, "🔴 危险": 2, "🟥 极端": 3, "🟡 关注": 0.5, "❓ 无法评估": -1}
            sp500_risk = result_data["标普500"]["风险等级"]
            nasdaq_risk = result_data["纳斯达克"]["风险等级"]
            
            overall_risk_level = max([sp500_risk, nasdaq_risk], key=lambda x: risk_level_map.get(x, 0))
            overall_suggestion = result_data["标普500"]["投资建议"] if risk_level_map[sp500_risk] >= risk_level_map[nasdaq_risk] else result_data["纳斯达克"]["投资建议"]

            # 组装最终结果
            final_result = {
                **result_data,
                "美股大盘综合评估": {
                    "综合风险等级": overall_risk_level,
                    "核心投资建议": overall_suggestion,
                    "数据来源": "东方财富接口（日K线数据）"
                }
            }

            self._save_cached_data("us_stock_volatility", final_result)
            return final_result

        except Exception as e:
            error_msg = f"获取美股波动数据失败: {str(e)}"
            print(error_msg)
            # 兜底值（完全脱离外部接口）
            default_result = {
                "标普500": {
                    "最新价": 5780.94,
                    "周涨跌幅(%)": 0.15,
                    "连续两周涨跌幅(%)": 0.30,
                    "月度涨跌幅(%)": 1.20,
                    "风险等级": "✅ 正常",
                    "波动状态": "使用兜底值，周波动±2%以内",
                    "投资建议": "维持正常投资配置，无需调整"
                },
                "纳斯达克": {
                    "最新价": 18000.00,
                    "周涨跌幅(%)": 0.20,
                    "连续两周涨跌幅(%)": 0.40,
                    "月度涨跌幅(%)": 1.50,
                    "风险等级": "✅ 正常",
                    "波动状态": "使用兜底值，周波动±2%以内",
                    "投资建议": "维持正常投资配置，无需调整"
                },
                "美股大盘综合评估": {
                    "综合风险等级": "✅ 正常",
                    "核心投资建议": "维持正常投资配置，无需调整",
                    "状态": "失败",
                    "原因": error_msg
                }
            }
            self._save_cached_data("us_stock_volatility", default_result)
            return default_result

# ===================== 使用示例 =====================
if __name__ == "__main__":
    # 1. 创建采集器实例（自动创建session）
    collector = FinancialDataCollector(cache_expire=300)
    
    try:
        # 2. 生成综合报告（所有方法复用同一个session）
        report = collector.generate_comprehensive_report()
        
        # 可选：单独调用某个接口
        # gold_data = collector.get_gold()
        # print("黄金数据：", gold_data)
        # us10y = collector.get_us10y()
        # print("美国10年期国债收益率(%)：", us10y)
        # us_stock = collector.get_us_stock_weekly_monthly_data()
        # print(us_stock)
        
    finally:
        # 3. 统一关闭session（必须执行，避免资源泄漏）
        collector.close()