"""事業者側DBがない案件用：build.py が読める空の事業者側DB（中身は自社・競合の名前とタグIDの表だけ）を作る。"""
import sys, csv, openpyxl
tag_tsv, base_xlsx, out = sys.argv[1:4]
wb = openpyxl.Workbook(); wb.remove(wb.active)
ws = wb.create_sheet("説明"); ws.append(["この事業者側DBは空（3C・ペルソナを事業者側DBなしで作るための仮のファイル）。特徴・仕様・タグは入っていない"])
ws = wb.create_sheet("タグIDの表"); ws.append(["タグID","区分","タグ","判定語"])
for r in csv.DictReader(open(tag_tsv, encoding="utf-8"), delimiter="\t"):
    ws.append([r["タグID"], r["区分"], r["タグ"], r["判定語"]])
ws = wb.create_sheet("提供単位"); ws.append(["区分","競合の種別","ブランド","商品ID","商品"])
b = openpyxl.load_workbook(base_xlsx, read_only=True)
n = 0
for r in list(b["ブランド辞書"].iter_rows(values_only=True))[1:]:
    if r[0] == "自社": ws.append(["自社", "", r[1], "P01", "製造派遣・期間工の求人紹介"])
    elif r[0] == "競合": n += 1; ws.append(["競合", r[4] or "直接競合", r[1], f"R{n:02d}", r[1]])
for name, head in [("特徴", ["対象ID","項目ID","項目名","値","出典","応える","応えない"]),
                   ("仕様_テーマ別", ["テーマID","テーマ名","根拠","P01"]),
                   ("タグ_一覧", ["対象ID","商品ID","ブランド","内容","タグID","タグ","採否","応えるか","種別","根拠","新タグ候補"]),
                   ("比較項目辞書", ["項目ID","項目名","対応する選び方・CEP"]),
                   ("表現の制約", ["商品ID","注意点"])]:
    wb.create_sheet(name).append(head)
wb.save(out)
