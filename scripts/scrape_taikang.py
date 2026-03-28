#!/usr/bin/env python3
"""
泰康人寿在售产品采集脚本
从 m.taikanglife.com 公开信息披露页面采集在售产品列表，导入 ins_picker 数据库。
"""
import json
import re
import sqlite3
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "ins_picker.db"
BASE_URL = "https://m.taikanglife.com/publicinfo/basic/prodinfo/saleproduct/list_332_{}.html"

# 险种分类关键词映射
TYPE_KEYWORDS = {
    "medical": ["医疗", "住院", "门急诊", "费用", "健康"],
    "critical_illness": ["重大疾病", "重疾", "疾病保险"],
    "accident": ["意外伤害", "意外", "交通"],
    "life": ["终身寿险", "定期寿险", "两全", "寿险"],
    "annuity": ["年金", "养老", "教育金"],
    "pension": ["养老金", "个人税收递延"],
}

def classify_product(name: str) -> str:
    """根据产品名称自动分类"""
    # 排除附加险先检测
    for itype, keywords in TYPE_KEYWORDS.items():
        for kw in keywords:
            if kw in name:
                # 排除误判：医疗附加意外
                if itype == "medical" and "意外" in name:
                    continue
                return itype
    # 默认分类逻辑
    if "附加" in name:
        # 附加险按主险类型推断
        pass
    return "other"


def scrape_product_list():
    """用 agent-browser 逐页抓取产品列表"""
    all_products = []
    page = 8  # 起始页码

    while True:
        url = BASE_URL.format(page)
        print(f"正在抓取第 {page - 7} 页: {url}")

        result = subprocess.run(
            ["agent-browser", "open", url],
            capture_output=True, text=True, timeout=30
        )
        if result.returncode != 0 and "timeout" in result.stderr.lower():
            print(f"  页面超时，可能已到末页")
            break

        time.sleep(3)

        # 用 JS 提取产品数据
        js_code = """
        const items = document.querySelectorAll('.macro-list3 li');
        const products = [];
        items.forEach(li => {
            const h3 = li.querySelector('h3');
            const p = li.querySelector('p');
            const a = li.querySelector('a');
            if (h3) {
                products.push({
                    name: h3.textContent.trim(),
                    date: p ? p.textContent.trim() : '',
                    url: a ? a.href : ''
                });
            }
        });
        JSON.stringify(products);
        """

        result = subprocess.run(
            ["agent-browser", "eval", js_code],
            capture_output=True, text=True, timeout=15
        )
        output = result.stdout.strip()

        # 解析输出
        if not output or output == "[]":
            print("  没有更多产品，结束抓取")
            break

        try:
            # 从 eval 输出中提取 JSON
            json_match = re.search(r'\[.*\]', output)
            if json_match:
                products = json.loads(json_match.group())
            else:
                products = []
        except json.JSONDecodeError:
            print(f"  解析失败: {output[:100]}")
            products = []

        if not products:
            print("  页面无产品，结束")
            break

        all_products.extend(products)
        print(f"  获取 {len(products)} 个产品")

        page += 1
        time.sleep(2)

    return all_products


def insert_to_db(products: list):
    """插入产品数据到数据库"""
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    # 检查表结构
    cursor.execute("PRAGMA table_info(insurance_products)")
    columns = [row[1] for row in cursor.fetchall()]
    print(f"数据库字段: {columns}")

    inserted = 0
    skipped = 0

    for p in products:
        name = p.get("name", "")
        if not name or "公告" in name or "通知书" in name or "备案" in name:
            skipped += 1
            continue

        # 检查是否已存在
        cursor.execute(
            "SELECT id FROM insurance_products WHERE name = ? AND source = ?",
            (name, "taikang_official")
        )
        if cursor.fetchone():
            skipped += 1
            continue

        insurance_type = classify_product(name)
        is_rider = "附加" in name

        cursor.execute("""
            INSERT INTO insurance_products
            (name, company, insurance_type, source, source_url, target_age_min, target_age_max,
             occupation_limit, coverage_period, waiting_period, deductible,
             highlights, suitable_for, scraped_at)
            VALUES (?, ?, ?, ?, ?, 0, 100, 6, ?, 0, '', ?, ?, ?)
        """, (
            name,
            "泰康人寿",
            insurance_type,
            "taikang_official",
            p.get("url", ""),
            "",  # coverage_period unknown
            json.dumps(["附加险"] if is_rider else ["官网在售产品"], ensure_ascii=False),
            json.dumps(["全年龄段"], ensure_ascii=False),
            datetime.now().isoformat(),
        ))

        inserted += 1

    conn.commit()
    conn.close()
    return inserted, skipped


def main():
    print("=" * 60)
    print("泰康人寿在售产品采集")
    print("=" * 60)

    if not DB_PATH.exists():
        print(f"数据库不存在: {DB_PATH}")
        sys.exit(1)

    # Step 1: 抓取产品列表
    products = scrape_product_list()
    print(f"\n共抓取 {len(products)} 个产品")

    if not products:
        print("未获取到产品，退出")
        sys.exit(1)

    # Step 2: 去重
    seen = set()
    unique = []
    for p in products:
        name = p.get("name", "")
        if name not in seen:
            seen.add(name)
            unique.append(p)
    print(f"去重后 {len(unique)} 个产品")

    # Step 3: 入库
    inserted, skipped = insert_to_db(unique)
    print(f"\n入库完成: 插入 {inserted} 个, 跳过 {skipped} 个")

    # Step 4: 统计
    conn = sqlite3.connect(str(DB_PATH))
    cursor = conn.cursor()
    cursor.execute(
        "SELECT insurance_type, COUNT(*) FROM insurance_products WHERE source = 'taikang_official' GROUP BY insurance_type"
    )
    print("\n泰康产品统计:")
    total = 0
    for row in cursor.fetchall():
        print(f"  {row[0]}: {row[1]} 个")
        total += row[1]
    print(f"  总计: {total} 个")

    cursor.execute("SELECT COUNT(*) FROM insurance_products")
    print(f"\n全库产品总计: {cursor.fetchone()[0]} 个")
    conn.close()


if __name__ == "__main__":
    main()
