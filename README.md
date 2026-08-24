# 口腔耗材采购经营分析工具包

## 简介

本工具包提供一套完整的销售数据分析方法论与代码实现，可对任意结构的采购/销售明细数据进行分析、洞察提炼和可视化看板生成。

适用于：销售总监、区域经理、数据分析师等角色，快速从采购明细数据中获得经营决策支持。

## 目录结构

```
sales-analysis-toolkit/
  README.md                    -- 本文件, 工具包使用说明
  docs/
    methodology.md             -- 分析方法论, 完整的分析流程与思路
  src/
    config.py                  -- 配置文件: 字段映射、颜色、图表参数
    data_analyzer.py           -- 数据分析模块: 统计、排名、交叉分析
    dashboard_generator.py     -- 看板生成模块: HTML 可视化看板
    run_all.py                 -- 一键执行入口: 分析 -> 看板
  output/                      -- 运行后自动生成
    analysis_report.json       -- 结构化分析结果
    dashboard.html             -- 可视化看板
  requirements.txt             -- Python 依赖
```

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 准备数据

将你的采购/销售明细 Excel 文件准备好。数据需为单行表头的表格格式，至少包含以下类型的字段：

- 时间字段（如：交易日期）
- 分类字段（如：产品大类、机构性质、采购渠道）
- 数值字段（如：采购数量）
- 地理字段（如：省份、城市、大区）
- 人员字段（如：区域经理）

### 3. 配置字段映射

编辑 `src/config.py`，将你的 Excel 列名映射到标准字段：

```python
FIELD_MAPPING = {
    'date': '交易日期',        # 时间字段
    'quantity': '采购数量',    # 数值字段
    'product': '产品大类',     # 产品分类
    'region': '大区',         # 大区
    'province': '省份',       # 省份
    'customer': '客户全称',   # 客户
    'channel': '采购渠道',    # 渠道
    'manager': '区域经理',   # 人员
    ...
}
```

### 4. 一键执行

```bash
cd sales-analysis-toolkit
python src/run_all.py --input path/to/your_data.xlsx
```

执行完成后：
- `output/analysis_report.json` -- 结构化分析结果
- `output/dashboard.html` -- 可视化看板（浏览器直接打开）

## 自定义扩展

### 添加新的分析维度

在 `src/data_analyzer.py` 的 `analyze` 方法中添加：

```python
# 示例: 新增"城市维度"分析
if 'city' in self.fields:
    result['city_rank'] = self._rank_by_field('city')
```

### 添加新的图表

在 `src/dashboard_generator.py` 的 `generate` 方法中添加：

```python
# 示例: 新增城市排名柱状图
charts.append(self._render_bar_chart(
    title='城市采购量排名',
    data=result.get('city_rank', []),
    dom_id='chart-city'
))
```

### 修改看板风格

编辑 `src/config.py` 中的 `THEME` 配置：

```python
THEME = {
    'primary': '#c96442',    # 主色
    'bg': '#f5f4f0',         # 背景色
    'font': 'SimSun',        # 字体
    ...
}
```

## 输出说明

### analysis_report.json

结构化的分析结果, 包含:

- 总体统计: 总量、订单数、时间范围、去重计数
- 排名分析: 各维度 Top/Bottom 排名
- 趋势分析: 月度走势
- 交叉分析: 多维度交叉透视
- 洞察建议: 自动生成的商业建议

### dashboard.html

交互式可视化看板, 包含:

- KPI 指标卡
- 商业洞察建议卡片（按优先级排序）
- 多维度图表（ECharts 交互式图表）
- 热力矩阵

## 技术栈

- Python 3.8+
- openpyxl (Excel 读取)
- ECharts 5.4 (前端图表, CDN 加载, 无需安装)

## 注意事项

- 数据文件需为 .xlsx 格式
- 字段映射需在 config.py 中配置
- 看板依赖 ECharts CDN, 首次打开需联网
- 分析结果为只读, 不修改原始数据
