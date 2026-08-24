"""
数据分析模块

职责:
    1. 读取 Excel 数据
    2. 执行多维度统计 (排名、趋势、交叉分析)
    3. 基于规则自动发现商业洞察
    4. 输出结构化分析报告 (JSON)

方法论参见: docs/methodology.md
"""

import json
from collections import defaultdict
from datetime import datetime
from typing import Any

import openpyxl

try:
    from config import FIELD_MAPPING, ANALYSIS_CONFIG, THEME
except ImportError:
    from .config import FIELD_MAPPING, ANALYSIS_CONFIG, THEME


class DataAnalyzer:
    """采购/销售明细数据分析器"""

    def __init__(self, file_path: str, field_mapping: dict = None):
        """
        Args:
            file_path: Excel 文件路径
            field_mapping: 字段映射, 默认使用 config.py 中的配置
        """
        self.file_path = file_path
        self.fields = field_mapping or FIELD_MAPPING
        self.config = ANALYSIS_CONFIG
        self.records: list[dict] = []
        self.headers: list[str] = []

    # =====================
    # 数据读取
    # =====================

    def load_data(self) -> None:
        """读取 Excel 数据, 转为 dict 列表"""
        wb = openpyxl.load_workbook(self.file_path, read_only=True, data_only=True)
        ws = wb[wb.sheetnames[0]]
        rows = list(ws.iter_rows(values_only=True))
        wb.close()

        self.headers = [str(h) if h is not None else '' for h in rows[0]]
        for row in rows[1:]:
            rec = {}
            for i, h in enumerate(self.headers):
                rec[h] = row[i] if i < len(row) else None
            self.records.append(rec)

        print(f"[数据加载] {len(self.records)} 条记录, {len(self.headers)} 个字段")

    def _get(self, rec: dict, field_key: str) -> Any:
        """按标准字段名获取实际值"""
        col_name = self.fields.get(field_key, '')
        return rec.get(col_name)

    def _to_qty(self, val: Any) -> float:
        """安全转为数值"""
        if val is None:
            return 0
        try:
            return float(val)
        except (ValueError, TypeError):
            return 0

    # =====================
    # 总体统计
    # =====================

    def _calc_overall(self) -> dict:
        """计算总体统计指标"""
        qty_field = self.fields.get('quantity', '')
        total_qty = sum(self._to_qty(r.get(qty_field)) for r in self.records)
        total_orders = len(self.records)

        date_field = self.fields.get('date', '')
        dates = [str(r.get(date_field)) for r in self.records if r.get(date_field)]
        date_range = f"{min(dates)} ~ {max(dates)}" if dates else ''

        # 去重计数
        distinct_counts = {}
        for key, col in self.fields.items():
            if col and key not in ('quantity', 'date', 'seq'):
                vals = set(str(r.get(col)) for r in self.records if r.get(col))
                distinct_counts[key] = len(vals)

        return {
            'total_quantity': total_qty,
            'total_orders': total_orders,
            'date_range': date_range,
            'distinct_counts': distinct_counts,
        }

    # =====================
    # 排名分析
    # =====================

    def _rank_by_field(self, field_key: str, top_n: int = None, bottom_n: int = None) -> dict:
        """按指定字段排名"""
        col = self.fields.get(field_key, '')
        if not col:
            return {}

        qty_col = self.fields.get('quantity', '')
        qty_map = defaultdict(float)
        count_map = defaultdict(int)
        for r in self.records:
            cat = r.get(col)
            if cat is None:
                continue
            q = self._to_qty(r.get(qty_col))
            qty_map[str(cat)] += q
            count_map[str(cat)] += 1

        ranked = sorted(qty_map.items(), key=lambda x: -x[1])
        top = top_n or self.config['top_n']
        bottom = bottom_n or self.config['bottom_n']

        return {
            'rank': ranked,
            'top_n': ranked[:top],
            'bottom_n': ranked[-bottom:] if len(ranked) > bottom else [],
            'total_categories': len(ranked),
        }

    # =====================
    # 月度趋势
    # =====================

    def _monthly_trend(self) -> list:
        """按月汇总趋势"""
        date_col = self.fields.get('date', '')
        qty_col = self.fields.get('quantity', '')
        if not date_col or not qty_col:
            return []

        monthly = defaultdict(float)
        for r in self.records:
            d = str(r.get(date_col))[:7]  # YYYY-MM
            monthly[d] += self._to_qty(r.get(qty_col))

        return sorted(monthly.items())

    # =====================
    # 交叉分析
    # =====================

    def _cross_analysis(self, row_field: str, col_field: str) -> dict:
        """二维交叉透视"""
        row_col = self.fields.get(row_field, '')
        col_col = self.fields.get(col_field, '')
        qty_col = self.fields.get('quantity', '')
        if not row_col or not col_col:
            return {}

        matrix = defaultdict(lambda: defaultdict(float))
        for r in self.records:
            rv = str(r.get(row_col)) if r.get(row_col) else 'N/A'
            cv = str(r.get(col_col)) if r.get(col_col) else 'N/A'
            matrix[rv][cv] += self._to_qty(r.get(qty_col))

        return {k: dict(v) for k, v in matrix.items()}

    # =====================
    # 洞察提炼
    # =====================

    def _generate_insights(self, data: dict) -> list:
        """基于规则自动发现商业洞察"""

        insights = []
        cfg = self.config

        # 规则1: 区域不均衡
        if 'region' in data and data['region']['rank']:
            rank = data['region']['rank']
            if len(rank) >= 2:
                ratio = rank[0][1] / rank[-1][1] if rank[-1][1] > 0 else 0
                if ratio > cfg['imbalance_ratio']:
                    insights.append({
                        'priority': 'high',
                        'title': f"{self._field_label('region')}发展不均衡, 最高与最低差距 {ratio:.1f} 倍",
                        'description': (
                            f"{rank[0][0]} 以 {rank[0][1]:,.0f} 领先, "
                            f"{rank[-1][0]} 仅 {rank[-1][1]:,.0f}。"
                            f"需对低产出区域制定提升计划。"
                        ),
                        'action': (
                            f"对 {rank[-1][0]} 等低产出区域制定专项拓展计划; "
                            f"保持 {rank[0][0]} 核心市场优势。"
                        ),
                    })

        # 规则2: 客户集中度
        if 'customer' in data and data['customer']['rank']:
            rank = data['customer']['rank']
            top5_sum = sum(v for _, v in rank[:5])
            total = sum(v for _, v in rank)
            top5_pct = top5_sum / total if total > 0 else 0
            customer_count = len(rank)
            if top5_pct > cfg['concentration_threshold'] or customer_count < 50:
                insights.append({
                    'priority': 'high',
                    'title': f"头部客户集中度风险, Top5 占比 {top5_pct:.1%}",
                    'description': (
                        f"Top5 客户贡献 {top5_sum:,.0f}, 占总量 {top5_pct:.1%}。"
                        f"客户总数 {customer_count} 家。"
                    ),
                    'action': (
                        "建立头部客户专属维护机制; "
                        f"加速新客户开拓, 降低单一客户依赖。"
                    ),
                })

        # 规则3: 无爆款
        if 'product' in data and data['product']['rank']:
            rank = data['product']['rank']
            vals = [v for _, v in rank]
            mean_val = sum(vals) / len(vals) if vals else 0
            cv = (sum((v - mean_val) ** 2 for v in vals) / len(vals)) ** 0.5 / mean_val if mean_val > 0 else 0
            if cv < cfg['no_blockbuster_cv']:
                insights.append({
                    'priority': 'high',
                    'title': f"产品线过于均衡, 缺乏爆款 (变异系数 {cv:.3f})",
                    'description': (
                        f"各品类采购量分布均匀 (CV={cv:.3f}), "
                        f"无拳头品类。"
                    ),
                    'action': "确立战略品类集中资源推广; 排查低增长品类原因。"
                })

        # 规则4: 渠道差异化不足
        if 'channel' in data and data['channel']['rank']:
            rank = data['channel']['rank']
            if len(rank) == 2:
                total = sum(v for _, v in rank)
                pct_diff = abs(rank[0][1] - rank[1][1]) / total if total > 0 else 0
                if pct_diff < cfg['no_diff_threshold']:
                    insights.append({
                        'priority': 'mid',
                        'title': f"渠道差异化不足, 差距仅 {pct_diff:.1%}",
                        'description': f"两个渠道占比几乎持平, 可能存在内部竞争。",
                        'action': "建立渠道分工机制, 避免同质化内耗。"
                    })

        # 规则5: 特价策略无效
        if 'label' in data and data['label']['rank']:
            rank = data['label']['rank']
            if len(rank) >= 2:
                total = sum(v for _, v in rank)
                max_pct = max(v for _, v in rank) / total if total > 0 else 0
                min_pct = min(v for _, v in rank) / total if total > 0 else 0
                if max_pct - min_pct < cfg['strategy_invalid_threshold']:
                    insights.append({
                        'priority': 'mid',
                        'title': f"特价策略效果不显著, 各标签差距 < {cfg['strategy_invalid_threshold']:.0%}",
                        'description': f"各标签采购量差距不足 {(max_pct-min_pct):.1%}。",
                        'action': "重新评估特价门槛和力度, 设计阶梯升级机制。"
                    })

        # 规则6: 团队梯队分化
        if 'manager' in data and data['manager']['rank']:
            rank = data['manager']['rank']
            if len(rank) >= 2 and rank[-1][1] > 0:
                ratio = rank[0][1] / rank[-1][1]
                if ratio > cfg['tier_divergence_ratio']:
                    insights.append({
                        'priority': 'mid',
                        'title': f"团队业绩梯队分化, 最高/最低差距 {ratio:.1%}",
                        'description': (
                            f"{rank[0][0]} ({rank[0][1]:,.0f}) 领先, "
                            f"{rank[-1][0]} ({rank[-1][1]:,.0f}) 垫底。"
                        ),
                        'action': (
                            f"对末位经理进行区域诊断和赋能; "
                            "复制头部经验形成 SOP。"
                        ),
                    })

        # 规则7: 季节性
        if len(data.get('monthly_trend', [])) >= 12:
            trend = data['monthly_trend']
            # 检测连续两年同月低谷
            months = [t[0][-2:] for t in trend]
            vals = {t[0]: t[1] for t in trend}
            avg_val = sum(vals.values()) / len(vals) if vals else 0
            low_months = [m for m, v in vals.items() if v < avg_val * 0.9]

            # 同月出现 2 次
            from collections import Counter
            month_counter = Counter(m[-2:] for m in low_months)
            recurring = [m for m, c in month_counter.items() if c >= 2]

            if recurring:
                month_names = ', '.join(recurring)
                insights.append({
                    'priority': 'low',
                    'title': f"存在季节性规律, {month_names}月连续出现低谷",
                    'description': f"低谷月份低于均值 10% 以上, 连续出现。",
                    'action': "低谷前月提前备货促销, 旺季加大投放。"
                })

        # 按优先级排序
        priority_order = {'high': 0, 'mid': 1, 'low': 2}
        insights.sort(key=lambda x: priority_order.get(x['priority'], 3))

        return insights

    def _field_label(self, field_key: str) -> str:
        """获取字段的中文名称"""
        labels = {
            'region': '区域', 'customer': '客户', 'product': '产品',
            'manager': '团队', 'channel': '渠道',
        }
        return labels.get(field_key, field_key)

    # =====================
    # 主入口
    # =====================

    def analyze(self) -> dict:
        """执行完整分析流程, 返回结构化结果"""
        if not self.records:
            self.load_data()

        print("[分析] 开始多维度统计...")

        result = {}
        result['overall'] = self._calc_overall()

        # 排名分析: 所有分类维度
        rank_fields = [
            'product', 'sub_product', 'org_type', 'channel', 'label',
            'region', 'province', 'city',
            'customer', 'manager', 'service_provider', 'flow_channel',
        ]
        for f in rank_fields:
            if self.fields.get(f):
                result[f] = self._rank_by_field(f)

        # 趋势分析
        result['monthly_trend'] = self._monthly_trend()

        # 交叉分析
        result['cross_region_product'] = self._cross_analysis('region', 'product')
        result['cross_channel_product'] = self._cross_analysis('channel', 'product')

        # 洞察提炼
        print("[分析] 提炼商业洞察...")
        result['insights'] = self._generate_insights(result)

        print(f"[分析] 完成: {len(result['insights'])} 条洞察")
        return result

    def save_report(self, result: dict, output_path: str) -> None:
        """保存分析报告为 JSON"""
        def serialize(obj):
            if isinstance(obj, defaultdict):
                return dict(obj)
            if isinstance(obj, set):
                return list(obj)
            return obj

        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(result, f, ensure_ascii=False, indent=2, default=serialize)
        print(f"[输出] 分析报告已保存: {output_path}")
