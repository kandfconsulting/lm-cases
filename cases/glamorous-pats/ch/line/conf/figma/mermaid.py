import re, sys, openpyxl
wb = openpyxl.load_workbook(sys.argv[1])
def rows(n):
    it = wb[n].iter_rows(values_only=True); h = next(it); return [dict(zip(h, r)) for r in it]
M = rows('メッセージ'); I = rows('差し込み吹き出し'); B = rows('分岐'); P = rows('ポップアップ'); D = rows('診断アンケート')
anc = lambda u: re.sub(r'#【要設定：パーツ(\d+)】', r'#gp-p\1', u or '')
def short(u):
    m = re.search(r'#gp-p\d+', u); return ('LP' + m.group(0)) if m else ('LPトップ' if u.startswith('http') else u)
q = lambda s: (s or '').replace('"', "'")
out = {}
# 1 入口と診断
L = ['flowchart LR', 'pop{"ポップアップ（3テーマをローテーション）"}']
for p in P:
    t = p['テーマ'].split()[0]; e = p['入口']
    L.append(f'pop -->|"{t}"| pp{t}["{p["ポップアップID"]}：{q(p["見出し（22字以内）"])}"]')
    L.append(f'pp{t} --> ln{t}(["友だち追加 {p["友だち追加先（流入経路）"]}　タグ 入口:{e}／テーマ:{t}"])')
for m in M:
    if m['段階'] == '0' and m['入口'] in ('診断', '不安Q&A') and not m['メッセージID'].endswith('_inv'):
        t = m['テーマ']; L.append(f'ln{t} --> m0{t}["{m["メッセージID"]}（{m["ボタン"]}）"]')
L.append('m0C02 -->|"Q&Aを見る"| qC02["Q-C02 Q&Aカード（LINE内）"]')
L.append('qC02 --> inv["m0_qa_c02_inv 診断へ誘う（任意）"]')
L.append('inv -.->|"答えない"| keepC02(["テーマ:C02 のまま段階1へ"])')
L.append('inv -->|"診断する"| q1')
L.append('m0C01 --> q1{"Q1 いちばん気になること"}'); L.append('m0C03 --> q1')
q1 = [d for d in D if str(d['設問']).startswith('Q1')]
for d in q1:
    t = d['付けるタグ'].split(':')[1]
    L.append(f'q1 -->|"{q(d["選択肢（ボタン）"])}"| q2{t}["テーマ:{t} に上書き"]')
    L.append(f'q2{t} --> qs{t}["Q2 ペルソナ → Q3 重視 → Q4 悩み のタグ"]')
    r = next(m for m in M if m['入口'] == '診断結果' and m['テーマ'] == t)
    L.append(f'qs{t} --> r{t}["{r["メッセージID"]} 診断結果 → {r["遷移先ID"]}"]')
    L.append(f'r{t} -.->|"ペルソナ:P2"| p2{t}["ins_P2safe 医師・助産師に相談"]')
    L.append(f'r{t} --> go{t}(["シナリオ {t} の段階1へ"])')
L.append('style pop fill:#FFECBD,stroke:#FFC943'); L.append('style q1 fill:#FFECBD,stroke:#FFC943')
out['1'] = '\n'.join(L)
# 2 シナリオ
L = ['flowchart LR']
ins = {'1': [], '4': [], '6': []}
for i in I:
    for part in str(i['送るタイミング']).split('／'):
        m = re.match(r'(C\d\d)：段階(\d)', part)
        if m and m.group(1) == 'C01': ins.setdefault(m.group(2), []).append(f"{i['ID']}（{i['送る条件（タグ）']}）")
B04 = next(b for b in B if b['分岐ID'] == 'B04')['この案件での扱い']
sw = dict(re.findall(r'(C\d\d)：段階\d+の配信前に判定→([^・]+)', B04))
for t in ['C01', 'C02', 'C03']:
    L.append(f'subgraph s{t} ["シナリオ {t}"]')
    ms = sorted([m for m in M if m['テーマ'] == t and m['入口'] == '全入口'], key=lambda m: int(m['段階']))
    prev = None
    for m in ms:
        n = m['段階']; nid = f'{t.lower()}s{n}'
        L.append(f'{nid}["段階{n} {m["配信日"]}　{m["メッセージID"]}　ボタン→{short(anc(m["リンク"]))}"]')
        if prev:
            lab = {'2': '日数、またはクリックで翌日（B01）', '4': 'あり・なしとも（段階3は送らない）', '6': '段階5は送らない'}.get(n, '日数、またはクリックで翌日（B01）')
            L.append(f'{prev} -->|"{lab}"| {nid}')
        if n == '2': L.append(f'{nid} --> {t.lower()}b04{{"B04 段階4の前までにクリックあり？"}}'); prev = f'{t.lower()}b04'; continue
        prev = nid
    L.append('end')
    L.append(f'{t.lower()}b04 -->|"なし"| {t.lower()}sw["段階6を {sw.get(t, "").replace("自分のテーマのまま", "自分のテーマ")} の本文に切り替え"]')
    L.append(f'{t.lower()}sw -.-> {t.lower()}s6')
for t in ['C01', 'C02', 'C03']:
    for n, k in [('1', 'n'), ('4', 'c'), ('6', 'p')]:
        L.append(f'{t.lower()}s{n} -.-> ins{k}{t}["差し込み（{ {"n":"Q4 悩み","c":"Q3 重視","p":"Q2 ペルソナ"}[k] }のタグ）"]')
L.append('style sC01 fill:#C2E5FF,stroke:#3DADFF'); L.append('style sC02 fill:#C6FAF6,stroke:#5AD8CC'); L.append('style sC03 fill:#DCCCFF,stroke:#874FFF')
out['2'] = '\n'.join(L)
# 3 分岐
L = ['flowchart LR']
st = {'B01': ('動く', '#CDF4D3', '#66D575'), 'B04': ('動く', '#CDF4D3', '#66D575'), 'B06': ('動く', '#CDF4D3', '#66D575'),
      'B02': ('URL待ち（W03）', '#FFECBD', '#FFC943'), 'B05': ('URL待ち（W04）', '#FFECBD', '#FFC943'), 'B03': ('動かない', '#FFCDC2', '#FF7556')}
for b in B:
    i = b['分岐ID'].lower(); s, f, k = st[b['分岐ID']]
    L.append(f'{i}t[/"{b["分岐ID"]} {q(b["きっかけ"])}"/] --> {i}a["{q(b["動き"])}"] --> {i}s(["{s}"])')
    L.append(f'style {i}s fill:{f},stroke:{k}')
L.append('anc{{"仮のアンカー #gp-pN を設定"}} -->|"着地位置が変わるだけ"| b01t & b04t')
L.append('anc -.->|"アンカーにテーマを付け、KUZENタグが#を読むなら"| b03t')
out['3'] = '\n'.join(L)
for k, v in out.items(): open(f'/home/claude/work/mm{k}.txt', 'w').write(v)
print(out['1']); print('-----'); print(out['2']); print('-----'); print(out['3'])
