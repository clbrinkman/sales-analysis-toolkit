"""
一键执行入口

用法:
    python src/run_all.py --input path/to/your_data.xlsx
    python src/run_all.py --input path/to/your_data.xlsx --output ./output

流程:
    1. 读取 Excel 数据
    2. 多维度统计分析
    3. 自动发现商业洞察
    4. 生成 HTML 可视化看板

输出:
    output/analysis_report.json  -- 结构化分析结果
    output/dashboard.html        -- 可视化看板
"""

import argparse
import os
import sys
import json

# 添加 src 目录到 path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from data_analyzer import DataAnalyzer
from dashboard_generator import DashboardGenerator


def main():
    parser = argparse.ArgumentParser(description='采购/销售明细数据分析与看板生成')
    parser.add_argument('--input', '-i', required=True, help='Excel 数据文件路径')
    parser.add_argument('--output', '-o', default='./output', help='输出目录 (默认: ./output)')
    parser.add_argument('--config', '-c', default=None, help='自定义配置文件路径 (可选)')

    args = parser.parse_args()

    # 检查输入文件
    if not os.path.exists(args.input):
        print("错误: 输入文件不存在: {}".format(args.input))
        sys.exit(1)

    # 创建输出目录
    os.makedirs(args.output, exist_ok=True)

    # 加载自定义配置 (可选)
    field_mapping = None
    if args.config and os.path.exists(args.config):
        import importlib.util
        spec = importlib.util.spec_from_file_location("custom_config", args.config)
        custom_config = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(custom_config)
        field_mapping = getattr(custom_config, 'FIELD_MAPPING', None)
        print("[配置] 已加载自定义字段映射: {}".format(args.config))

    print("=" * 60)
    print("  采购经营分析工具包")
    print("=" * 60)
    print()

    # Step 1: 数据分析
    print("--- Step 1: 数据分析 ---")
    analyzer = DataAnalyzer(args.input, field_mapping=field_mapping)
    result = analyzer.analyze()

    report_path = os.path.join(args.output, 'analysis_report.json')
    analyzer.save_report(result, report_path)
    print()

    # Step 2: 生成看板
    print("--- Step 2: 生成可视化看板 ---")
    generator = DashboardGenerator()
    dashboard_path = os.path.join(args.output, 'dashboard.html')
    generator.generate(result, dashboard_path)
    print()

    # Summary
    print("=" * 60)
    print("  分析完成!")
    print("=" * 60)
    print()
    print("  输入文件:  {}".format(args.input))
    print("  数据量:    {} 条记录".format(result['overall']['total_orders']))
    print("  总采购量:  {:,.0f} 件".format(result['overall']['total_quantity']))
    print("  洞察数量:  {} 条".format(len(result.get('insights', []))))
    print()
    print("  输出文件:")
    print("    1. 分析报告:  {}".format(report_path))
    print("    2. 可视化看板: {}".format(dashboard_path))
    print()
    print("  用浏览器打开 dashboard.html 即可查看完整看板。")
    print()


if __name__ == '__main__':
    main()
