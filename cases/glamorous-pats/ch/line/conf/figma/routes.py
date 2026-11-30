import json, re, sys
import openpyxl
wb = openpyxl.load_workbook(sys.argv[1])
def rows(name):
    ws = wb[name]; it = ws.iter_rows(values_only=True); h = next(it)
    return [dict(zip(h, r)) for r in it]
body = {r["本文ID"]: r for r in rows("本文")}
sch = rows("配信スケジュール"); tok = rows("友だち特典"); pops = rows("流入経路")
def b(i, **k):
    r = body[i]; d = dict(id=i, text=(r["本文（吹き出し）"] or ""), btn=r["ボタン"] or "", url=r["URL"] or "", check=r["検査"])
    d.update(k); return d
Q = {}
for r in tok:
    if r["区分"] == "診断":
        Q.setdefault(r["ID・設問"], {"q": r["入口・設問"], "fmt": r["本文ID・回答形式"], "opts": []})["opts"].append((r["流れ・選択肢"], r["付与するタグ"]))
routes = []
for p in pops:
    t = p["テーマID"]; e = p["入口"]; S = []
    S.append(dict(kind="popup", label="LP＋ポップアップ", meta=f"{p['流入経路ID']}｜{p['出し方']}｜流入経路名 {p['KUZENの流入経路名（案）']}", head=p["ポップアップ見出し"], btn=p["ボタン"]))
    if e == "診断":
        S.append(dict(kind="chat", label="段階0 友だち追加直後", meta="入口：診断｜タグ 入口テーマ＝%s" % t, msgs=[b("E-DIAG")]))
        qs = ["Q1", "Q2", "Q3", "Q4"] if t == "C01" else ["Q1"]
        q1sel = None
        for q in qs:
            sel = [o for o, tg in Q[q]["opts"] if tg.endswith("＝" + t)] if q in ("Q1", "Q2") else []
            if q == "Q1": q1sel = sel[0] if sel else None
            S.append(dict(kind="quiz", label=f"診断 {q}", meta=f"{Q[q]['fmt']}｜タグ {Q[q]['opts'][0][1].split('＝')[0]}", q=Q[q]["q"], opts=[o for o, _ in Q[q]["opts"]], selected=(sel[:1] if q == "Q1" else [])))
        if t != "C01":
            S[-1]["meta"] += "｜Q2〜Q4はC01と同じ"
        r = b("R-DIAG"); r["text"] = r["text"].replace("{Q1の答え}", q1sel or "")
        S.append(dict(kind="chat", label="段階0 診断の結果→答える", meta=f"テーマ（主）＝{t} に上書き", msgs=[r, b(f"{t}-0")]))
    else:
        S.append(dict(kind="chat", label="段階0 友だち追加直後", meta="入口：不安Q&A｜タグ 入口テーマ＝%s" % t, msgs=[b("E-QA"), b(f"{t}-0")]))
        S.append(dict(kind="chat", label="段階0 診断への誘い（任意）", meta="答えなくても%sのまま進む" % t, msgs=[b("E-INV")]))
    for r in sch:
        if r["テーマID"] != t or r["段階"] == 0: continue
        if r["扱い"] != "配信":
            S.append(dict(kind="skip", label=f"段階{r['段階']} {r['目的']}", meta="送らない（次の段階へ進む）"))
            continue
        n = r["段階"]
        if n == 6:
            S.append(dict(kind="chat", label=f"段階6 後追い（既定）", meta=f"{r['配信日（友だち追加から）']}｜自分のテーマ", msgs=[b(f"F-{t}")]))
            m = re.search(r"なければ ([CS]\d\d) に切り替え", r["配信条件（セグメント）"])
            if m:
                S.append(dict(kind="chat", label="段階6 後追い（B04で切り替え）", meta=f"段階4の配信までにクリックなし→Q2の副テーマ。Q2なしなら {m.group(1)}", msgs=[b(f"F-{m.group(1)}")], alt=True))
        else:
            S.append(dict(kind="chat", label=f"段階{n} {r['目的']}", meta=f"{r['配信日（友だち追加から）']}｜{r['本文ID']}", msgs=[b(r["本文ID"])]))
    routes.append(dict(theme=t, name=p["テーマ名"], entry=e, screens=S))
br = [dict(id=r["分岐ID"], k=r["きっかけ"], m=r["動き"], c=r["この案件での扱い"] or "") for r in rows("分岐")]
cf = [dict(k=r["区分"], i=r["項目"], t=r["対象"]) for r in rows("確認事項")]
json.dump(dict(routes=routes, branches=br, confirm=cf), open(sys.argv[2], "w"), ensure_ascii=False)
for rt in routes: print(rt["theme"], len(rt["screens"]), [s["label"] for s in rt["screens"]])
