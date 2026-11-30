#!/usr/bin/env python3
"""LINE・後段（試作。スキル化・kit化の前）
前段の .json と 選択TSV と conf/line_post_text.tsv から、KUZENの設計シート（Excel）を作る。

使い方：
  python3 -I conf/line_post.py <前段.json> <選択.tsv> <conf/> <出力.xlsx>
kit化するときは lm_kit の channel/line/line_post.py に移す。
"""
import csv, json, re, sys
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

PRE, SEL, CONF, OUT = sys.argv[1:5]
d = json.load(open(PRE, encoding="utf-8"))
case = re.sub(r"_\d{8}[a-z]?$", "", d["案件"].replace("LINE前段_", ""))


def tsv(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t"))


texts = tsv(f"{CONF}/line_post_text.tsv")
for t in texts:
    t["本文"] = t["本文"].replace("\\n", "\n")
TX = {t["本文ID"]: t for t in texts}
line_text = {r["テーマID"]: r for r in tsv(f"{CONF}/line_text.tsv")}
pages = {r["ページID"]: r for r in tsv(f"{CONF}/lp_pages.tsv")}

# ---- 選択TSV（先頭に「依頼文」の行があれば飛ばす）
raw = [l.rstrip("\n").split("\t") for l in open(SEL, encoding="utf-8") if l.strip()]
while raw and raw[0][0] != "種類":
    raw.pop(0)
head, rows = raw[0], raw[1:]
sel = [dict(zip(head, r + [""] * (len(head) - len(r)))) for r in rows]
by = lambda k: [r for r in sel if r["種類"] == k]
ok = lambda r: r["採用"] in ("○", "出す", "要対応")

pop = [r["ID"] for r in by("ポップアップ") if r["採用"] == "○"]
scen = [r["ID"] for r in by("シナリオ") if r["採用"] == "○"]
stage_sel = {r["ID"]: r for r in by("段階")}
q_sel = by("設問")
q_mode = {r["ID"]: r for r in by("設問の扱い")}
br_sel = {r["ID"]: r for r in by("分岐")}
gap_sel = by("不足")
pop_mode = (by("ポップアップの出し方") or [{"値": ""}])[0]["値"]

TH = {t["テーマID"]: t for t in d["テーマ"]}
STG = {s["段階"]: s for s in d["段階"]}


def adopted(tid, n):
    r = stage_sel.get(f"{tid}-{n}")
    return bool(r) and r["採用"] == "○"


def adopted_stages(tid):
    return [n for n in range(7) if adopted(tid, n)]


def next_adopted(tid, n):
    for m in range(n, 7):
        if adopted(tid, m):
            return m
    return None


# ---- 段階6の切り替え先：診断Q2（ニーズ順で最初）→ なければ次の行動で採用のテーマ → なければ自分
def next_action_themes(tid):
    return re.findall(r"\b([CS]\d\d)（", TH[tid]["次の行動"])


def switch_default(tid):
    for x in next_action_themes(tid):
        if x in scen and x != tid:
            return x
    return tid


order = sorted(scen, key=lambda x: -TH[x]["ニーズ"])

# ---- 検査
checks = []
def chk(name, cond, msg=""):
    checks.append((name, "OK" if cond else "NG", msg))

chk("ポップアップのテーマはシナリオに含まれる", set(pop) <= set(scen), "、".join(set(pop) - set(scen)))
chk("採用シナリオの段階0は採用", all(adopted(t, 0) for t in scen))
q1 = [r["ID"].split("-")[1] for r in q_sel if r["ID"].startswith("Q1-") and r["採用"] == "○"]
chk("診断Q1の選択肢＝採用シナリオ", set(q1) == set(scen), f"Q1：{'・'.join(q1)}")
for t in pop:
    rec = TH[t]["入口の推奨"]
    chk(f"{t} の入口（{rec}）が入口の流れにある", any(r["ID"] == rec and r["採用"] == "○" for r in by("入口の流れ")))
for k, r in stage_sel.items():
    tid, n = k.split("-")
    if tid in scen:
        st = next(s for s in TH[tid]["段階"] if s["段階"] == int(n))
        chk(f"{k} の状態が前段と同じ", r["採用"] != "○" or st["状態"].startswith("材料あり") or st["状態"].startswith("共通"), st["状態"])
gap_ids = {f["ID"] for f in d["不足"]}
for g in gap_sel:
    chk(f"不足 {g['ID']} が前段にある", g["ID"] in gap_ids)
chk("ポップアップの出し方がテーマの数と合う", (len(pop) >= 2) == pop_mode.startswith("ローテーション"), pop_mode)
q4_orphan = [r["ID"].split("-")[1] for r in q_sel if r["ID"].startswith("Q4-") and r["採用"] == "○" and r["ID"].split("-")[1] not in scen]
warn = []
if q4_orphan:
    warn.append(f"診断Q4の選択肢（{'・'.join(q4_orphan)}）のシナリオは不採用。Q4はタグを付けるだけで、配信は変わらない")
if any(r["ID"] == "Q3-P2" and r["採用"] == "○" for r in q_sel) and "C06" not in scen:
    warn.append("Q3のP2（妊娠中・産後）は C06 のシナリオがないため、本文の差し込み（P2-ADD：医師・助産師への相談）だけで受ける")

# ---- 本文の表現の検査（案件の禁止語＋前段の表現の注意から）
NG = ["痩", "細くなる", "解消", "取れる", "No.1", "最強", "代謝", "食べ過ぎ", "女性", "男性", "治る", "治療", "効果"]
def text_check(t):
    b = t["本文"]
    hit = [w for w in NG if w in b]
    notes = []
    if "hPa" in b and re.search(r"\d+hPa", b) and "測定条件" not in b:
        notes.append("hPaの数値に測定条件がない")
    if "補整" in b and "着用中" not in b:
        notes.append("補整に着用中の注記がない")
    if "【" in b and "事業者に確認" in b:
        notes.append("事業者に確認の空欄あり（埋まるまで配信しない）")
    res = "NG：" + "・".join(hit) if hit else ("注意：" + "／".join(notes) if notes else "OK")
    return res

for t in texts:
    t["検査"] = text_check(t)
    t["文字数"] = len(t["本文"].replace("\n", ""))
chk("本文に禁止語がない", not any(t["検査"].startswith("NG") for t in texts),
    "、".join(t["本文ID"] for t in texts if t["検査"].startswith("NG")))
need = [f"{t}-{n}" for t in scen for n in adopted_stages(t) if n in (0, 1, 2, 4)]
chk("採用した段階0〜4の本文がそろう", all(x in TX for x in need), "、".join(x for x in need if x not in TX))
chk("段階6の切り替え先の本文がそろう", all(f"F-{t}" in TX for t in scen))


def url(pid):
    if pid in pages:
        u = pages[pid]["URL"]
        return "" if "要確認" in u else u
    return ""


# ===================== Excel
wb = Workbook()
HF = Font(name="Arial", bold=True, color="FFFFFF")
HFILL = PatternFill("solid", fgColor="1F4E78")
WARN = PatternFill("solid", fgColor="FFF2CC")
NGF = PatternFill("solid", fgColor="F8CBAD")
GRAY = PatternFill("solid", fgColor="EDEDED")
BF = Font(name="Arial")


def sheet(title, header, data, widths=None, first=False):
    ws = wb.active if first else wb.create_sheet()
    ws.title = title
    ws.append(header)
    for c in ws[1]:
        c.font, c.fill = HF, HFILL
        c.alignment = Alignment(vertical="center", wrap_text=True)
    for r in data:
        ws.append(list(r))
    for row in ws.iter_rows(min_row=2):
        for c in row:
            c.font = BF
            c.alignment = Alignment(vertical="top", wrap_text=True)
    for i, w in enumerate(widths or [], 1):
        ws.column_dimensions[get_column_letter(i)].width = w
    ws.freeze_panes = "A2"
    return ws


# 1 概要
day = {0: "友だち追加直後", 1: "1日後 20時", 2: "2日後 20時", 3: "3日後 20時", 4: "5日後 20時", 5: "7日後 20時", 6: "14日後 20時"}
summary = [
    ("案件", case),
    ("元の前段", PRE.split("/")[-1]),
    ("元の選択", SEL.split("/")[-1]),
    ("配信ツール", "KUZEN（ステップ配信・セグメント配信・タグ・LINE内アンケート・流入経路・KUZENタグ）"),
    ("ポップアップ", f"{'・'.join(pop)}（{pop_mode}）"),
    ("シナリオ", "・".join(f"{t} {TH[t]['テーマ名']}" for t in scen)),
    ("配信する段階", "・".join(f"{n}（{STG[n]['目的']}）" for n in adopted_stages(scen[0])) + "　※3シナリオとも同じ"),
    ("送らない段階", "段階3（不安を解く）・段階5（背中を押す）：次の段階へ進む（配信しない）"),
    ("配信の流れ", " → ".join(f"段階{n} {day[n]}" for n in adopted_stages(scen[0]))),
    ("本文の数", f"{len(texts)}本（Claudeが書いた案。conf/line_post_text.tsv）"),
    ("状態", "案。表現（薬機法・景品表示法）と「事業者に確認」の空欄は、配信前に人・事業者が確認する"),
]
ws = sheet("概要", ["項目", "内容"], summary + [("警告", w) for w in warn] + [("警告", w) for w in d["警告"]], [18, 110], first=True)
for row in ws.iter_rows(min_row=2):
    if row[0].value == "警告":
        for c in row:
            c.fill = WARN

# 2 配信スケジュール（ステップ配信）
rows = []
for t in order:
    for n in range(7):
        st = next(s for s in TH[t]["段階"] if s["段階"] == n)
        a = adopted(t, n)
        if n == 6:
            bid = f"F-{t}（既定）／F-{{切り替え先}}（B04）"
            cond = f"テーマ（主）＝{t}。既定は自分のテーマ。B04（段階4の配信までにクリックなし）なら 副テーマ（Q2のニーズ順で最初）→ なければ " + (f"{switch_default(t)} に切り替え" if switch_default(t) != t else "自分のテーマのまま（次の行動に採用テーマがない）")
        elif n == 0:
            entry = TH[t]["入口の推奨"] if t in pop else "診断で振り分け"
            bid = ("E-DIAG → 診断 → R-DIAG → " if entry == "診断" else "E-QA → " if entry == "不安Q&A" else "R-DIAG → ") + f"{t}-0" + (" → E-INV" if entry == "不安Q&A" else "")
            cond = f"流入経路＝ポップアップ{t}（入口：{entry}）、または診断Q1＝{t}"
        else:
            bid = f"{t}-{n}" if a else "—"
            cond = f"テーマ（主）＝{t}" if a else ""
        rows.append((t, TH[t]["テーマ名"], n, STG[n]["目的"], day[n] if a else "（送らない）", "配信" if a else "次の段階へ進む",
                     bid, cond, "購入完了（B05）・ブロック（B06）で止める" if a else "", st["表現の注意"] if a else "（選択TSV：" + stage_sel.get(f"{t}-{n}", {}).get("値", "") + "）"))
ws = sheet("配信スケジュール", ["テーマID", "テーマ名", "段階", "目的", "配信日（友だち追加から）", "扱い", "本文ID", "配信条件（セグメント）", "停止条件", "表現の注意（前段）"],
           rows, [8, 22, 6, 10, 16, 14, 34, 46, 22, 50])
for row in ws.iter_rows(min_row=2):
    if row[5].value != "配信":
        for c in row:
            c.fill = GRAY

# 3 本文
rows = []
for t in texts:
    link = t["リンク先"]
    rows.append((t["本文ID"], t["テーマID"], t["段階"], t["種類"], t["本文"], t["文字数"], t["ボタン"], link, url(link), t["材料元"], t["メモ"], t["検査"]))
ws = sheet("本文", ["本文ID", "テーマID", "段階", "種類", "本文（吹き出し）", "文字数", "ボタン", "リンク先", "URL", "材料元", "メモ", "検査"],
           rows, [10, 9, 6, 18, 70, 7, 12, 14, 36, 28, 32, 26])
for row in ws.iter_rows(min_row=2):
    v = row[11].value
    if v.startswith("NG"):
        row[11].fill = NGF
    elif v.startswith("注意"):
        row[11].fill = WARN

# 4 友だち特典（入口と診断）
rows = []
for t in pop:
    e = TH[t]["入口の推奨"]
    flow = next(r["値"] for r in by("入口の流れ") if r["ID"] == e)
    rows.append(("入口", t, e, flow, "E-DIAG" if e == "診断" else "E-QA・C02-0・E-INV", "流入経路のタグ：入口テーマ＝" + t + "／入口＝" + e, "診断に答えない人はポップアップのテーマ（" + t + "）のまま進む"))
qname = {r["ID"]: r["メモ"] for r in q_mode.values()}
fmt = {"Q1": "単一選択（必須）", "Q2": "複数選択（任意。「特にない」を足す）", "Q3": "単一選択（必須）", "Q4": "単一選択（任意。「特にない」を足す）"}
for q in ["Q1", "Q2", "Q3", "Q4"]:
    opts = [r for r in q_sel if r["ID"].startswith(q + "-") and r["採用"] == "○"]
    tag = opts[0]["メモ"] if opts else ""
    for r in opts:
        oid = r["ID"].split("-")[1]
        move = {"Q1": f"テーマ（主）を {oid} に上書き → R-DIAG → {oid}-0", "Q2": f"テーマ（副）に {oid} を足す（段階6の切り替え先）",
                "Q3": "P2なら段階0・2の本文に P2-ADD を足す" if oid == "P2" else "差し込みなし", "Q4": f"重視＝{oid}（タグだけ。{oid} のシナリオは不採用）"}[q]
        rows.append(("診断", q, qname.get(q, ""), r["値"], fmt[q], f"{tag}＝{oid}", move))
sheet("友だち特典", ["区分", "ID・設問", "入口・設問", "流れ・選択肢", "本文ID・回答形式", "付与するタグ", "次の動き"], rows, [8, 8, 30, 40, 26, 30, 52])

# 5 タグ
tags = [
    ("入口", "入口テーマ", "・".join(pop), "友だち追加時（流入経路）", "どのポップアップから来たか。入口の効きを見る"),
    ("入口", "入口", "診断／不安Q&A", "友だち追加時（流入経路）", "友だち特典の出し分け"),
    ("診断", "テーマ（主）", "・".join(scen), "友だち追加時は入口テーマ、診断Q1の回答で上書き", "シナリオ（ステップ配信）の振り分け"),
    ("診断", "テーマ（副）", "・".join(scen), "診断Q2の回答／B03（テーマの付いたページを見た）", "段階6（B04）の切り替え先"),
    ("診断", "ペルソナ", "P1・P2", "診断Q3の回答", "P2に差し込み（P2-ADD）"),
    ("診断", "重視", "S03・S04・S05・S06", "診断Q4の回答", "今は配信に使わない（それらのシナリオ不採用）。後で使う"),
    ("診断", "診断回答済み", "あり", "診断の最後の回答", "E-INVを送るか、診断の回答率"),
    ("行動", "クリック", "段階0〜6", "LINE内のリンクをクリック（URLクリック測定）", "B01・B04の判定"),
    ("行動", "LP閲覧", "L01", "KUZENタグ（L01）", "計測"),
    ("行動", "購入ページ閲覧", "W03", "KUZENタグ（W03：URL未確定）", "B02"),
    ("行動", "購入完了", "W04", "KUZENタグ（W04：URL未確定）", "B05（シナリオを止める）"),
    ("状態", "段階6切り替え", "C01・C02・C03", "B04の判定時", "どのテーマに切り替えたかの記録"),
]
sheet("タグ", ["グループ", "タグ", "値", "付けるとき", "使い道"], tags, [8, 16, 22, 44, 44])

# 6 分岐・アクション
rows = []
for b in d["分岐"]:
    s = br_sel.get(b["分岐ID"], {})
    kz, res = "", ""
    if b["分岐ID"] == "B01":
        kz, res = "URLクリック測定 → 次のステップの配信日を翌日20時に", "次に採用している段階を翌日に（段階3・5は飛ばす）"
    if b["分岐ID"] == "B02":
        kz, res = "KUZENタグ（W03のURL）→ 購入ページ閲覧タグ → ステップを移動", "段階5は不採用 → 次に採用している段階6を翌日に送る。W03が空欄のあいだは設定しない"
    if b["分岐ID"] == "B03":
        kz, res = "KUZENタグ（テーマの付いたページ）→ テーマ（副）を足す", "lp_pages にテーマの付いたページがまだない → 今は動かない。W02のコラムにテーマを付けると動く"
    if b["分岐ID"] == "B04":
        kz, res = "段階4の配信前に、クリックタグなしの人を抽出 → 段階6の本文を切り替え", "段階3は不採用のため、判定は段階4の配信前（5日後20時の前）に置き換えた（確認事項）"
    if b["分岐ID"] == "B05":
        kz, res = "KUZENタグ（W04のURL）→ 購入完了タグ → シナリオ停止", "W04が空欄のあいだは自動で止まらない。購入者に配信が続かないよう、別の方法（注文データの取り込み等）を事業者と決める"
    if b["分岐ID"] == "B06":
        kz, res = "ブロックで自動停止", ""
    rows.append((b["分岐ID"], b["きっかけ"], b["動き"], s.get("採用", ""), kz, res))
ws = sheet("分岐", ["分岐ID", "きっかけ", "動き", "採用", "KUZENでの設定", "この案件での扱い"], rows, [8, 28, 40, 6, 46, 60])
for row in ws.iter_rows(min_row=2):
    if row[0].value in ("B02", "B05", "B04", "B03"):
        row[5].fill = WARN

# 7 流入経路（ポップアップ）
rows = []
for i, t in enumerate(pop, 1):
    lt = line_text.get(t, {})
    rows.append((f"POP-{t}", t, TH[t]["テーマ名"], TH[t]["入口の推奨"], lt.get("ポップアップ見出し", ""), lt.get("ボタン", ""), f"ローテーション {i}/{len(pop)}（均等）", f"glamorous-pats_pop_{t.lower()}", lt.get("メモ", "")))
sheet("流入経路", ["流入経路ID", "テーマID", "テーマ名", "入口", "ポップアップ見出し", "ボタン", "出し方", "KUZENの流入経路名（案）", "表現のメモ"], rows, [12, 8, 22, 10, 36, 16, 20, 30, 30])

# 8 計測
rows = []
for p in pages.values():
    u = p["URL"]
    use = {"LP": "LP閲覧の計測", "購入ページ": "B02", "購入完了": "B05"}.get(p["種類"], "リンク先（今は本文では使わない）")
    rows.append((p["ページID"], p["種類"], "" if "要確認" in u else u, "KUZENタグを設置" if p["種類"] in ("LP", "購入ページ", "購入完了") else "設置は任意", use, p["メモ"]))
ws = sheet("計測", ["ページID", "種類", "URL", "KUZENタグ", "使い道", "メモ"], rows, [8, 12, 60, 18, 26, 50])
for row in ws.iter_rows(min_row=2):
    if not row[2].value:
        row[2].fill = WARN

# 9 確認事項
conf_rows = [
    ("事業者に確認", "W03 購入ページのURL", "B02", "空欄のまま進める（ユーザー判断 2026-11-30）。分かったら lp_pages.tsv に入れて作り直す"),
    ("事業者に確認", "W04 購入完了（サンクス）のURL", "B05", "空欄のまま進める。分からないあいだ、購入者を止める別の方法を決める"),
    ("事業者に確認", "KUZENタグをLP・購入ページ・購入完了に置けるか", "計測・B02・B05", "前段の充足判定（LP閲覧・購入完了の計測）"),
    ("事業者に確認", "hPa（足首23・ふくらはぎ20・太もも14）の測定条件", "C02-4", "表現の注意「hPaは測定条件とあわせて示す」。空欄のあいだは C02-4 を配信しない"),
    ("人が確認", "本文の表現（薬機法・景品表示法）", "本文 全部", "特に C02-0（受診の目安）・C02-4・C03-4（ヒップアップ）"),
    ("人が確認", "B04の判定タイミング", "B04", "段階3を送らないため「段階4の配信前までにクリックなし」に置き換えた"),
    ("人が確認", "診断Q2・Q4に「特にない」を足す", "診断", "任意の設問に答えやすくするため（選択TSVにない選択肢）"),
    ("人が確認", "ローテーションの比率", "流入経路", "均等にした。ニーズの差（C01 100・C02 61・C03 8.8）は大きいので、結果を見て変える"),
    ("運用", "15日目以降の配信（月2回まで）", "段階6のあと", "後段の範囲外。段階6のあとの配信は運用で決める"),
]
sheet("確認事項", ["区分", "項目", "対象", "メモ"], conf_rows, [12, 40, 16, 70])

# 10 選択（申し送り）
sheet("選択", head, [[r.get(h, "") for h in head] for r in sel], [10, 10, 8, 40, 50])

# 11 検査
ws = sheet("検査", ["検査", "結果", "メモ"], checks, [46, 8, 60])
for row in ws.iter_rows(min_row=2):
    if row[1].value == "NG":
        row[1].fill = NGF

wb.save(OUT)
ng = [c for c in checks if c[1] == "NG"]
print(f"saved {OUT}  checks={len(checks)} NG={len(ng)}")
for c in ng:
    print("NG", c)
for t in texts:
    if t["検査"] != "OK":
        print(t["本文ID"], t["検査"])
