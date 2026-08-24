"""
看板生成模块

职责:
    1. 读取分析结果 (JSON)
    2. 生成结构化 HTML 看板 (ECharts 可视化)
    3. 输出自包含 HTML 文件

设计原则:
    - 层次分明: 总览 -> 洞察 -> 明细
    - 结论先行: 商业建议在前, 数据图表在后
    - 宋体风格, 暖色调, 无 emoji
    - 交互式图表 (ECharts)
"""

import json
from typing import Any

try:
    from config import THEME, FIELD_MAPPING, ANALYSIS_CONFIG
except ImportError:
    from .config import THEME, FIELD_MAPPING, ANALYSIS_CONFIG


class DashboardGenerator:
    """从分析结果生成 HTML 可视化看板"""

    def __init__(self):
        self.theme = THEME
        self.config = ANALYSIS_CONFIG

    # ============================================================
    # CSS
    # ============================================================

    def _css(self) -> str:
        t = self.theme
        return """
  * { margin: 0; padding: 0; box-sizing: border-box; }
  body {
    font-family: __FONT__;
    background: __BG__;
    color: __TEXT__;
    line-height: 1.8;
  }
  .container { max-width: 1400px; margin: 0 auto; padding: 40px 32px; }

  .header {
    border-bottom: 1px solid __AXIS__;
    padding-bottom: 28px;
    margin-bottom: 40px;
  }
  .header h1 { font-size: 28px; font-weight: bold; letter-spacing: 2px; color: __TEXT__; }
  .header .subtitle { font-size: 14px; color: __TEXT_LIGHT__; margin-top: 8px; letter-spacing: 1px; }
  .header .meta-line { display: flex; gap: 32px; margin-top: 16px; font-size: 13px; color: __TEXT_LIGHT__; }

  .section { margin-bottom: 48px; }
  .section-title {
    font-size: 20px; font-weight: bold; color: __TEXT__;
    border-left: 4px solid __PRIMARY__;
    padding-left: 14px; margin-bottom: 24px; letter-spacing: 1px;
  }
  .section-subtitle {
    font-size: 14px; color: __TEXT_LIGHT__;
    margin-bottom: 20px; margin-top: -16px; padding-left: 18px;
  }

  .kpi-row { display: flex; gap: 20px; margin-bottom: 12px; flex-wrap: wrap; }
  .kpi-card {
    flex: 1; min-width: 200px;
    background: __CARD_BG__;
    border: 1px solid __BORDER__;
    border-radius: 4px; padding: 24px 20px; text-align: center;
  }
  .kpi-card .label { font-size: 13px; color: __TEXT_LIGHT__; margin-bottom: 8px; letter-spacing: 1px; }
  .kpi-card .value { font-size: 28px; font-weight: bold; color: __PRIMARY__; }
  .kpi-card .unit { font-size: 14px; color: __TEXT_LIGHT__; margin-left: 4px; }

  .insight-list { display: flex; flex-direction: column; gap: 16px; }
  .insight-card {
    background: __CARD_BG__;
    border: 1px solid __BORDER__;
    border-radius: 4px; padding: 24px 28px; display: flex; gap: 24px;
  }
  .insight-card .insight-num {
    flex-shrink: 0; width: 36px; height: 36px; border-radius: 50%;
    background: __PRIMARY__; color: #fff; font-size: 16px; font-weight: bold;
    display: flex; align-items: center; justify-content: center; font-family: Georgia, serif;
  }
  .insight-card .insight-body { flex: 1; }
  .insight-card .insight-title { font-size: 16px; font-weight: bold; color: __TEXT__; margin-bottom: 6px; }
  .insight-card .insight-tag {
    display: inline-block; font-size: 12px; padding: 2px 10px; border-radius: 2px; margin-left: 10px;
  }
  .tag-high { background: #fdebe6; color: __PRIMARY__; }
  .tag-mid  { background: #fdf6e8; color: #b8860b; }
  .tag-low  { background: #edf3ed; color: #4a7c59; }
  .insight-card .insight-desc { font-size: 14px; color: #5a5a52; margin-bottom: 10px; }
  .insight-card .insight-action {
    font-size: 13px; color: __TEXT__;
    background: __BG__; border-left: 3px solid __PRIMARY__;
    padding: 10px 14px; border-radius: 0 2px 2px 0;
  }
  .insight-card .insight-action strong { color: __PRIMARY__; }

  .chart-grid { display: grid; gap: 20px; }
  .chart-grid.cols-2 { grid-template-columns: 1fr 1fr; }
  .chart-grid.cols-3 { grid-template-columns: 1fr 1fr 1fr; }
  .chart-card {
    background: __CARD_BG__;
    border: 1px solid __BORDER__;
    border-radius: 4px; padding: 20px 24px;
  }
  .chart-card .chart-title { font-size: 15px; font-weight: bold; color: __TEXT__; margin-bottom: 4px; }
  .chart-card .chart-desc { font-size: 12px; color: __TEXT_LIGHT__; margin-bottom: 12px; }
  .chart-card .chart-body { width: 100%; height: 340px; }
  .chart-card .chart-body.tall { height: 420px; }
  .chart-card .chart-body.short { height: 280px; }

  .divider { border: none; border-top: 1px solid __AXIS__; margin: 48px 0; }
  .footer {
    text-align: center; font-size: 12px; color: #aaa9a2;
    padding: 32px 0; border-top: 1px solid __AXIS__; margin-top: 48px;
  }

  @media (max-width: 900px) {
    .chart-grid.cols-2, .chart-grid.cols-3 { grid-template-columns: 1fr; }
    .kpi-row { flex-direction: column; }
  }
""".replace('__FONT__', t['font']).replace('__BG__', t['bg']).replace('__TEXT__', t['text']) \
 .replace('__TEXT_LIGHT__', t['text_light']).replace('__PRIMARY__', t['primary']) \
 .replace('__CARD_BG__', t['card_bg']).replace('__BORDER__', t['border']) \
 .replace('__AXIS__', t['axis'])

    # ============================================================
    # HTML 结构生成
    # ============================================================

    def _render_header(self, data: dict) -> str:
        overall = data.get('overall', {})
        dc = overall.get('distinct_counts', {})
        meta_parts = []
        if overall.get('date_range'):
            meta_parts.append("<span>数据周期: {}</span>".format(overall['date_range']))
        meta_parts.append("<span>数据量: {:,} 条记录</span>".format(overall.get('total_orders', 0)))
        meta_parts.append("<span>覆盖: {} 省 / {} 大区 / {} 客户 / {} 位经理</span>".format(
            dc.get('province', 0), dc.get('region', 0), dc.get('customer', 0), dc.get('manager', 0)))

        return """
  <div class="header">
    <h1>采购经营分析看板</h1>
    <div class="subtitle">决策支持 / 基于采购明细数据全量分析</div>
    <div class="meta-line">
      __META__
    </div>
  </div>
""".replace('__META__', '\n      '.join(meta_parts))

    def _render_kpi(self, data: dict) -> str:
        overall = data.get('overall', {})
        dc = overall.get('distinct_counts', {})
        kpis = [
            ("总采购量", "{:,.0f}".format(overall.get('total_quantity', 0)), "件"),
            ("总订单数", "{:,}".format(overall.get('total_orders', 0)), "笔"),
            ("客户数", str(dc.get('customer', 0)), "家"),
            ("覆盖省份", str(dc.get('province', 0)), "个"),
            ("区域经理", str(dc.get('manager', 0)), "人"),
            ("产品大类", str(dc.get('product', 0)), "类"),
        ]
        cards = []
        for label, value, unit in kpis:
            cards.append("""
      <div class="kpi-card">
        <div class="label">__LABEL__</div>
        <div class="value">__VALUE__<span class="unit">__UNIT__</span></div>
      </div>""".replace('__LABEL__', label).replace('__VALUE__', value).replace('__UNIT__', unit))
        return """
  <div class="kpi-row">
    __CARDS__
  </div>
""".replace('__CARDS__', '\n'.join(cards))

    def _render_insights(self, insights: list) -> str:
        if not insights:
            return "<div class='section-subtitle'>暂无自动发现的洞察</div>"

        tag_map = {'high': 'tag-high', 'mid': 'tag-mid', 'low': 'tag-low'}
        tag_label = {'high': '高优先级', 'mid': '中优先级', 'low': '关注级'}

        cards = []
        for i, ins in enumerate(insights, 1):
            tag_cls = tag_map.get(ins['priority'], 'tag-mid')
            tag_text = tag_label.get(ins['priority'], '')
            card = """
      <div class="insight-card">
        <div class="insight-num">__NUM__</div>
        <div class="insight-body">
          <div class="insight-title">__TITLE__<span class="insight-tag __TAG_CLS__">__TAG_TEXT__</span></div>
          <div class="insight-desc">__DESC__</div>
          <div class="insight-action"><strong>行动:</strong> __ACTION__</div>
        </div>
      </div>"""
            card = card.replace('__NUM__', str(i)).replace('__TITLE__', ins['title']) \
                       .replace('__TAG_CLS__', tag_cls).replace('__TAG_TEXT__', tag_text) \
                       .replace('__DESC__', ins['description']).replace('__ACTION__', ins['action'])
            cards.append(card)

        return """
  <div class="insight-list">
    __CARDS__
  </div>
""".replace('__CARDS__', '\n'.join(cards))

    def _render_chart_card(self, title: str, desc: str, dom_id: str, height: str = '') -> str:
        h_cls = ' ' + height if height else ''
        return """
      <div class="chart-card">
        <div class="chart-title">__TITLE__</div>
        <div class="chart-desc">__DESC__</div>
        <div class="chart-body__H_CLS__" id="__DOM_ID__"></div>
      </div>""".replace('__TITLE__', title).replace('__DESC__', desc) \
               .replace('__H_CLS__', h_cls).replace('__DOM_ID__', dom_id)

    def _render_data_section(self, data: dict) -> str:
        """渲染所有数据明细图表的 HTML 容器"""
        sections = []

        if data.get('monthly_trend'):
            sections.append(("3.1 采购趋势", "cols-1", [
                self._render_chart_card("月度采购量走势", "按月汇总, 标注峰值与低谷", "chart-trend", "tall"),
            ]))

        product_charts = []
        if 'product' in data:
            product_charts.append(self._render_chart_card("产品大类采购量排名", "按采购量降序排列", "chart-product-bar"))
            product_charts.append(self._render_chart_card("产品大类占比", "各类占比分布", "chart-product-pie"))
        if 'sub_product' in data:
            product_charts.append(self._render_chart_card("细分型号 Top 10", "头部产品识别", "chart-subproduct-top"))
            product_charts.append(self._render_chart_card("细分型号 Bottom 10", "尾部产品识别", "chart-subproduct-bottom"))
        if product_charts:
            sections.append(("3.2 产品维度", "cols-2", product_charts))

        region_charts = []
        if 'region' in data:
            region_charts.append(self._render_chart_card("大区采购量排名", "区域贡献度对比", "chart-region-bar"))
        if 'province' in data:
            region_charts.append(self._render_chart_card("省份采购量 Top 10 & Bottom 10", "省份层面分布", "chart-province"))
        if region_charts:
            sections.append(("3.3 区域维度", "cols-2", region_charts))

        customer_charts = []
        if 'customer' in data:
            customer_charts.append(self._render_chart_card("客户采购量 Top 10", "头部客户识别", "chart-customer-top"))
        if 'org_type' in data:
            customer_charts.append(self._render_chart_card("机构性质分布", "各类型机构贡献", "chart-org"))
        if customer_charts:
            sections.append(("3.4 客户维度", "cols-2", customer_charts))

        channel_charts = []
        if 'channel' in data:
            channel_charts.append(self._render_chart_card("渠道总量对比", "线上 vs 线下", "chart-channel-pie", "short"))
        if data.get('cross_channel_product'):
            channel_charts.append(self._render_chart_card("渠道 x 产品大类交叉", "各品类渠道分布", "chart-channel-product"))
        if channel_charts:
            sections.append(("3.5 渠道维度", "cols-2", channel_charts))

        if 'manager' in data:
            sections.append(("3.6 团队维度", "cols-1", [
                self._render_chart_card("区域经理采购量排名", "人员绩效对比", "chart-manager"),
            ]))

        pricing_charts = []
        if 'label' in data:
            pricing_charts.append(self._render_chart_card("特价标签采购量对比", "策略效果评估", "chart-label", "short"))
        if 'service_provider' in data:
            pricing_charts.append(self._render_chart_card("服务商采购量 Top 10", "供应链排名", "chart-sp"))
        if pricing_charts:
            sections.append(("3.7 特价与服务商", "cols-2", pricing_charts))

        if data.get('cross_region_product'):
            sections.append(("3.8 交叉分析", "cols-1", [
                self._render_chart_card("大区 x 产品大类 热力矩阵", "区域产品偏好", "chart-heatmap", "tall"),
            ]))

        if 'flow_channel' in data:
            sections.append(("3.9 流通途径", "cols-1", [
                self._render_chart_card("流通途径采购量排名", "流通商对比", "chart-flow"),
            ]))

        parts = []
        for title, cols, charts in sections:
            parts.append("""
    <div class="section">
      <div class="section-title" style="font-size:16px; border-left-color:__NEUTRAL__;">__TITLE__</div>
      <div class="chart-grid __COLS__">
        __CHARTS__
      </div>
    </div>""".replace('__NEUTRAL__', self.theme['neutral'])
     .replace('__TITLE__', title)
     .replace('__COLS__', cols)
     .replace('__CHARTS__', '\n'.join(charts)))

        return '\n'.join(parts)

    # ============================================================
    # ECharts JavaScript (使用模板替换避免 f-string 大括号问题)
    # ============================================================

    def _js(self, data: dict) -> str:
        t = self.theme

        # JS 模板中使用 __PLACEHOLDER__ 占位, 最后统一替换
        js_parts = []

        # 基础配置
        js_parts.append("""
var C = {
  primary: '__PRIMARY__', primaryLight: '__PRIMARY_LIGHT__',
  secondary: '__SECONDARY__', neutral: '__NEUTRAL__', warm: '__WARM__',
  text: '__TEXT__', textLight: '__TEXT_LIGHT__', axis: '__AXIS__', split: '__SPLIT__',
  palette: __PALETTE__
};

function baseChart() {
  return {
    textStyle: { fontFamily: '__FONT__', color: C.text, fontSize: 12 },
    grid: { left: '3%', right: '4%', bottom: '3%', top: '12%', containLabel: true },
    tooltip: { trigger: 'axis', backgroundColor: '#fff', borderColor: C.axis, textStyle: { color: C.text, fontFamily: '__FONT__' } }
  };
}
""".replace('__PRIMARY__', t['primary']).replace('__PRIMARY_LIGHT__', t['primary_light'])
 .replace('__SECONDARY__', t['secondary']).replace('__NEUTRAL__', t['neutral'])
 .replace('__WARM__', t['warm']).replace('__TEXT__', t['text'])
 .replace('__TEXT_LIGHT__', t['text_light']).replace('__AXIS__', t['axis'])
 .replace('__SPLIT__', t['split']).replace('__PALETTE__', json.dumps(t['palette']))
 .replace('__FONT__', t['font']))

        # 趋势图
        trend = data.get('monthly_trend', [])
        if trend:
            trend_json = json.dumps(trend)
            js_parts.append("""
echarts.init(document.getElementById('chart-trend')).setOption(Object.assign(baseChart(), {
  xAxis: { type: 'category', data: __TREND__.map(d=>d[0]), axisLine: {lineStyle:{color:C.axis}}, axisLabel: {color: C.textLight, fontSize: 11} },
  yAxis: { type: 'value', axisLine: {show:false}, splitLine: {lineStyle:{color:C.split, type:'dashed'}}, axisLabel: {color: C.textLight} },
  series: [{
    type: 'line', data: __TREND__.map(d=>d[1]), smooth: true,
    lineStyle: { color: C.primary, width: 2.5 },
    itemStyle: { color: C.primary },
    areaStyle: { color: new echarts.graphic.LinearGradient(0,0,0,1,[{offset:0,color:'rgba(201,100,66,0.25)'},{offset:1,color:'rgba(201,100,66,0.02)'}]) },
    markPoint: { symbol: 'pin', symbolSize: 45, itemStyle: {color: C.primary}, label: {color:'#fff',fontSize:11,fontFamily:'Georgia'}, data: [{type:'max',name:'峰值'},{type:'min',name:'低谷'}] },
    markLine: { symbol:'none', lineStyle:{color:C.neutral,type:'dashed',width:1}, label:{color:C.neutral,fontSize:11}, data:[{type:'average',name:'均值'}] }
  }]
}));
""".replace('__TREND__', trend_json))

        # 产品排名
        if 'product' in data:
            rank_json = json.dumps(data['product']['rank'])
            pie_json = json.dumps([{"name": d[0], "value": d[1]} for d in data['product']['rank']])
            js_parts.append("""
echarts.init(document.getElementById('chart-product-bar')).setOption(Object.assign(baseChart(), {
  xAxis: { type: 'value', axisLine:{show:false}, splitLine:{lineStyle:{color:C.split,type:'dashed'}}, axisLabel:{color:C.textLight} },
  yAxis: { type: 'category', data: __RANK__.map(d=>d[0]).reverse(), axisLine:{lineStyle:{color:C.axis}}, axisLabel:{color:C.text,fontSize:12} },
  series: [{ type:'bar', data: __RANK__.map(d=>d[1]).reverse(), barWidth:'55%',
    itemStyle: { color: new echarts.graphic.LinearGradient(0,0,1,0,[{offset:0,color:C.primary},{offset:1,color:C.primaryLight}]), borderRadius:[0,3,3,0] },
    label: { show:true, position:'right', color:C.text, fontSize:12, fontFamily:'Georgia' }
  }]
}));
echarts.init(document.getElementById('chart-product-pie')).setOption({
  textStyle: {fontFamily:'__FONT__', color:C.text, fontSize:12},
  tooltip: {trigger:'item', backgroundColor:'#fff', borderColor:C.axis, textStyle:{color:C.text}},
  legend: {bottom:0, textStyle:{color:C.textLight,fontSize:11}, itemWidth:10, itemHeight:10},
  series: [{ type:'pie', radius:['38%','68%'], center:['50%','45%'],
    data: __PIE__.map((d,i)=>({name:d.name, value:d.value, itemStyle:{color:C.palette[i]}})),
    label: {color:C.text, fontSize:11, formatter:'{b}\n{d}%'},
    labelLine: {length:12, length2:8},
    itemStyle: {borderColor:'#fff', borderWidth:2}
  }]
});
""".replace('__RANK__', rank_json).replace('__PIE__', pie_json).replace('__FONT__', t['font']))

            if 'sub_product' in data:
                top_json = json.dumps(data['sub_product']['top_n'])
                bot_json = json.dumps(data['sub_product']['bottom_n'])
                js_parts.append("""
echarts.init(document.getElementById('chart-subproduct-top')).setOption(Object.assign(baseChart(), {
  grid: {left:'3%',right:'8%',bottom:'3%',top:'6%',containLabel:true},
  xAxis: {type:'value', axisLine:{show:false}, splitLine:{lineStyle:{color:C.split,type:'dashed'}}, axisLabel:{color:C.textLight}},
  yAxis: {type:'category', data:__TOP__.map(d=>d[0]).reverse(), axisLine:{lineStyle:{color:C.axis}}, axisLabel:{color:C.text,fontSize:11}},
  series: [{type:'bar', data:__TOP__.map(d=>d[1]).reverse(), barWidth:'55%', itemStyle:{color:'#6b8e6b', borderRadius:[0,3,3,0]}, label:{show:true,position:'right',color:C.text,fontSize:11,fontFamily:'Georgia'}}]
}));
echarts.init(document.getElementById('chart-subproduct-bottom')).setOption(Object.assign(baseChart(), {
  grid: {left:'3%',right:'8%',bottom:'3%',top:'6%',containLabel:true},
  xAxis: {type:'value', axisLine:{show:false}, splitLine:{lineStyle:{color:C.split,type:'dashed'}}, axisLabel:{color:C.textLight}},
  yAxis: {type:'category', data:__BOT__.map(d=>d[0]).reverse(), axisLine:{lineStyle:{color:C.axis}}, axisLabel:{color:C.text,fontSize:11}},
  series: [{type:'bar', data:__BOT__.map(d=>d[1]).reverse(), barWidth:'55%', itemStyle:{color:C.neutral, borderRadius:[0,3,3,0]}, label:{show:true,position:'right',color:C.text,fontSize:11,fontFamily:'Georgia'}}]
}));
""".replace('__TOP__', top_json).replace('__BOT__', bot_json))

        # 区域
        if 'region' in data:
            region_json = json.dumps(data['region']['rank'])
            js_parts.append("""
echarts.init(document.getElementById('chart-region-bar')).setOption(Object.assign(baseChart(), {
  xAxis: {type:'category', data:__REGION__.map(d=>d[0]), axisLine:{lineStyle:{color:C.axis}}, axisLabel:{color:C.text,fontSize:12}},
  yAxis: {type:'value', axisLine:{show:false}, splitLine:{lineStyle:{color:C.split,type:'dashed'}}, axisLabel:{color:C.textLight}},
  series: [{type:'bar', data:__REGION__.map((d,i)=>({value:d[1], itemStyle:{color: i===0?C.primary:(i>=5?C.neutral:C.warm)}})), barWidth:'50%', label:{show:true,position:'top',color:C.text,fontSize:12,fontFamily:'Georgia'}, itemStyle:{borderRadius:[3,3,0,0]}}]
}));
""".replace('__REGION__', region_json))

        if 'province' in data:
            prov_top = json.dumps(data['province']['top_n'])
            prov_bot = json.dumps(data['province']['bottom_n'])
            js_parts.append("""
echarts.init(document.getElementById('chart-province')).setOption(Object.assign(baseChart(), {
  legend: {top:0, right:0, textStyle:{color:C.textLight,fontSize:11}, itemWidth:12, itemHeight:8},
  grid: {left:'3%',right:'4%',bottom:'3%',top:'15%',containLabel:true},
  xAxis: {type:'category', data:__PROV_TOP__.map(d=>d[0]), axisLine:{lineStyle:{color:C.axis}}, axisLabel:{color:C.textLight,fontSize:10,rotate:30}},
  yAxis: {type:'value', axisLine:{show:false}, splitLine:{lineStyle:{color:C.split,type:'dashed'}}, axisLabel:{color:C.textLight}},
  series: [
    {name:'Top 10', type:'bar', data:__PROV_TOP__.map(d=>d[1]), barWidth:'35%', itemStyle:{color:C.primary,borderRadius:[3,3,0,0]}, label:{show:true,position:'top',color:C.text,fontSize:10,fontFamily:'Georgia'}},
    {name:'Bottom 10', type:'bar', data:__PROV_BOT__.map(d=>d[1]), barWidth:'35%', itemStyle:{color:C.neutral,borderRadius:[3,3,0,0]}, label:{show:true,position:'top',color:C.text,fontSize:10,fontFamily:'Georgia'}}
  ]
}));
""".replace('__PROV_TOP__', prov_top).replace('__PROV_BOT__', prov_bot))

        # 客户
        if 'customer' in data:
            cust_json = json.dumps(data['customer']['top_n'])
            js_parts.append("""
echarts.init(document.getElementById('chart-customer-top')).setOption(Object.assign(baseChart(), {
  grid: {left:'3%',right:'8%',bottom:'3%',top:'6%',containLabel:true},
  xAxis: {type:'value', axisLine:{show:false}, splitLine:{lineStyle:{color:C.split,type:'dashed'}}, axisLabel:{color:C.textLight}},
  yAxis: {type:'category', data:__CUST__.map(d=>d[0]).reverse(), axisLine:{lineStyle:{color:C.axis}}, axisLabel:{color:C.text,fontSize:10}},
  series: [{type:'bar', data:__CUST__.map((d,i)=>({value:d[1], itemStyle:{color:C.primary}})), barWidth:'55%', label:{show:true,position:'right',color:C.text,fontSize:11,fontFamily:'Georgia'}, itemStyle:{borderRadius:[0,3,3,0]}}]
}));
""".replace('__CUST__', cust_json))

        if 'org_type' in data:
            org_json = json.dumps([{"name": d[0], "value": d[1]} for d in data['org_type']['rank']])
            js_parts.append("""
echarts.init(document.getElementById('chart-org')).setOption({
  textStyle: {fontFamily:'__FONT__', color:C.text, fontSize:12},
  tooltip: {trigger:'item', backgroundColor:'#fff', borderColor:C.axis, textStyle:{color:C.text}},
  legend: {bottom:0, textStyle:{color:C.textLight,fontSize:11}, itemWidth:10, itemHeight:10},
  series: [{type:'pie', radius:['35%','65%'], center:['50%','45%'],
    data:__ORG__.map((d,i)=>({name:d.name, value:d.value, itemStyle:{color:C.palette[i]}})),
    label:{color:C.text,fontSize:11,formatter:'{b}\n{d}%'}, labelLine:{length:10,length2:8},
    itemStyle:{borderColor:'#fff',borderWidth:2}
  }]
});
""".replace('__ORG__', org_json).replace('__FONT__', t['font']))

        # 渠道
        if 'channel' in data:
            ch_json = json.dumps([{"name": d[0], "value": d[1]} for d in data['channel']['rank']])
            js_parts.append("""
echarts.init(document.getElementById('chart-channel-pie')).setOption({
  textStyle:{fontFamily:'__FONT__',color:C.text,fontSize:12},
  tooltip:{trigger:'item',backgroundColor:'#fff',borderColor:C.axis,textStyle:{color:C.text}},
  legend:{bottom:0,textStyle:{color:C.textLight,fontSize:12},itemWidth:12,itemHeight:12},
  series:[{type:'pie',radius:['40%','70%'],center:['50%','45%'],
    data:__CH__.map((d,i)=>({name:d.name,value:d.value,itemStyle:{color:i===0?C.secondary:C.primary}})),
    label:{color:C.text,fontSize:13,formatter:'{b}\n{c} 件\n{d}%'}, labelLine:{length:15,length2:10},
    itemStyle:{borderColor:'#fff',borderWidth:3}
  }]
});
""".replace('__CH__', ch_json).replace('__FONT__', t['font']))

        # 渠道 x 产品交叉
        cross_cp = data.get('cross_channel_product', {})
        if cross_cp:
            all_products = set()
            for ch, prods in cross_cp.items():
                all_products.update(prods.keys())
            prod_list = sorted(all_products)
            online_vals = [cross_cp.get('线上', {}).get(p, 0) for p in prod_list]
            offline_vals = [cross_cp.get('线下', {}).get(p, 0) for p in prod_list]
            js_parts.append("""
echarts.init(document.getElementById('chart-channel-product')).setOption(Object.assign(baseChart(), {
  legend:{top:0,right:0,textStyle:{color:C.textLight,fontSize:11}},
  grid:{left:'3%',right:'4%',bottom:'3%',top:'15%',containLabel:true},
  xAxis:{type:'category',data:__PRODS__,axisLine:{lineStyle:{color:C.axis}},axisLabel:{color:C.textLight,fontSize:10,rotate:20}},
  yAxis:{type:'value',axisLine:{show:false},splitLine:{lineStyle:{color:C.split,type:'dashed'}},axisLabel:{color:C.textLight}},
  series:[
    {name:'线上',type:'bar',data:__ONLINE__,barWidth:'30%',itemStyle:{color:C.primary,borderRadius:[3,3,0,0]}},
    {name:'线下',type:'bar',data:__OFFLINE__,barWidth:'30%',itemStyle:{color:C.secondary,borderRadius:[3,3,0,0]}}
  ]
}));
""".replace('__PRODS__', json.dumps(prod_list))
 .replace('__ONLINE__', json.dumps(online_vals))
 .replace('__OFFLINE__', json.dumps(offline_vals)))

        # 经理排名
        if 'manager' in data:
            mgr_json = json.dumps(data['manager']['rank'])
            tier_cutoff = self.config.get('tier_cutoff', 10)
            js_parts.append("""
echarts.init(document.getElementById('chart-manager')).setOption(Object.assign(baseChart(), {
  grid: {left:'3%',right:'4%',bottom:'10%',top:'6%',containLabel:true},
  xAxis: {type:'category', data:__MGR__.map(d=>d[0]), axisLine:{lineStyle:{color:C.axis}}, axisLabel:{color:C.text,fontSize:11,rotate:35}},
  yAxis: {type:'value', axisLine:{show:false}, splitLine:{lineStyle:{color:C.split,type:'dashed'}}, axisLabel:{color:C.textLight}},
  series: [{type:'bar', data:__MGR__.map((d,i)=>({value:d[1], itemStyle:{color: i<__TIER__?C.primary:C.neutral}})), barWidth:'55%',
    label:{show:true,position:'top',color:C.text,fontSize:10,fontFamily:'Georgia',rotate:90},
    itemStyle:{borderRadius:[3,3,0,0]},
    markLine: {symbol:'none', lineStyle:{color:C.warm,type:'dashed',width:1.5}, label:{color:C.warm,fontSize:11}, data:[{yAxis:25000, name:'梯队分界线'}]}
  }]
}));
""".replace('__MGR__', mgr_json).replace('__TIER__', str(tier_cutoff)))

        # 特价标签
        if 'label' in data:
            label_json = json.dumps(data['label']['rank'])
            js_parts.append("""
echarts.init(document.getElementById('chart-label')).setOption(Object.assign(baseChart(), {
  xAxis: {type:'category', data:__LABEL__.map(d=>d[0]), axisLine:{lineStyle:{color:C.axis}}, axisLabel:{color:C.text,fontSize:13}},
  yAxis: {type:'value', axisLine:{show:false}, splitLine:{lineStyle:{color:C.split,type:'dashed'}}, axisLabel:{color:C.textLight}},
  series: [{type:'bar', data:__LABEL__.map((d,i)=>({value:d[1], itemStyle:{color:C.palette[i]}})), barWidth:'40%', label:{show:true,position:'top',color:C.text,fontSize:13,fontFamily:'Georgia'}, itemStyle:{borderRadius:[3,3,0,0]}}]
}));
""".replace('__LABEL__', label_json))

        # 服务商
        if 'service_provider' in data:
            sp_json = json.dumps(data['service_provider']['top_n'])
            js_parts.append("""
echarts.init(document.getElementById('chart-sp')).setOption(Object.assign(baseChart(), {
  grid: {left:'3%',right:'8%',bottom:'3%',top:'6%',containLabel:true},
  xAxis: {type:'value', axisLine:{show:false}, splitLine:{lineStyle:{color:C.split,type:'dashed'}}, axisLabel:{color:C.textLight}},
  yAxis: {type:'category', data:__SP__.map(d=>d[0]).reverse(), axisLine:{lineStyle:{color:C.axis}}, axisLabel:{color:C.text,fontSize:10}},
  series: [{type:'bar', data:__SP__.map(d=>d[1]).reverse(), barWidth:'55%',
    itemStyle:{ color: new echarts.graphic.LinearGradient(0,0,1,0,[{offset:0,color:C.secondary},{offset:1,color:'#8da8bf'}]), borderRadius:[0,3,3,0] },
    label:{show:true,position:'right',color:C.text,fontSize:11,fontFamily:'Georgia'}
  }]
}));
""".replace('__SP__', sp_json))

        # 热力图
        cross_rp = data.get('cross_region_product', {})
        if cross_rp:
            regions = list(cross_rp.keys())
            all_products = set()
            for r, prods in cross_rp.items():
                all_products.update(prods.keys())
            products = sorted(all_products)
            heat_data = []
            for i, r in enumerate(regions):
                for j, p in enumerate(products):
                    heat_data.append([j, i, cross_rp[r].get(p, 0)])
            vals = [d[2] for d in heat_data]
            min_val, max_val = (min(vals), max(vals)) if vals else (0, 1)

            js_parts.append("""
echarts.init(document.getElementById('chart-heatmap')).setOption({
  textStyle: {fontFamily:'__FONT__', color:C.text, fontSize:12},
  tooltip: {position:'top', backgroundColor:'#fff', borderColor:C.axis, textStyle:{color:C.text},
    formatter: function(p) { return __REGIONS__[p.value[1]] + ' / ' + __PRODUCTS__[p.value[0]] + '<br/>采购量: ' + p.value[2] + ' 件'; } },
  grid: {left:'8%',right:'5%',bottom:'12%',top:'8%'},
  xAxis: {type:'category', data:__PRODUCTS__, axisLine:{lineStyle:{color:C.axis}}, axisLabel:{color:C.text,fontSize:11,rotate:15}, splitArea:{show:true,areaStyle:{color:['#faf9f5','#fff']}}},
  yAxis: {type:'category', data:__REGIONS__, axisLine:{lineStyle:{color:C.axis}}, axisLabel:{color:C.text,fontSize:12}, splitArea:{show:true,areaStyle:{color:['#faf9f5','#fff']}}},
  visualMap: {min:__MIN__, max:__MAX__, calculable:true, orient:'horizontal', left:'center', bottom:0, textStyle:{color:C.textLight,fontSize:11}, inRange:{color:['#f5f0ed','#e8c4b0','#c96442','#8a3a1e']}},
  series: [{type:'heatmap', data:__HEAT__,
    label: {show:true, color:'#2d2d2d', fontSize:11, fontFamily:'Georgia'},
    emphasis: {itemStyle:{shadowBlur:10, shadowColor:'rgba(0,0,0,0.3)'}}
  }]
});
""".replace('__FONT__', t['font'])
 .replace('__REGIONS__', json.dumps(regions))
 .replace('__PRODUCTS__', json.dumps(products))
 .replace('__MIN__', str(min_val))
 .replace('__MAX__', str(max_val))
 .replace('__HEAT__', json.dumps(heat_data)))

        # 流通途径
        if 'flow_channel' in data:
            flow_json = json.dumps(data['flow_channel']['rank'])
            js_parts.append("""
echarts.init(document.getElementById('chart-flow')).setOption(Object.assign(baseChart(), {
  grid: {left:'3%',right:'8%',bottom:'3%',top:'6%',containLabel:true},
  xAxis: {type:'value', axisLine:{show:false}, splitLine:{lineStyle:{color:C.split,type:'dashed'}}, axisLabel:{color:C.textLight}},
  yAxis: {type:'category', data:__FLOW__.map(d=>d[0]).reverse(), axisLine:{lineStyle:{color:C.axis}}, axisLabel:{color:C.text,fontSize:11}},
  series: [{type:'bar', data:__FLOW__.map(d=>d[1]).reverse(), barWidth:'55%',
    itemStyle:{ color: new echarts.graphic.LinearGradient(0,0,1,0,[{offset:0,color:C.warm},{offset:1,color:'#e8c8a0'}]), borderRadius:[0,3,3,0] },
    label:{show:true,position:'right',color:C.text,fontSize:11,fontFamily:'Georgia'}
  }]
}));
""".replace('__FLOW__', flow_json))

        # Resize handler
        js_parts.append("""
window.addEventListener('resize', function() {
  document.querySelectorAll('.chart-body').forEach(function(el) {
    var inst = echarts.getInstanceByDom(el);
    if (inst) inst.resize();
  });
});
""")

        return '\n'.join(js_parts)

    # ============================================================
    # 主入口
    # ============================================================

    def generate(self, analysis_data: dict, output_path: str) -> None:
        """生成完整 HTML 看板"""
        overall = analysis_data.get('overall', {})
        insights = analysis_data.get('insights', [])

        html = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>采购经营分析看板</title>
<script src="https://cdn.jsdelivr.net/npm/echarts@5.4.3/dist/echarts.min.js"></script>
<style>
__CSS__
</style>
</head>
<body>
<div class="container">

__HEADER__

  <div class="section">
    <div class="section-title">一、经营总览</div>
    <div class="section-subtitle">核心指标速览, 把握全局基本盘</div>
__KPI__
  </div>

  <div class="section">
    <div class="section-title">二、商业洞察与行动建议</div>
    <div class="section-subtitle">按影响显著程度排序, 从最关键的经营管理问题到细节优化</div>
__INSIGHTS__
  </div>

  <hr class="divider">

  <div class="section">
    <div class="section-title">三、数据明细与可视化</div>
    <div class="section-subtitle">支撑上述洞察的完整数据图表, 按经营维度展开</div>
  </div>

__DATA_SECTION__

  <div class="footer">
    采购经营分析看板 / 数据周期 __DATE_RANGE__ / 基于全量 __TOTAL_ORDERS__ 条采购明细
  </div>

</div>

<script>
__JS__
</script>
</body>
</html>"""

        html = html.replace('__CSS__', self._css()) \
                    .replace('__HEADER__', self._render_header(analysis_data)) \
                    .replace('__KPI__', self._render_kpi(analysis_data)) \
                    .replace('__INSIGHTS__', self._render_insights(insights)) \
                    .replace('__DATA_SECTION__', self._render_data_section(analysis_data)) \
                    .replace('__DATE_RANGE__', overall.get('date_range', '')) \
                    .replace('__TOTAL_ORDERS__', '{:,}'.format(overall.get('total_orders', 0))) \
                    .replace('__JS__', self._js(analysis_data))

        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(html)
        print("[输出] 看板已保存: {}".format(output_path))
