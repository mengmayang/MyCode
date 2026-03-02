import os
import json
import datetime
import requests
import argparse
from bs4 import BeautifulSoup
from dotenv import load_dotenv

# -------------------------- 配置区 --------------------------
load_dotenv()
APP_ID = os.getenv("WECHAT_APP_ID")
APP_SECRET = os.getenv("WECHAT_APP_SECRET")
COVER_MEDIA_ID = os.getenv("COVER_MEDIA_ID")  # 你的封面图MediaID，建议写在.env里
# -----------------------------------------------------------

class Publisher:
    def __init__(self):
        self.access_token = self.get_access_token()
    def load_json_data(self, json_path):
        """加载并解析JSON数据"""
        with open(json_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return data
    def format_number(self, num, decimals=2):
        """格式化数字，添加千分位"""
        if isinstance(num, (int, float)):
            return f"{num:,.{decimals}f}"
        return num
    def format_change(self, change_str):
        """格式化涨跌幅，添加红绿色"""
        if isinstance(change_str, str):
            change = float(change_str.replace('%', '').strip())
        else:
            change = float(change_str)
        
        if change > 0:
            return f'<span style="color:red">+{change}%</span>'
        elif change < 0:
            return f'<span style="color:green">{change}%</span>'
        else:
            return f'{change}%'

    def generate_html_content(self, data):
        """根据模板风格生成HTML内容"""
        generate_time = data["生成时间"]
        a_share = data["A股市场"]
        us_market = data["美股与国债"]
        metals = data["贵金属"]
        pmi = data["PMI风险评估"]
        
        # 构建HTML结构，完全复刻模板的排版和样式
        html = f"""
        <!DOCTYPE html>
        <html lang="zh-CN">
        <head>
            <meta charset="UTF-8">
            <title>金融市场综合报告</title>
            <style>
                body {{ font-family: "Microsoft Yahei", sans-serif; line-height: 1.6; color: #333; }}
                .title {{ font-size: 20px; font-weight: bold; margin: 20px 0 10px 0; color: #2f4f4f; }}
                .subtitle {{ font-size: 16px; font-weight: bold; margin: 15px 0 8px 0; color: #4682b4; }}
                .time {{ color: #888; font-size: 12px; margin-bottom: 20px; }}
                table {{ width: 100%; border-collapse: collapse; margin: 10px 0; }}
                th, td {{ border: 1px solid #ddd; padding: 8px 12px; text-align: left; font-size: 14px; }}
                th {{ background-color: #f0f8ff; font-weight: bold; }}
                .risk-tag {{ display: inline-block; padding: 2px 8px; border-radius: 12px; font-size: 12px; color: white; margin-right: 5px; }}
                .risk-normal {{ background-color: #32cd32; }}
                .risk-medium {{ background-color: #ff8c00; }}
                .risk-high {{ background-color: #ff4500; }}
                .conclusion {{ background-color: #f5fafe; padding: 10px; border-left: 3px solid #4682b4; margin: 10px 0; }}
                ul {{ padding-left: 20px; }}
                li {{ margin: 5px 0; font-size: 14px; }}
            </style>
        </head>
        <body>
            <div class="time">📅 报告生成时间：{generate_time}</div>
            
            <div class="title">一、A股市场核心指数</div>
            <table>
                <tr>
                    <th>指数名称</th>
                    <th>最新价</th>
                    <th>涨跌幅</th>
                    <th>昨日收盘</th>
                </tr>
                <tr>
                    <td>沪深300指数</td>
                    <td>{self.format_number(a_share['沪深300指数'])}</td>
                    <td>{self.format_change(a_share['沪深300涨跌幅(%)'])}</td>
                    <td>-</td>
                </tr>
                <tr>
                    <td>创业板指</td>
                    <td>{self.format_number(a_share['创业板指最新价'])}</td>
                    <td>{self.format_change(a_share['创业板指涨跌幅(%)'])}</td>
                    <td>{self.format_number(a_share['创业板指昨日收盘价'])}</td>
                </tr>
                <tr>
                    <td>中证银行</td>
                    <td>{self.format_number(a_share['中证银行最新价'])}</td>
                    <td>{self.format_change(a_share['中证银行涨跌幅(%)'])}</td>
                    <td>{self.format_number(a_share['中证银行昨日收盘价'])}</td>
                </tr>
            </table>
            <p><small>注：沪深300 2022年低点为 {self.format_number(a_share['沪深3002022低点'])}。</small></p>

            <div class="title">二、美股与国债市场</div>
            <table>
                <tr>
                    <th>指标</th>
                    <th>最新值</th>
                    <th>涨跌幅</th>
                    <th>昨日值</th>
                </tr>
                <tr>
                    <td>标普500指数</td>
                    <td>{self.format_number(us_market['标普500最新价'])}</td>
                    <td>{self.format_change(us_market['标普500涨跌幅(%)'])}</td>
                    <td>{self.format_number(us_market['标普500昨日收盘价'])}</td>
                </tr>
                <tr>
                    <td>美国10年期国债收益率</td>
                    <td>{us_market['美国10年期国债收益率']}</td>
                    <td>{us_market['国债收益率涨跌幅(%)']}</td>
                    <td>{us_market['国债收益率昨日值']}</td>
                </tr>
            </table>
            <p>
                <span class="risk-tag risk-normal">{us_market['风险等级']}</span>
                <strong>市场状态：</strong>{us_market['收益率状态']}
            </p>
            <p><strong>投资建议：</strong>{us_market['投资建议']}</p>

            <div class="title">三、贵金属市场分析</div>
            <div class="subtitle">3.1 价格行情</div>
            <table>
                <tr>
                    <th>品种</th>
                    <th>最新价(美元/盎司)</th>
                    <th>涨跌幅</th>
                    <th>昨日收盘</th>
                </tr>
                <tr>
                    <td>黄金</td>
                    <td>{self.format_number(metals['黄金最新价(美元/盎司)'])}</td>
                    <td>{self.format_change(metals['黄金涨跌幅(%)'])}</td>
                    <td>{self.format_number(metals['黄金昨日收盘价(美元/盎司)'])}</td>
                </tr>
                <tr>
                    <td>白银</td>
                    <td>{self.format_number(metals['白银最新价(美元/盎司)'])}</td>
                    <td>{self.format_change(metals['白银涨跌幅(%)'])}</td>
                    <td>{self.format_number(metals['白银昨日收盘价(美元/盎司)'])}</td>
                </tr>
            </table>

            <div class="subtitle">3.2 风险评估与配置</div>
            <p><strong>黄金：</strong> {metals['黄金风险评估']['风险等级']} | {metals['黄金风险评估']['投资建议']}</p>
            <p><strong>白银：</strong> {metals['白银风险评估']['风险等级']} | {metals['白银风险评估']['价格状态']} | {metals['白银风险评估']['投资建议']}</p>
            
            <div class="conclusion">
                <strong>综合评估：</strong>{metals['贵金属综合评估']['综合风险等级']}<br>
                <strong>核心逻辑：</strong>{metals['贵金属综合评估']['核心逻辑']}<br>
                <strong>配置建议：</strong>{metals['贵金属综合评估']['配置建议']}
            </div>

            <div class="title">四、PMI风险评估</div>
            <div class="subtitle">4.1 近三月月度详情</div>
            <table>
                <tr>
                    <th>月份</th>
                    <th>制造业PMI</th>
                    <th>制造业状态</th>
                    <th>非制造业PMI</th>
                    <th>非制造业状态</th>
                    <th>风险提示</th>
                </tr>
        """
        
        # 动态生成PMI表格行
        for month in pmi["月度详情"]:
            html += f"""
                <tr>
                    <td>{month['月份']}</td>
                    <td>{month['制造业PMI']}</td>
                    <td>{month['制造业状态']}</td>
                    <td>{month['非制造业PMI']}</td>
                    <td>{month['非制造业状态']}</td>
                    <td>{month['风险提示']}</td>
                </tr>
            """
        
        # 续上HTML
        html += f"""
            </table>

            <div class="subtitle">4.2 风险趋势与结论</div>
            <p><strong>制造业风险：</strong>{pmi['制造业风险']['趋势']} | 等级：<span class="risk-tag risk-medium">{pmi['制造业风险']['等级']}</span></p>
            <p><strong>非制造业风险：</strong>{pmi['非制造业风险']['趋势']} | 等级：<span class="risk-tag risk-medium">{pmi['非制造业风险']['等级']}</span></p>
            <p><strong>整体风险等级：</strong><span class="risk-tag risk-medium">{pmi['整体风险等级']}</span></p>

            <div class="conclusion">
                <strong>关键结论：</strong>
                <ul>
        """
        
        # 动态生成关键结论
        for conclusion in pmi["关键结论"]:
            html += f"<li>{conclusion}</li>"
        
        # 结束HTML前，添加免责声明
        html += """
            <div style="margin-top: 30px; padding-top: 15px; border-top: 1px solid #ccc; color: #888; font-size: 14px;">
                <span style="color: #ff0000; font-weight: bold;">免责声明：</span>以上信息仅供参考，不构成投资建议。市场有风险，投资需谨慎。
            </div>
        </body>
        </html>
        """
        
        # 结束HTML
        html += """
                </ul>
            </div>
        </body>
        </html>
        """
        return html
    
    def generate_html_content_new(self, data):
        """根据微信公众号模板生成HTML内容（纯内联样式，可直接粘贴）"""
        generate_time = data["生成时间"]
        a_share = data["A股市场"]
        us_market = data["美股与国债"]
        metals = data["贵金属"]
        pmi = data["PMI风险评估"]
        oil = data["石油"]
        # 格式化数字（保留2位小数）
        def fmt_num(n):
            try:
                return f"{float(n):,.2f}"
            except:
                return str(n)

        # 格式化涨跌幅 + 上色（红跌绿涨）
        def fmt_change(val):
            val = str(val).replace("%", "").strip()
            try:
                fval = float(val)
                if fval < 0:
                    return f'<span style="color:#E53E3E;">{fval:.2f}%</span>'
                elif fval > 0:
                    return f'<span style="color:#38A169;">+{fval:.2f}%</span>'
                else:
                    return "0.00%"
            except:
                return str(val)

        # ===================== 公众号纯内联样式HTML =====================
        html = f'''
    <div style="font-size:14px; color:#888888; margin:0 0 14px 0;">📅 报告生成时间：{generate_time}</div>

    <div style="font-size:16px; font-weight:bold; color:#1377EB; margin:22px 0 10px 0; text-align:center;">一、A股市场核心指数</div>
    <table style="width:100%; border-collapse:collapse; background:#F8F9FA; margin:0 0 12px 0;">
    <tr>
    <th style="padding:10px; text-align:center; font-size:14px; font-weight:bold; background:#E9ECEF;">指数名称</th>
    <th style="padding:10px; text-align:center; font-size:14px; font-weight:bold; background:#E9ECEF;">最新价</th>
    <th style="padding:10px; text-align:center; font-size:14px; font-weight:bold; background:#E9ECEF;">涨跌幅</th>
    <th style="padding:10px; text-align:center; font-size:14px; font-weight:bold; background:#E9ECEF;">昨日收盘</th>
    </tr>
    <tr>
    <td style="padding:10px; text-align:center; font-size:14px;">沪深300指数</td>
    <td style="padding:10px; text-align:center; font-size:14px;">{fmt_num(a_share['沪深300指数'])}</td>
    <td style="padding:10px; text-align:center; font-size:14px;">{fmt_change(a_share['沪深300涨跌幅(%)'])}</td>
    <td style="padding:10px; text-align:center; font-size:14px;">—</td>
    </tr>
    <tr>
    <td style="padding:10px; text-align:center; font-size:14px;">创业板指</td>
    <td style="padding:10px; text-align:center; font-size:14px;">{fmt_num(a_share['创业板指最新价'])}</td>
    <td style="padding:10px; text-align:center; font-size:14px;">{fmt_change(a_share['创业板指涨跌幅(%)'])}</td>
    <td style="padding:10px; text-align:center; font-size:14px;">{fmt_num(a_share['创业板指昨日收盘价'])}</td>
    </tr>
    <tr>
    <td style="padding:10px; text-align:center; font-size:14px;">中证银行</td>
    <td style="padding:10px; text-align:center; font-size:14px;">{fmt_num(a_share['中证银行最新价'])}</td>
    <td style="padding:10px; text-align:center; font-size:14px;">{fmt_change(a_share['中证银行涨跌幅(%)'])}</td>
    <td style="padding:10px; text-align:center; font-size:14px;">{fmt_num(a_share['中证银行昨日收盘价'])}</td>
    </tr>
    </table>
    <div style="font-size:13px; color:#666666; margin:0 0 20px 0;">注：沪深300 2022年低点为 {fmt_num(a_share['沪深3002022低点'])}。</div>

    <div style="font-size:16px; font-weight:bold; color:#1377EB; margin:22px 0 10px 0; text-align:center;">二、美股与国债市场</div>
    <table style="width:100%; border-collapse:collapse; background:#F8F9FA; margin:0 0 12px 0;">
    <tr>
    <th style="padding:10px; text-align:center; font-size:14px; font-weight:bold; background:#E9ECEF;">指标</th>
    <th style="padding:10px; text-align:center; font-size:14px; font-weight:bold; background:#E9ECEF;">最新值</th>
    <th style="padding:10px; text-align:center; font-size:14px; font-weight:bold; background:#E9ECEF;">涨跌幅</th>
    <th style="padding:10px; text-align:center; font-size:14px; font-weight:bold; background:#E9ECEF;">昨日值</th>
    </tr>
    <tr>
    <td style="padding:10px; text-align:center; font-size:14px;">标普500指数</td>
    <td style="padding:10px; text-align:center; font-size:14px;">{fmt_num(us_market['标普500最新价'])}</td>
    <td style="padding:10px; text-align:center; font-size:14px;">{fmt_change(us_market['标普500涨跌幅(%)'])}</td>
    <td style="padding:10px; text-align:center; font-size:14px;">{fmt_num(us_market['标普500昨日收盘价'])}</td>
    </tr>
    <tr>
    <td style="padding:10px; text-align:center; font-size:14px;">美国10年期国债收益率</td>
    <td style="padding:10px; text-align:center; font-size:14px;">{us_market['美国10年期国债收益率']}</td>
    <td style="padding:10px; text-align:center; font-size:14px;">{fmt_change(us_market['国债收益率涨跌幅(%)'])}</td>
    <td style="padding:10px; text-align:center; font-size:14px;">{us_market['国债收益率昨日值']}</td>
    </tr>
    </table>

    <div style="margin:12px 0; font-size:15px;">
    <span style="background:#38A169; color:#fff; padding:2px 8px; border-radius:10px; font-size:12px; margin-right:6px;">{us_market['风险等级']}</span>
    <strong>市场状态：</strong>{us_market['收益率状态']}
    </div>
    <div style="margin:0 0 20px 0; font-size:15px;"><strong>投资建议：</strong>{us_market['投资建议']}</div>

    <div style="font-size:16px; font-weight:bold; color:#1377EB; margin:22px 0 10px 0; text-align:center;">三、贵金属市场分析</div>
    <div style="font-size:15px; font-weight:bold; color:#333333; margin:14px 0 8px 0;">3.1 价格行情</div>
    <table style="width:100%; border-collapse:collapse; background:#F8F9FA; margin:0 0 12px 0;">
    <tr>
    <th style="padding:10px; text-align:center; font-size:14px; font-weight:bold; background:#E9ECEF;">品种</th>
    <th style="padding:10px; text-align:center; font-size:14px; font-weight:bold; background:#E9ECEF;">最新价(美元/盎司)</th>
    <th style="padding:10px; text-align:center; font-size:14px; font-weight:bold; background:#E9ECEF;">涨跌幅</th>
    <th style="padding:10px; text-align:center; font-size:14px; font-weight:bold; background:#E9ECEF;">昨日收盘</th>
    </tr>
    <tr>
    <td style="padding:10px; text-align:center; font-size:14px;">黄金</td>
    <td style="padding:10px; text-align:center; font-size:14px;">{fmt_num(metals['黄金最新价(美元/盎司)'])}</td>
    <td style="padding:10px; text-align:center; font-size:14px;">{fmt_change(metals['黄金涨跌幅(%)'])}</td>
    <td style="padding:10px; text-align:center; font-size:14px;">{fmt_num(metals['黄金昨日收盘价(美元/盎司)'])}</td>
    </tr>
    <tr>
    <td style="padding:10px; text-align:center; font-size:14px;">白银</td>
    <td style="padding:10px; text-align:center; font-size:14px;">{fmt_num(metals['白银最新价(美元/盎司)'])}</td>
    <td style="padding:10px; text-align:center; font-size:14px;">{fmt_change(metals['白银涨跌幅(%)'])}</td>
    <td style="padding:10px; text-align:center; font-size:14px;">{fmt_num(metals['白银昨日收盘价(美元/盎司)'])}</td>
    </tr>
    </table>

    <div style="font-size:15px; font-weight:bold; color:#333333; margin:14px 0 8px 0;">3.2 风险评估与配置</div>
    <div style="font-size:15px; margin:6px 0;">黄金：{metals['黄金风险评估']['风险等级']} | {metals['黄金风险评估']['投资建议']}</div>
    <div style="font-size:15px; margin:6px 0 20px 0;">白银：{metals['白银风险评估']['风险等级']} | {metals['白银风险评估']['价格状态']} | {metals['白银风险评估']['投资建议']}</div>

    <div style="background:#F0F7FF; padding:12px 14px; border-left:4px solid #1377EB; margin:0 0 22px 0; font-size:15px;">
    <strong>综合评估：</strong>{metals['贵金属综合评估']['综合风险等级']}<br>
    <strong>核心逻辑：</strong>{metals['贵金属综合评估']['核心逻辑']}<br>
    <strong>配置建议：</strong>{metals['贵金属综合评估']['配置建议']}
    </div>

    <!-- ===================== 【新增：石油板块】 ===================== -->
    <div style="font-size:16px; font-weight:bold; color:#1377EB; margin:22px 0 10px 0; text-align:center;">四、国际原油 & 石油危机监控</div>
    <div style="font-size:15px; font-weight:bold; color:#333333; margin:14px 0 8px 0;">4.1 布伦特原油行情</div>
    <table style="width:100%; border-collapse:collapse; background:#F8F9FA; margin:0 0 12px 0;">
    <tr>
    <th style="padding:10px; text-align:center; font-size:14px; font-weight:bold; background:#E9ECEF;">品种</th>
    <th style="padding:10px; text-align:center; font-size:14px; font-weight:bold; background:#E9ECEF;">最新价(美元/桶)</th>
    <th style="padding:10px; text-align:center; font-size:14px; font-weight:bold; background:#E9ECEF;">涨跌幅</th>
    <th style="padding:10px; text-align:center; font-size:14px; font-weight:bold; background:#E9ECEF;">昨日收盘</th>
    </tr>
    <tr>
    <td style="padding:10px; text-align:center; font-size:14px;">布伦特原油</td>
    <td style="padding:10px; text-align:center; font-size:14px;">{fmt_num(oil['布伦特原油最新价(美元/桶)'])}</td>
    <td style="padding:10px; text-align:center; font-size:14px;">{fmt_change(oil['布伦特原油涨跌幅(%)'])}</td>
    <td style="padding:10px; text-align:center; font-size:14px;">{fmt_num(oil['布伦特原油昨日收盘价'])}</td>
    </tr>
    </table>

    <div style="font-size:15px; font-weight:bold; color:#333333; margin:14px 0 8px 0;">4.2 风险评估（含金油比）</div>
    <div style="margin:12px 0; font-size:15px;">
    <span style="background:#38A169; color:#fff; padding:2px 8px; border-radius:10px; font-size:12px; margin-right:6px;">{oil['石油风险评估']['风险等级']}</span>
    <strong>风险状态：</strong>{oil['石油风险评估']['价格状态']}
    </div>
    <div style="font-size:15px; margin:6px 0;">
    <strong>危机等级：</strong>{oil['石油风险评估']['危机等级']}
    </div>
    <div style="font-size:15px; margin:6px 0;">
    <strong>金油比：</strong>{oil['石油风险评估']['金油比']} | {oil['石油风险评估']['金油比状态']}
    </div>
    <div style="margin:0 0 20px 0; font-size:15px;"><strong>投资建议：</strong>{oil['石油风险评估']['投资建议']}</div>
    <!-- ===================== 【石油板块结束】 ===================== -->

    <div style="font-size:16px; font-weight:bold; color:#1377EB; margin:22px 0 10px 0; text-align:center;">五、PMI风险评估</div>
    <div style="font-size:15px; font-weight:bold; color:#333333; margin:14px 0 8px 0;">4.1 近三月月度详情</div>
    <table style="width:100%; border-collapse:collapse; background:#F8F9FA; margin:0 0 12px 0;">
    <tr>
    <th style="padding:10px; text-align:center; font-size:14px; font-weight:bold; background:#E9ECEF;">月份</th>
    <th style="padding:10px; text-align:center; font-size:14px; font-weight:bold; background:#E9ECEF;">制造业PMI</th>
    <th style="padding:10px; text-align:center; font-size:14px; font-weight:bold; background:#E9ECEF;">制造业状态</th>
    <th style="padding:10px; text-align:center; font-size:14px; font-weight:bold; background:#E9ECEF;">非制造业PMI</th>
    <th style="padding:10px; text-align:center; font-size:14px; font-weight:bold; background:#E9ECEF;">非制造业状态</th>
    <th style="padding:10px; text-align:center; font-size:14px; font-weight:bold; background:#E9ECEF;">风险提示</th>
    </tr>
    '''

        # 动态生成PMI表格
        for month in pmi["月度详情"]:
            html += f'''
    <tr>
    <td style="padding:10px; text-align:center; font-size:14px;">{month['月份']}</td>
    <td style="padding:10px; text-align:center; font-size:14px;">{month['制造业PMI']}</td>
    <td style="padding:10px; text-align:center; font-size:14px;">{month['制造业状态']}</td>
    <td style="padding:10px; text-align:center; font-size:14px;">{month['非制造业PMI']}</td>
    <td style="padding:10px; text-align:center; font-size:14px;">{month['非制造业状态']}</td>
    <td style="padding:10px; text-align:center; font-size:14px;">{month['风险提示']}</td>
    </tr>
    '''

        html += f'''
    </table>

    <div style="font-size:15px; font-weight:bold; color:#333333; margin:14px 0 8px 0;">4.2 风险趋势与结论</div>
    <div style="font-size:15px; margin:6px 0;">
    制造业风险：{pmi['制造业风险']['趋势']} | 等级：<span style="background:#FF9800; color:#fff; padding:2px 8px; border-radius:10px; font-size:12px;">{pmi['制造业风险']['等级']}</span>
    </div>
    <div style="font-size:15px; margin:6px 0;">
    非制造业风险：{pmi['非制造业风险']['趋势']} | 等级：<span style="background:#FF9800; color:#fff; padding:2px 8px; border-radius:10px; font-size:12px;">{pmi['非制造业风险']['等级']}</span>
    </div>
    <div style="font-size:15px; margin:6px 0 20px 0;">
    整体风险等级：<span style="background:#FF9800; color:#fff; padding:2px 8px; border-radius:10px; font-size:12px;">{pmi['整体风险等级']}</span>
    </div>

    <div style="background:#F0F7FF; padding:12px 14px; border-left:4px solid #1377EB; margin:0 0 22px 0; font-size:15px;">
    <strong>关键结论：</strong>
    <ul style="padding-left:20px; margin:8px 0 0 0;">
    '''
        # 动态生成结论
        for conclusion in pmi["关键结论"]:
            html += f"<li style='margin:4px 0; font-size:15px;'>{conclusion}</li>"

        # 免责声明（和你公众号完全一致）
        html += '''
    </ul>
    </div>

    <div style="margin-top:30px; padding-top:15px; border-top:1px solid #EEEEEE; color:#888888; font-size:14px;">
    <span style="color:#E53E3E; font-weight:bold;">📌免责声明：</span>以上信息仅供参考，不构成投资建议。市场有风险，投资需谨慎。
    </div>
    '''
        return html

    def get_access_token(self):
        """获取微信接口Token"""
        url = f"https://api.weixin.qq.com/cgi-bin/token?grant_type=client_credential&appid={APP_ID}&secret={APP_SECRET}"
        res = requests.get(url, timeout=10).json()
        if 'access_token' not in res:
            raise Exception(f"获取Token失败: {res}")
        return res['access_token']

    def publish_to_wechat_draft(self, token, title, html_content):
        """发布到微信草稿箱（修复乱码版）"""
        url = f"https://api.weixin.qq.com/cgi-bin/draft/add?access_token={token}"
        
        data = {
            "articles": [
                {
                    "title": title,
                    "thumb_media_id": COVER_MEDIA_ID,
                    "author": "金融数据分析师",
                    "digest": "每日金融市场全景扫描，涵盖A股、美股、贵金属及PMI经济数据，为您的投资决策提供数据支持。",
                    "show_cover_pic": 1,
                    "content": html_content,
                    "content_source_url": "",
                    "need_open_comment": 1,
                    "only_fans_can_comment": 0
                }
            ]
        }

        # 核心：手动序列化，关闭ASCII转义，强制UTF-8编码
        headers = {'Content-Type': 'application/json; charset=utf-8'}
        json_str = json.dumps(data, ensure_ascii=False, separators=(',', ':'))
        response = requests.post(
            url,
            data=json_str.encode('utf-8'),
            headers=headers,
            timeout=15
        )
        result = response.json()
        
        if 'media_id' in result:
            return result['media_id']
        else:
            raise Exception(f"发布草稿失败: {result}")

    def push(self, json_path):
        # 1. 加载数据
        print(f"📥 正在加载数据: {json_path}")
        data = self.load_json_data(json_path)
        
        # 2. 生成HTML
        print("✍️ 正在生成文章内容...")
        html_content = self.generate_html_content_new(data)
        
        # 3. 生成标题
        today = datetime.date.today()
        article_title = f"{today.strftime('%Y年%m月%d日')} 金融市场综合报告"
        
        # 4. 获取Token
        print("🔑 正在获取公众号Token...")
        token = self.access_token
        
        # 5. 发布草稿
        print("🚀 正在发布到公众号草稿箱...")
        media_id = self.publish_to_wechat_draft(token, article_title, html_content)
        
        print(f"\n✅ 发布成功！")
        print(f"📄 文章标题: {article_title}")
        print(f"🆔 草稿MediaID: {media_id}")
        print(f"💡 请前往公众号后台「草稿箱」查看并发布。")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='发布金融报告到公众号草稿箱')
    parser.add_argument('json_path', type=str, help='JSON数据文件路径 (如：金融市场综合报告.json)')
    args = parser.parse_args()
    publisher = Publisher()
    publisher.push(args.json_path)