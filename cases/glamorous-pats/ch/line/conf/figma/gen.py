import json, sys
d = json.load(open('/home/claude/work/routes.json'))
tpl = r'''
const R = __DATA__; const Y = __Y__;
await Promise.all(['Regular','Medium','Bold'].map(s=>figma.loadFontAsync({family:'Noto Sans JP',style:s})));
const F=s=>({family:'Noto Sans JP',style:s});
const rgb=h=>({r:parseInt(h.slice(1,3),16)/255,g:parseInt(h.slice(3,5),16)/255,b:parseInt(h.slice(5,7),16)/255});
const solid=(h,o)=>[o===undefined?{type:'SOLID',color:rgb(h)}:{type:'SOLID',color:rgb(h),opacity:o}];
function txt(c,size,style,color,w){const t=figma.createText();t.fontName=F(style);t.fontSize=size;t.characters=c;t.fills=solid(color);t.lineHeight={unit:'PERCENT',value:150};if(w){t.textAutoResize='HEIGHT';t.resize(w,t.height);}return t;}
function al(dir,props){const f=figma.createAutoLayout(dir);f.fills=[];if(props)f.set(props);return f;}
const [cTop,cBot,cBub,cUser,cChipD,cChipS,cPop,cLab,cSkip]=await Promise.all(['2:3','2:10','2:15','2:24','2:27','2:29','2:32','2:38','2:41'].map(i=>figma.getNodeByIdAsync(i)));
for(const c of [cTop,cBot,cBub,cUser,cChipD,cChipS,cPop,cLab,cSkip]) if(!c||c.type!=='COMPONENT') throw new Error('component missing');
const wrap=al('VERTICAL',{name:'シナリオ '+R.theme+' '+R.name,itemSpacing:20,paddingLeft:40,paddingRight:40,paddingTop:32,paddingBottom:40,cornerRadius:24});
wrap.fills=solid('#FFFFFF');wrap.strokes=solid('#D0D7E2');wrap.strokeWeight=1;wrap.x=0;wrap.y=Y;
wrap.appendChild(txt('シナリオ '+R.theme+'｜'+R.name+'｜入口：'+R.entry,26,'Bold','#1F3A5F'));
const row=al('HORIZONTAL',{name:'Flow',itemSpacing:14,counterAxisAlignItems:'MIN'});wrap.appendChild(row);
function phoneChat(){const p=al('VERTICAL',{name:'Phone',cornerRadius:28,clipsContent:true});p.counterAxisSizingMode='FIXED';p.resize(375,812);p.primaryAxisSizingMode='AUTO';p.minHeight=812;p.fills=solid('#8CABD9');p.strokes=solid('#222222');p.strokeWeight=6;
 const t=cTop.createInstance();p.appendChild(t);t.layoutSizingHorizontal='FILL';
 const c=al('VERTICAL',{name:'Content',paddingLeft:12,paddingRight:12,paddingTop:16,paddingBottom:16,itemSpacing:14});p.appendChild(c);c.layoutSizingHorizontal='FILL';c.layoutGrow=1;
 const b=cBot.createInstance();p.appendChild(b);b.layoutSizingHorizontal='FILL';return [p,c];}
function botMsg(c,m,time){const i=cBub.createInstance();i.setProperties({'Body#2:0':m.text||' ','Has Button#2:2':!!m.btn,'Button#2:1':m.btn||' ','Time#2:3':time});c.appendChild(i);return i;}
const timeOf=lbl=>lbl.includes('友だち追加直後')||lbl.startsWith('診断')||lbl.includes('診断')?'追加直後':'20:00';
let n=0;const made=[];
for(const s of R.screens){
 if(n>0){const a=txt('→',28,'Bold','#9AA9BD');row.appendChild(a);}
 n++;
 if(s.kind==='skip'){const k=cSkip.createInstance();k.setProperties({'Title#2:12':s.label,'Meta#2:13':s.meta});row.appendChild(k);made.push(k.id);continue;}
 const card=al('VERTICAL',{name:s.label,itemSpacing:12});row.appendChild(card);
 const lab=cLab.createInstance();lab.setProperties({'Title#2:10':s.label,'Meta#2:11':s.meta});card.appendChild(lab);
 if(s.alt){lab.fills=solid('#B35A00');}
 const notes=[];
 if(s.kind==='popup'){
  const p=figma.createFrame();p.name='Phone';p.resize(375,812);p.cornerRadius=28;p.clipsContent=true;p.fills=solid('#FFFFFF');p.strokes=solid('#222222');p.strokeWeight=6;card.appendChild(p);
  const blocks=[['#EFE7E1',0,0,375,300],['#E6E6E6',24,330,327,22],['#E6E6E6',24,366,260,22],['#F2EDEA',24,410,327,180],['#E6E6E6',24,610,300,22]];
  for(const b of blocks){const r=figma.createRectangle();r.fills=solid(b[0]);r.x=b[1];r.y=b[2];r.resize(b[3],b[4]);r.cornerRadius=b[1]?6:0;p.appendChild(r);}
  const lt=txt('グラマラスパッツ 特設LP（イメージ）',14,'Bold','#7A6A60');lt.x=24;lt.y=130;p.appendChild(lt);
  const ov=figma.createRectangle();ov.name='Overlay';ov.resize(375,812);ov.fills=solid('#000000',0.5);p.appendChild(ov);
  const pop=cPop.createInstance();pop.setProperties({'Head#2:8':s.head,'Button#2:9':s.btn});p.appendChild(pop);pop.x=30;pop.y=Math.round((812-pop.height)/2);
  const x=txt('×',22,'Bold','#FFFFFF');p.appendChild(x);x.x=318;x.y=pop.y-40;
  made.push(p.id);
 } else {
  const [p,c]=phoneChat();card.appendChild(p);made.push(p.id);
  if(s.kind==='quiz'){
   botMsg(c,{text:s.q},'追加直後');
   const chips=al('HORIZONTAL',{name:'QuickReplies',itemSpacing:8,counterAxisSpacing:8});chips.layoutWrap='WRAP';c.appendChild(chips);chips.layoutSizingHorizontal='FILL';
   const opts=s.opts.slice();if((s.meta||'').includes('特にない'))opts.push('特にない');
   for(const o of opts){const sel=s.selected.includes(o);const ch=(sel?cChipS:cChipD).createInstance();ch.setProperties({'Label#2:5':o});chips.appendChild(ch);}
   if(s.selected.length){const u=cUser.createInstance();u.setProperties({'Body#2:4':s.selected[0]});c.appendChild(u);u.layoutSizingHorizontal='FILL';}
  } else {
   const time=s.label.startsWith('段階0')?'追加直後':'20:00';
   for(const m of s.msgs){botMsg(c,m,time);notes.push(m.id+(m.url?'｜リンク先 '+m.url:'')+(m.check&&m.check!=='OK'?'｜検査 '+m.check:''));}
  }
 }
 if(notes.length){const nb=al('VERTICAL',{name:'Notes',paddingLeft:12,paddingRight:12,paddingTop:8,paddingBottom:8,itemSpacing:4,cornerRadius:8});
  const warn=notes.some(x=>x.includes('検査'));nb.fills=solid(warn?'#FFF2CC':'#F3F5F8');card.appendChild(nb);nb.layoutSizingHorizontal='FILL';
  for(const t of notes){const tt=txt(t,11,'Regular','#333333',351);nb.appendChild(tt);}}
}
return {wrapId:wrap.id,screens:R.screens.length,made:made.length,size:[Math.round(wrap.width),Math.round(wrap.height)]};
'''
for i, r in enumerate(d['routes']):
    code = tpl.replace('__DATA__', json.dumps(r, ensure_ascii=False)).replace('__Y__', str(220 + i * 1250))
    open(f'/home/claude/work/route_{r["theme"]}.js', 'w').write(code)
    print(r['theme'], len(code.encode()))
