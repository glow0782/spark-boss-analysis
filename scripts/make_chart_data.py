# -*- coding: utf-8 -*-
"""
由 output/chart_*.json 生成 output/chart_data.js（内嵌数据）。

用途：Spark 重跑后，让 visualization.html 在"直接打开文件"（file://）模式下
也能读到最新数据。通过 http 服务打开时页面走 fetch 实时读取 json，无需重新生成。

用法：
    python scripts/make_chart_data.py
"""

import json
import os

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'output')

FILES = {
    'city': 'chart_city.json',
    'edu': 'chart_education.json',
    'exp': 'chart_experience.json',
    'salary': 'chart_salary.json',
    'industry': 'chart_industry.json',
    'skill': 'chart_skill.json',
}


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    data = {}
    for key, fname in FILES.items():
        path = os.path.join(OUT_DIR, fname)
        if not os.path.exists(path):
            print('缺少 %s，跳过' % fname)
            continue
        with open(path, encoding='utf-8') as fh:
            data[key] = json.load(fh)
        print('%-10s %6d 条  <- %s' % (key, len(data[key]), fname))

    out = os.path.join(OUT_DIR, 'chart_data.js')
    with open(out, 'w', encoding='utf-8') as fh:
        fh.write('// 由 chart_*.json 生成的内嵌数据，供 file:// 直接打开时使用\n')
        fh.write('window.CHART_DATA = ')
        json.dump(data, fh, ensure_ascii=False)
        fh.write(';\n')

    print('已生成 %s (%d 字节)' % (out, os.path.getsize(out)))


if __name__ == '__main__':
    main()
