import csv,sys,re
conf=sys.argv[1]; src=sys.argv[2]; out=sys.argv[3]
case={r['項目']:r['内容'] for r in csv.DictReader(open(conf+'/case.tsv',encoding='utf-8'),delimiter='\t')}
sp=lambda s:[t for t in (s or '').split('／') if t and not t.startswith(('re:','='))]
core=set(sp(case.get('商品語'))+sp(case.get('カテゴリ語'))+sp(case.get('商品に関わる語')))
purp=set(sp(case.get('目的語')))
try:
  for r in csv.DictReader(open(conf+'/tags.tsv',encoding='utf-8'),delimiter='\t'):
    if r['区分']=='こだわり条件': core|=set(sp(r['判定語']))
    if r['区分']=='悩み': purp|=set(sp(r['判定語']))
except FileNotFoundError: pass
neg=[]
for r in csv.DictReader(open(conf+'/rules.tsv',encoding='utf-8'),delimiter='\t'):
  if '対象外' in r['判定'] or r['判定']=='要確認':
    neg+= [(t,r['ルール']) for t in sp(r['判定語'])]
src_rows=list(csv.DictReader(open(src,encoding='utf-8'),delimiter='\t'))
for r in src_rows:
  if r['出どころ']=='LP（元の形）' and r['軸'] in('種類','選び方'): core.add(r['候補'])
rows=[]
for r in src_rows:
  w=r['候補'].replace(' ','')
  why=''
  hit=[n for t,n in neg if t.replace(' ','') in w]
  if hit: why='⑤ルール：'+hit[0]
  elif r['出どころ']!='自社':
    has=lambda S:any(p.replace(' ','') in w for p in S)
    if r['軸']=='悩み':
      if not (has(core) or has(purp)): why='悩みの軸で、商品・目的の語を含まない'
    elif not has(core): why='商品・カテゴリ・条件の語を含まない'
  rows.append({'出どころ':r['出どころ'],'軸':r['軸'],'候補':r['候補'],'検索数':r['検索数（月）'] if r['検索数（月）']!='データなし' else '','近い表記':r['近い表記'],'近い表記の検索数':r['近い表記の検索数'] if r['近い表記の検索数'] not in('データなし',) else '','要判断':why,'人の案_採用':r['採用の案'],'人の案_必須':r['必須の案']})
w=csv.DictWriter(open(out,'w',encoding='utf-8',newline=''),fieldnames=list(rows[0]),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(rows)
