"""シード候補の採用・必須・経路の起点を、人の確認なしで決めるロジックの試作（検証用）。
使い方: python3 -I seedauto.py 候補.tsv 出力.tsv [起点の数]
候補.tsv の列: 出どころ, 軸, 候補, 検索数, 近い表記, 近い表記の検索数, 要判断（空 or 理由）
"""
import csv, sys, re

def num(x):
    try: return int(float(x))
    except: return None

def toks(w): return [t for t in re.split(r'\s+', w.strip()) if t]

def head_of(w, prod):
    t = toks(w)
    if len(t) > 1: return t[-1]  # 複数の語：最後の語（例：製造 派遣→派遣、gpuサーバー 節税→節税）
    x = w.replace(' ', '')
    hits = [(x.rfind(p), len(p), p) for p in prod if p and p in x]
    return max(hits)[2] if hits else toks(w)[-1]

def run(rows, n_origin=5, vmin=100, prod=()):
    for r in rows:
        v, av = num(r['検索数']), num(r.get('近い表記の検索数', ''))
        # 1) 形を決める：その形にデータがなければ近い表記（データがある方）
        if v is None and av is not None: r['使う形'], r['使う検索数'] = r['近い表記'], av
        else: r['使う形'], r['使う検索数'] = r['候補'], v
    # 2) 同じ形は1つにまとめる（検索数が同じ・出どころの優先：自社＞LP元＞LP言い換え＞補い）
    pri = {'自社': 0, 'LP（元の形）': 1, 'LP（言い換え）': 2, 'カテゴリの補い': 3, '悩みの補い': 4}
    seen = {}
    for r in sorted(rows, key=lambda r: (r['使う検索数'] is None, pri.get(r['出どころ'], 9))):
        k = r['使う形'].replace(' ', '')
        r['重複'] = '' if k not in seen else seen[k]
        seen.setdefault(k, r['候補'])
    # 3) 採用：検索数が下限以上、要判断でない、重複でない。LPの元の形は、その形のまま検索数があるときだけ
    for r in rows:
        ok = (r['使う検索数'] or 0) >= vmin and not r.get('要判断') and not r['重複']
        if r['出どころ'] == 'LP（元の形）' and num(r['検索数']) is None: ok = False
        r['採用'] = '○' if ok else ''
    ad = [r for r in rows if r['採用']]
    # 4) 必須：自社の最大＋中心の軸（検索数があるもの）。悩み・条件は検索数があるので必須にしなくても残る
    own = sorted([r for r in rows if r['出どころ'] == '自社' and r['使う検索数'] is not None and not r['重複']], key=lambda r: -r['使う検索数'])  # 自社は下限未満でも、データがあれば最大の1語を必須・起点にする
    for r in rows: r['必須'] = ''
    if own: own[0]['必須'] = '○'
    for r in ad:
        if r['軸'] == '中心': r['必須'] = '○'
    # 5) 経路の起点（方式：中心と派生）
    for r in rows: r['起点'] = ''
    if own: own[0]['起点'] = '○'
    cen = sorted([r for r in ad if r['軸'] == '中心'], key=lambda r: -r['使う検索数'])
    heads, centers = [], []
    k_center = max(1, (n_origin - 1) // 2)
    for r in cen:
        h = head_of(r['使う形'], prod)  # 中心語の頭（含まれる商品語の最後のもの。なければ最後の語。例：製造 派遣→派遣）
        if any(h in x or x in h for x in heads): continue  # 同じ系統（例：無期雇用派遣は派遣の系統）は中心にしない
        heads.append(h); centers.append(r); r['起点'] = '○'
        if len(centers) == k_center: break
    for c, h in zip(centers, heads):
        der = sorted([r for r in ad if r is not c and r['出どころ'] != '自社' and not r['起点']
                      and h in r['使う形'].replace(' ', '') and r['使う形'].replace(' ', '') != h],
                     key=lambda r: -r['使う検索数'])
        if der: der[0]['起点'] = '○'
    # 6) 起点が足りなければ、採用の語から検索数の多い順に、まだ起点のない軸を埋める
    used = {r['軸'] for r in rows if r['起点']}
    for r in sorted(ad, key=lambda r: -r['使う検索数']):
        if sum(1 for x in rows if x['起点']) >= n_origin: break
        if r['起点'] or r['出どころ'] == '自社' or r['軸'] in used: continue
        r['起点'] = '○（補い）'; used.add(r['軸'])
    return rows

if __name__ == '__main__':
    rows = list(csv.DictReader(open(sys.argv[1], encoding='utf-8'), delimiter='\t'))
    n = int(sys.argv[3]) if len(sys.argv) > 3 else 5
    prod = sys.argv[4].split('／') if len(sys.argv) > 4 else ()
    rows = run(rows, n, prod=prod)
    cols = list(rows[0].keys())
    w = csv.DictWriter(open(sys.argv[2], 'w', encoding='utf-8', newline=''), fieldnames=cols, delimiter='\t', lineterminator='\n')
    w.writeheader(); w.writerows(rows)
