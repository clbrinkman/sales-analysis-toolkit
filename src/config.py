"""
配置文件: 字段映射、主题色、图表参数

修改 FIELD_MAPPING 可适配不同的数据源。
"""

# ============================================================
# 字段映射: 将你的 Excel 列名映射到标准字段
# 左边是标准字段名(key), 右边是实际 Excel 列名(value)
# 如果某字段在数据中不存在, 留空字符串即可
# ============================================================

FIELD_MAPPING = {
    # 数值字段 (必填)
    'quantity': '采购数量',

    # 时间字段
    'date': '交易日期',

    # 分类维度
    'product': '产品大类',
    'sub_product': '产品细分型号',
    'org_type': '机构性质',
    'channel': '采购渠道',
    'label': '特价客户标签',

    # 地理维度
    'region': '大区',
    'province': '省份',
    'city': '城市',

    # 主体维度
    'customer': '客户全称',
    'manager': '区域经理',
    'service_provider': '服务商名称',
    'flow_channel': '流通途径',

    # 其他
    'region_type': '区域性质',
    'seq': '序号',
}


# ============================================================
# 主题配置: 看板视觉风格
# ============================================================

THEME = {
    # 色系: 暖色调, 参考 Claude/Anthropic 风格
    'primary':       '#c96442',   # 主色: 赤陶色
    'primary_light': '#e08a6e',   # 主色浅
    'secondary':     '#5b7a8c',   # 次色: 蓝灰
    'neutral':       '#8a8a82',   # 中性灰
    'warm':           '#d4a574',   # 暖黄
    'green':          '#6b8e6b',   # 绿
    'purple':         '#8c7a9e',   # 紫
    'blue':           '#6a8caf',   # 蓝

    # 文字
    'text':           '#2d2d2d',
    'text_light':     '#8a8a82',

    # 背景/边框
    'bg':             '#f5f4f0',
    'card_bg':        '#ffffff',
    'border':         '#e5e3dd',
    'axis':           '#d8d6cf',
    'split':          '#ececea',

    # 字体
    'font':           'SimSun, 宋体, Songti SC, serif',

    # 图表色板
    'palette': [
        '#c96442', '#5b7a8c', '#d4a574', '#6b8e6b',
        '#8c7a9e', '#6a8caf', '#b8a090', '#7a9e9e'
    ],
}


# ============================================================
# 分析参数
# ============================================================

ANALYSIS_CONFIG = {
    # Top/Bottom 排名数量
    'top_n': 10,
    'bottom_n': 10,

    # 梯队分析: 前 N 名为第一梯队
    'tier_cutoff': 10,

    # 不均衡检测阈值: 最大值/最小值 > 此值则报洞察
    'imbalance_ratio': 1.5,

    # 集中度风险阈值: Top5 占比 > 此值则报洞察
    'concentration_threshold': 0.20,

    # 无爆款检测: 变异系数 < 此值则报洞察
    'no_blockbuster_cv': 0.05,

    # 差异化不足阈值: 两组差距 < 此值则报洞察
    'no_diff_threshold': 0.05,

    # 策略无效阈值: 策略组差距 < 此值则报洞察
    'strategy_invalid_threshold': 0.05,

    # 梯队分化阈值: 最大/最小 > 此值则报洞察
    'tier_divergence_ratio': 1.2,
}
