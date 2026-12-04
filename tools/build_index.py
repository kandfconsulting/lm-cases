#!/usr/bin/env python3
"""リポジトリの索引 INDEX.md を作り直す。

使い方: python3 tools/build_index.py [出力先（既定: INDEX.md）]

案件ごとに、工程の出力物の最新の版（ファイル名の日付と枝番で決める）と版の数だけを書く。
どれが正本か・状態は cases/<案件>/進捗.md を見る。
"""
import datetime
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# (工程, 出力物, 案件フォルダからのパターン)
OUTPUTS = [
    ("プロセス1", "基本DB", ["p1/基本データベース_*.xlsx"]),
    ("プロセス2", "ペルソナCEP", ["p2/ペルソナCEP_*.xlsx"]),
    ("プロセス2", "共通ブリーフ", ["p2/共通ブリーフ_*.xlsx"]),
    ("プロセス2", "3Cレポート", ["3c/*_3C_*.html"]),
    ("プロセス3", "事業者側DB", ["p3/事業者側DB_*.xlsx"]),
    ("プロセス3", "照合・訴求", ["p3/照合_*.xlsx"]),
    ("プロセス4", "施策機会DB", ["p4/施策機会DB_*.xlsx"]),
    ("戦略判断", "戦略判断シート", ["strategy/戦略判断シート_*.html"]),
    ("戦略判断", "戦略×施策の割当", ["strategy/strategy_channel_*.tsv"]),
    ("戦略判断", "戦略レポート", ["strategy/REPORT03_*.pptx"]),
    ("検索広告", "前段", ["ch/sem/SEM前段_*.xlsx", "p5/sem/SEM前段_*.xlsx"]),
    ("検索広告", "後段", ["ch/sem/SEM後段_*.xlsx", "p5/sem/SEM後段_*.xlsx"]),
    ("LINE", "前段", ["ch/line/LINE前段_*.xlsx"]),
    ("LINE", "遷移図", ["ch/line/遷移図_*.html"]),
    ("LINE", "後段", ["ch/line/LINE後段_*.xlsx"]),
    ("LINE", "遷移マップ", ["ch/line/遷移マップ_*.html"]),
]

# lm-cases の案件名 → 他のリポジトリの案件名（違うものだけ。None＝なし）
DICT_PROJECT = {
    "lepeel-mametetsu": "lepeel-mamatetsu",
    "iore-gpu-server": "eole-gpu",
    "iore-gpu-server-x": "eole-gpu",
    "jobpal-high-income": None,
}
# 索引に載せない案件（試作など）
SKIP = {"iore-gpu-server-x"}

CAPTURES = {
    "lepeel-mametetsu": "mametetsu",
    "iore-gpu-server-x": "iore-gpu-server",
    "jobpal-high-income": None,
}


def version_key(path):
    m = re.search(r"_(\d{8})([a-z]?\d*)(?:_[^/]*)?\.\w+$", os.path.basename(path))
    return (m.group(1), m.group(2)) if m else ("", "")


def outputs(case_dir):
    rows = []
    for step, name, pats in OUTPUTS:
        files = []
        for p in pats:
            files += [f for f in glob.glob(os.path.join(case_dir, p)) if "_要約" not in f]
        if not files:
            continue
        latest = max(files, key=version_key)
        rows.append((step, name, os.path.relpath(latest, case_dir), len(files)))
    return rows


def persona_cep(case_dir):
    """最新のペルソナCEPから、ペルソナ・CEP・選び方のIDと名前を返す（数値は書かない）。"""
    files = glob.glob(os.path.join(case_dir, "p2/ペルソナCEP_*.xlsx"))
    if not files:
        return None
    try:
        import openpyxl
    except ImportError:
        return None
    latest = max(files, key=version_key)
    wb = openpyxl.load_workbook(latest, read_only=True)
    out = {}
    for sheet, label, id_col, name_col in [("ペルソナ一覧", "ペルソナ", 0, 1),
                                           ("CEP", "CEP", 0, 1),
                                           ("選び方・手段の入口", "選び方・手段", 1, 2)]:
        if sheet not in wb.sheetnames:
            continue
        items = []
        for row in wb[sheet].iter_rows(min_row=2, values_only=True):
            if row and row[id_col] and row[name_col]:
                items.append(f"{row[id_col]} {row[name_col]}")
        if items:
            out[label] = items
    return os.path.relpath(latest, case_dir), out


def first_line(case_dir, label):
    """進捗.md の「- <label>：」の行を返す（なければ —）。"""
    p = os.path.join(case_dir, "進捗.md")
    if not os.path.exists(p):
        return "—"
    with open(p, encoding="utf-8") as f:
        for line in f:
            if line.startswith(f"- {label}："):
                return line.split("：", 1)[1].strip()
    return "—"


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "INDEX.md")
    cases = sorted(d for d in glob.glob(os.path.join(ROOT, "cases", "*")) if os.path.isdir(d) and os.path.basename(d) not in SKIP)
    today = datetime.date.today().isoformat()
    L = [f"# lm-cases 索引（{today} 更新）", "",
         "案件ごとの工程の出力物の、最新の版だけを並べた一覧です。`python3 tools/build_index.py` で作り直します。手で直さないでください。", "",
         "- 最新はファイル名の日付と枝番で決めています。正本・状態・決めごとは各案件の `進捗.md` を見てください。",
         "- パスは `cases/<案件>/` からの場所です。", "",
         "## 案件と他のリポジトリ", "",
         "| 案件 | 対象カテゴリ | dictionary-jp の案件 | lp-captures の案件 |", "|---|---|---|---|"]
    for d in cases:
        c = os.path.basename(d)
        dp = DICT_PROJECT.get(c, c) or "—"
        cp = CAPTURES.get(c, c) or "—"
        L.append(f"| {c} | {first_line(d, '対象カテゴリ')} | {dp} | {cp} |")
    for d in cases:
        c = os.path.basename(d)
        rows = outputs(d)
        L += ["", f"## {c}", ""]
        if not rows:
            L.append("出力物はまだありません。")
            continue
        L += ["| 工程 | 出力物 | 最新 | 版の数 |", "|---|---|---|---|"]
        for step, name, path, n in rows:
            L.append(f"| {step} | {name} | {path} | {n} |")
        pc = persona_cep(d)
        if pc and pc[1]:
            L += ["", f"ペルソナ・CEP（{pc[0]} から）", ""]
            for label, items in pc[1].items():
                L.append(f"- **{label}**：" + "／".join(items))
    L.append("")
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(L))
    print(f"{out}: 案件{len(cases)}")


if __name__ == "__main__":
    main()
