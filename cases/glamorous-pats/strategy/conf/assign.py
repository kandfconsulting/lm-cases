"""戦略判断：決めた戦略（strategies_*.tsv）とテーマの施策機会から、戦略×施策の割当（strategy_channel_*.tsv）を作る。
使い方: python3 -I assign.py <page_data.json> <strategies.tsv> <出力strategy_channel.tsv> [<出力page_data.json>]
ルール（2026-11-29 の判断）:
- 戦略に入れたテーマの施策機会のうち、O5（商品の改善）を除き、テーマ規模の10%以上のものと、O3（比較で選ばれる）はすべて入れる（各戦略にO3を持たせる）。
- 施策ごとの役割は工程06の初期適性から：◎＝主、○＝補助、△＝候補（07で読む）、－は行を作らない。
- 遷移先：O2で LP の適性が「新しいページ」なら 新しい情報ページ、LPの適性が－ならLPを使わない、それ以外は 今のLP。
- hPa（段階圧）は戦略1と2の両方で使い、言い方を分ける（hpa_say）。
"""
import sys, json, csv
pd_path, st_path, out = sys.argv[1], sys.argv[2], sys.argv[3]
out_pd = sys.argv[4] if len(sys.argv) > 4 else None
D = json.load(open(pd_path))
rows = list(csv.DictReader(open(st_path), delimiter="\t"))
th = {t["id"]: t for t in D["themes"]}
CH = ["SEM", "SEO", "AIO", "SNS・Display", "LP・LPO", "商品企画"]
ROLE = {"◎": "主", "○": "補助", "△": "候補（07で読む）"}
STAGE = {"O1": "解決手段の認知", "O2": "理解・不安の解消", "O3": "比較で選ばれる", "O4": "購入の後押し"}
HPA = {"1": "数値で比べる（足首23〜ウエスト4hPaを他社と並べる）",
       "2": "むくみへの効き方として説明する（足首から上へ段階的に弱める理由）"}

strat = {}
for r in rows:
    if r["区分"] == "重点" and r["戦略番号"]:
        s = strat.setdefault(r["戦略番号"], dict(name=r["戦略名"], order=r["順番"], themes=[]))
        s["themes"].append(r["theme_id"])

out_rows, assign = [], []
for no, s in sorted(strat.items(), key=lambda kv: int(kv[1]["order"])):
    for tid in s["themes"]:
        t = th[tid]
        for o in t["opps"]:
            if o["type"] == "O5": continue
            main = o["size"] >= t["size"] * 0.1
            if not (main or o["type"] == "O3"): continue
            why = "テーマ規模の10%以上" if main else "各戦略にO3を持たせる（判断）"
            lp = str(o["apt"].get("LP・LPO", ""))
            dest = ("新しい情報ページ" if (o["type"] == "O2" and "新しいページ" in lp)
                    else "LPを使わない（記事・AI回答・SNSで知らせる）" if lp.startswith("－") else "今のLP")
            for c in CH:
                v = str(o["apt"].get(c, "－"))
                role = ROLE.get(v[:1])
                if not role: continue
                rec = dict(戦略番号=no, 戦略名=s["name"], 順番=s["order"], theme_id=tid, テーマ=t["name"],
                           施策機会ID=o["id"], 変化の型=f'{o["type"]} {STAGE[o["type"]]}', 施策機会規模=o["size"],
                           施策=c, 初期適性=v, 役割=role, 遷移先=dest, 入れた理由=why,
                           hPaの言い方=HPA.get(no, "") if any("hPa" in w["w"] for w in t.get("weapons", [])) else "",
                           自社適合性=o["fit"])
                out_rows.append(rec)
            assign.append(dict(no=no, theme=tid, opp=o["id"], type=o["type"], size=o["size"], dest=dest, why=why,
                               ch={c: str(o["apt"].get(c, "－")) for c in CH}))

head = list(out_rows[0].keys())
with open(out, "w", newline="") as f:
    w = csv.DictWriter(f, head, delimiter="\t", lineterminator="\n"); w.writeheader(); w.writerows(out_rows)
if out_pd:
    D["assign"] = assign
    D["hpa_say"] = HPA
    json.dump(D, open(out_pd, "w"), ensure_ascii=False)
print(len(out_rows), "行", len(assign), "施策機会")
for a in assign: print(a["no"], a["opp"], a["size"], a["dest"], a["why"], {k: v for k, v in a["ch"].items() if v != "－"})
