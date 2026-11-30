#!/usr/bin/env python3
"""前の型の選択TSV（前段 30g）を新しい型（前段 30h、lmkit 2026.11.30k 以降）に移す。1回だけ使う。

  python3 -I migrate_sel.py 前段h.json 旧選択.tsv line_links.tsv 出力.tsv

- そのまま移す：ポップアップの出し方・ポップアップ・シナリオ・段階・入口の流れ・分岐・不足
- 設問：Q1＝採用シナリオ、Q2＝ペルソナ（旧Q3）、Q3＝重視・Q4＝悩み（前段 .json の選択肢をすべて採用）。旧Q2（副テーマ）・旧Q4（選び方）は捨てる
- 差し込み：後段 20261130d の決めごと（結果0・悩み1・誘い1・重視4・ペルソナ4＝段階4に寄せた）
- 遷移先：line_links.tsv（採用している段階だけ。メモ＝関心タグ）
"""
import csv, json, sys

js, old, links, out = sys.argv[1:5]
d = json.load(open(js, encoding='utf-8'))
rows = [r for r in csv.DictReader(open(old, encoding='utf-8'), delimiter='\t')]
keep = ('ポップアップの出し方', 'ポップアップ', 'シナリオ', '段階', '入口の流れ', '分岐', '不足')
R = [r for r in rows if r['種類'] in keep and r['種類'] not in ('分岐', '不足')]
scn = [r['ID'] for r in rows if r['種類'] == 'シナリオ' and r['採用'] == '○']
on = {r['ID'] for r in rows if r['種類'] == '段階' and r['採用'] == '○'}
Q = []
for q in d['診断']:
    k = q['キー']
    for o in q['選択肢']:
        if k == 'Q1' and o['ID'] not in scn: continue
        use = '○' if not o.get('使わない理由') else '×'
        memo = f"{q['タグ']}:{o['タグ名']}" + (f"｜根拠 {o['根拠']}" if o.get('根拠') else '')
        Q.append({'種類': '設問', 'ID': f'{k}-{o["ID"]}', '採用': use, '値': o['文'], 'メモ': memo})
R += Q
for q in d['診断']:
    n = sum(1 for r in Q if r['ID'].startswith(q['キー'] + '-') and r['採用'] == '○')
    R.append({'種類': '設問の扱い', 'ID': q['キー'], '採用': 'スキップ' if n <= 1 else '出す', '値': f'選択肢{n}', 'メモ': q['設問']})
slot = {'結果（悩み）': 0, '結果（重視）': 0, '悩み': 1, '誘い': 1, '重視': 4, 'ペルソナ': 4}
for x in d['差し込みの枠']:
    v = slot.get(x['種類'], x['既定の段階'])
    note = '後段 20261130d でペルソナを段階4に寄せた' if x['種類'] == 'ペルソナ' else ''
    R.append({'種類': '差し込み', 'ID': x['種類'], '採用': '○', '値': str(v), 'メモ': x['元'] + ('｜' + note if note else '')})
kan = {p['番号']: p['関心'] for p in d['LPのパーツ'] if p.get('関心')}
for r in csv.DictReader(open(links, encoding='utf-8'), delimiter='\t'):
    k = f"{r['テーマID']}-{r['段階']}"
    if r['テーマID'] not in scn or k not in on: continue
    v = r['遷移先']; n = v[3:] if v.startswith('パーツ') else ''
    R.append({'種類': '遷移先', 'ID': k, '採用': '○', '値': v, 'メモ': f'関心:{kan[n]}' if n in kan else r.get('メモ', '')})
use = {r['ID']: r['採用'] for r in rows if r['種類'] == '分岐'}
R += [{'種類': '分岐', 'ID': b['分岐ID'], '採用': use.get(b['分岐ID'], '○'), '値': b['動き'], 'メモ': b['きっかけ']} for b in d['分岐']]
R += [r for r in rows if r['種類'] == '不足']
with open(out, 'w', encoding='utf-8', newline='') as f:
    w = csv.DictWriter(f, ['種類', 'ID', '採用', '値', 'メモ'], delimiter='\t', lineterminator='\n')
    w.writeheader(); [w.writerow({k: r.get(k, '') for k in w.fieldnames}) for r in R]
print('rows', len(R), 'saved', out)
