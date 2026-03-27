#!/usr/bin/env python3
"""
SDS 物料快速检索工具
用法:
  python sds_search.py <关键词>        # 搜索物料
  python sds_search.py --update        # 从飞书重新拉取最新数据
  python sds_search.py                 # 列出全部物料
"""
import sys
import json
import os

DATA_FILE = os.path.join(os.path.dirname(__file__), 'sds_items.json')
SPREADSHEET_TOKEN = 'Uiids2SaFhuJoNtlMcIcsUsMnVg'
SHEETS = [
    ('132dd1', '①号柜'), ('0ohMlh', '②号柜'), ('vjRqEx', '③号柜'),
    ('ny0rGd', '④号柜'), ('u9PL8z', '⑤号柜'), ('rJ2iWC', '⑥号柜'),
    ('mEwXJa', '⑦号柜'), ('nY6fXj', '⑧号柜'), ('PqwFwA', '⑨号柜'),
    ('Wq1QKT', '⑩号柜'), ('s4zeRY', '高低温实验室'),
]


def fetch_data():
    """从飞书拉取最新物料数据并保存到本地"""
    try:
        import httpx
        from feishu_sync.skill import FeishuSync
    except ImportError:
        print("请先安装依赖: pip install feishu-sync httpx")
        sys.exit(1)

    print("正在从飞书拉取最新数据...")
    fs = FeishuSync(token_provider=True)
    token = fs._token_provider()[0]
    headers = {'Authorization': f'Bearer {token}'}

    all_items = []
    for sheet_id, cabinet in SHEETS:
        url = (f'https://open.feishu.cn/open-apis/sheets/v2/spreadsheets/'
               f'{SPREADSHEET_TOKEN}/values/{sheet_id}!A1:F200')
        resp = httpx.get(url, headers=headers)
        data = resp.json()
        if data.get('code') != 0:
            print(f"  警告: {cabinet} 读取失败 - {data.get('msg')}")
            continue

        rows = data['data']['valueRange']['values']
        header_row = 1
        for i, row in enumerate(rows):
            if row and '物料名称' in str(row):
                header_row = i
                break

        count = 0
        for row in rows[header_row + 1:]:
            if not row or len(row) < 2:
                continue
            name = str(row[1]).strip() if len(row) > 1 else ''
            if not name or name in ('物料名称', 'None', ''):
                continue
            layer = str(row[2]).strip() if len(row) > 2 else ''
            qty   = str(row[3]).strip() if len(row) > 3 else ''
            note  = str(row[4]).strip() if len(row) > 4 else ''
            if layer == 'None': layer = ''
            if qty   == 'None': qty   = ''
            if note  == 'None': note  = ''
            all_items.append({
                'cabinet': cabinet,
                'name': name,
                'layer': layer,
                'qty': qty,
                'note': note,
            })
            count += 1
        print(f"  {cabinet}: {count} 条")

    with open(DATA_FILE, 'w', encoding='utf-8') as f:
        json.dump(all_items, f, ensure_ascii=False, indent=2)
    print(f"\n共 {len(all_items)} 条物料，已保存到 {DATA_FILE}")
    return all_items


def load_data():
    if not os.path.exists(DATA_FILE):
        print("本地数据不存在，正在拉取...")
        return fetch_data()
    with open(DATA_FILE, encoding='utf-8') as f:
        return json.load(f)


def search(items, keyword):
    kw = keyword.lower()
    return [
        item for item in items
        if kw in item['name'].lower()
        or kw in item['note'].lower()
        or kw in item['cabinet'].lower()
    ]


def print_results(results, title=''):
    if title:
        print(f"\n{'='*50}")
        print(f"  {title}")
        print(f"{'='*50}")
    if not results:
        print("  未找到匹配物料")
        return

    # group by cabinet
    from collections import defaultdict
    grouped = defaultdict(list)
    for item in results:
        grouped[item['cabinet']].append(item)

    for cabinet, items in grouped.items():
        print(f"\n【{cabinet}】")
        print(f"  {'物料名称':<25} {'层数':^6} {'数量':^6}  备注")
        print(f"  {'-'*60}")
        for item in items:
            layer = f"第{item['layer']}层" if item['layer'] else ''
            qty   = item['qty'] or '-'
            note  = item['note'] or ''
            print(f"  {item['name']:<25} {layer:^6} {qty:^6}  {note}")

    print(f"\n共找到 {len(results)} 条结果")


def main():
    args = sys.argv[1:]

    if '--update' in args or '-u' in args:
        fetch_data()
        return

    items = load_data()

    if not args:
        print_results(items, f'SDS 全部物料（共 {len(items)} 条）')
        return

    keyword = ' '.join(args)
    results = search(items, keyword)
    print_results(results, f'搜索"{keyword}"的结果')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main()
