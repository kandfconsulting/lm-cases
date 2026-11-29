"""REPORT 03 用：p2・p3・p4 の出力からページの数字を抜き出し、テーマを仕分ける。
使い方: python3 -I extract.py <案件フォルダ> <出力data.json>"""
import sys, json, glob, pandas as pd
case, out = sys.argv[1], sys.argv[2]
g = lambda p: sorted(glob.glob(f"{case}/{p}"))[-1]
f2, f3, f4 = g("p2/ペルソナCEP_*.xlsx"), g("p3/照合_訴求_*.xlsx"), g("p4/施策機会DB_*.xlsx")

opp = pd.read_excel(f4, "施策機会一覧")
unk = pd.read_excel(f4, "未対応ニーズ")
grow = pd.read_excel(f2, "CEPの伸び")
idx = pd.read_excel(f2, "CEPの伸び_グラフ")
reach = pd.read_excel(f2, "CEPの到達率")
cls = pd.read_excel(f3, "基本フローの分類", nrows=11)
cond = pd.read_excel(f3, "基本フローの分類", skiprows=13)
cond.columns = ["テーマID","テーマ名","条件ID","条件","種類","自社","比較の区分","LP対応","分類","差別化の余地"]
tl = pd.read_excel(f3, "テーマ一覧")
pers = pd.read_excel(f2, "ペルソナ一覧")

# テーマの規模（施策機会一覧のテーマ規模＝紐づくKWの月間検索数）
size = {}
for _, r in opp.iterrows(): size[r["テーマID"]] = int(r["テーマ規模"])
for _, r in unk.iterrows(): size.setdefault(r["テーマID"], int(r["規模"]))
names = dict(zip(grow["ID"], grow["名前"]))
judge = dict(zip(grow["ID"], grow["判定"]))
cagr = dict(zip(grow["ID"], grow["年平均成長率（3年）"]))
matched = list(cls["テーマID"])

# 手順1：仕分け（規模上位30%＝照合済みテーマ数×0.3 を切り上げ、または伸びの判定が「拡大」）
import math
ranked = sorted(matched, key=lambda t: -size[t])
top_n = math.ceil(len(matched) * 0.3)
top = set(ranked[:top_n])
themes = []
for t in sorted(size, key=lambda t: -size[t]):
    c = cls[cls["テーマID"] == t]
    k = cond[cond["テーマID"] == t]
    row = dict(id=t, name=names.get(t), size=size[t], judge=judge.get(t), cagr=round(float(cagr.get(t, 0)), 3))
    if t not in matched:
        row.update(cls="保留", why="照合していない（工程05の対象外）")
    else:
        c = c.iloc[0]
        row.update({kk: int(c[kk]) for kk in ["守る","すぐ打てる","商品課題","要確認","差別化の余地"]})
        row["diff"] = list(k[k["比較の区分"] == "差別化の候補"]["条件"])
        row["blank"] = list(k[k["比較の区分"] == "共通の空白"]["条件"])
        row["product_issue"] = list(k[k["分類"] == "商品課題"]["条件"])
        actionable = c["すぐ打てる"] + c["差別化の余地"] > 0
        if (t in top or judge.get(t) == "拡大") and actionable and c["商品課題"] == 0:
            row.update(cls="重点", why=("検索数が上位" if t in top else "") + ("・伸びが拡大" if judge.get(t) == "拡大" else ""))
        elif c["商品課題"] > 0:
            row.update(cls="商品課題", why="今の商品では応えられない条件がある：" + "／".join(row["product_issue"]))
        else:
            row.update(cls="維持", why="規模が小さく伸びも縮小・並み。今のLPで受けている条件を守る")
    r = reach[reach["ID"] == t]
    if len(r):
        r = r.iloc[0]
        row.update(paths=int(r["経路本数（テーマを通る）"]), own=int(r["自社に届く"]),
                   comp_only=float(r["競合だけに届く割合（自社の取りこぼし）"]),
                   first_brands=None if pd.isna(r["最初に届くブランド（上位3・本数）"]) else r["最初に届くブランド（上位3・本数）"])
    else:
        row.update(paths=None, own=None, comp_only=None, first_brands=None)
    themes.append(row)

# 施策機会（ID・型・規模・直接KW・適性・注意）
chan = ["SEM","SEO","AIO","SNS・Display","LP・LPO","商品企画"]
opps = []
for _, r in opp.iterrows():
    opps.append(dict(id=r["施策機会ID"], theme=r["テーマID"], type=r["変化の型"], size=int(r["施策機会規模（紐づくKWの検索数）"]),
        direct=int(r["うち直接のKWの検索数"]), fit=r["自社適合性"], now=r["現在の状態"], ideal=r["理想の状態"],
        barrier=r["消費者側の阻害要因"], point=r["提供情報（訴求ポイント）"], caution=r["表現の注意"], conf=r["現在の状態の確度"],
        apt={c: (r[f"初期適性_{c}"] if not pd.isna(r[f"初期適性_{c}"]) else "－") for c in chan}, rank=int(r["06での順位"])))

data = dict(
    sources=dict(p2=f2.split("/")[-1], p3=f3.split("/")[-1], p4=f4.split("/")[-1]),
    rule=dict(top_n=top_n, matched=len(matched)),
    themes=themes, opps=opps,
    growth_index=idx.to_dict("records"),
    growth_all=dict(cagr=round(float(cagr["ALL"]),3), yoy=round(float(grow[grow.ID=="ALL"]["前年比（直近12か月）"].iloc[0]),3)),
    persona=pers[["ペルソナ","名前","有効な検索数に対する割合"]].to_dict("records"),
    unknown=unk.astype(object).where(unk.notna(), None).to_dict("records"),
    counts=dict(opps=len(opp), unknown_price=int((unk["区分"]=="要確認").sum()), unmatched=int((unk["区分"]=="未照合").sum()),
                reach_unmeasured=[t["id"] for t in themes if t["paths"] is None and t["id"] in matched]),
    appeal=tl[["テーマID","訴求ポイント"]].to_dict("records"),
)
json.dump(data, open(out, "w"), ensure_ascii=False, indent=1, default=str)
for t in themes: print(t["id"], t["name"], t["size"], t["judge"], t["cls"], t.get("why"), t["own"], t["comp_only"])
print(data["counts"], data["growth_all"])
