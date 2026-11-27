'use strict';
const $=id=>document.getElementById(id);
let lang=localStorage.getItem('lang')||'pt', latest=null, series=[];
const tr=(pt,en)=>lang==='pt'?pt:en;
function bars(id,data){$(id).replaceChildren(...data.map(([k,v,max,display])=>{const n=node('div','','barrow'), row=node('div','','row');row.append(node('span',k),node('strong',display??fmt(v)));n.append(row);if(Number.isFinite(v)&&Number.isFinite(max)&&max>0){const p=document.createElement('progress');p.max=max;p.value=Math.min(max,Math.max(0,v));p.setAttribute('aria-label',k);n.append(p);}return n;}));}
const fmt=(v,d=1)=>Number.isFinite(v)?v.toLocaleString(lang==='pt'?'pt-BR':'en-US',{maximumFractionDigits:d}):'—';
function node(tag,text,cls){const n=document.createElement(tag);n.textContent=text;if(cls)n.className=cls;return n;}
function rows(id,data){$(id).replaceChildren(...data.map(([k,v])=>{const n=node('div','','row');n.append(node('span',k),node('strong',v));return n;}));}
function duration(n){if(!Number.isFinite(n))return '—';return [Math.floor(n/86400)+'d',Math.floor(n%86400/3600)+'h',Math.floor(n%3600/60)+'m'].join(' ');}
function render(){
 if(!latest)return;
 const {stats:s,rates:r,metadata:m,stale}=latest;
 $('state').textContent=(stale?(lang==='pt'?'Dados antigos':'Stale'):(lang==='pt'?'Coleta ativa':'Collecting'))+' · '+new Date(latest.ts*1000).toLocaleTimeString();
 const cards=[['QPS',fmt(r['total.num.queries'],2)],['Cache hit %',fmt(r.hit_ratio,2)],['SERVFAIL %',fmt(r.servfail_pct,3)],[lang==='pt'?'Latência acumulada':'Lifetime latency',fmt(s['total.recursion.time.avg']*1000)+' ms']];
 $('cards').replaceChildren(...cards.map(([k,v])=>{const n=node('article','','metric');n.append(node('small',k),node('strong',v));return n;}));
 const o=m.options||{};
 const cache=(label,key,opt,bytes)=>{const v=s[key],max=Number(o[opt]),unit=bytes?1048576:1;return [label,v,max,fmt(v/unit)+' / '+fmt(max/unit)+(bytes?' MiB':'')];};
 bars('caches',[cache('Message','mem.cache.message','msg-cache-size',true),cache('RRset','mem.cache.rrset','rrset-cache-size',true),cache('Infrastructure','infra.cache.count','infra-cache-numhosts',false),['Key',s['key.cache.count'],null,fmt(s['key.cache.count'],0)]]);
 const total=s['total.num.queries'];
 bars('types',Object.entries(s).filter(([k])=>k.startsWith('num.query.type.')).sort((a,b)=>b[1]-a[1]).map(([k,v])=>[k.split('.').pop(),v,total,fmt(v,0)]));
 rows('protocols',[[tr('IPv4 (derivado)','IPv4 (derived)'),fmt(Number.isFinite(s['num.query.ipv6'])?total-s['num.query.ipv6']:NaN,0)],['IPv6',fmt(s['num.query.ipv6'],0)],['TCP',fmt(s['num.query.tcp'],0)],['TLS',fmt(s['num.query.tls'],0)],['HTTPS',fmt(s['num.query.https'],0)],...Object.entries(s).filter(([k])=>k.startsWith('num.answer.rcode.')).map(([k,v])=>[k.split('.').pop(),fmt(v,0)])]);
 rows('threads',[[tr('Uptime (segundos)','Uptime (seconds)'),duration(s['time.up'])],[tr('Latência mediana','Median latency'),fmt(s['total.recursion.time.median']*1000)+' ms'],...Object.entries(s).filter(([k])=>/^thread\d+\.(num\.queries|num\.cachehits|requestlist\.current\.all|num\.queries_timed_out)$/.test(k)).map(([k,v])=>[k,fmt(v,0)]),['Prefetch',fmt(s['total.num.prefetch'],0)],['Discard timeout',fmt(s['total.num.queries_discard_timeout'],0)]]);
 const hist=Object.entries(s).filter(([k,v])=>k.startsWith('histogram.')&&v>0);const hmax=Math.max(1,...hist.map(x=>x[1]));
 bars('histogram',hist.map(([k,v])=>{const a=k.split('.');const ms=(sec,us)=>Number(sec)*1000+Number(us)/1000;return [fmt(ms(a[1],a[2]),3)+'–'+fmt(ms(a[4],a[5]),3)+' ms',v,hmax,fmt(v,0)];}));
 rows('errors',[['DNSSEC secure',fmt(s['num.answer.secure'],0)],['DNSSEC bogus',fmt(s['num.answer.bogus'],0)],['SERVFAIL',fmt(s['num.answer.rcode.SERVFAIL'],0)],['RPZ NXDOMAIN',fmt(s['num.rpz.action.rpz-nxdomain'],0)],['Requestlist exceeded',fmt(s['total.requestlist.exceeded'],0)],['Requestlist overwritten',fmt(s['total.requestlist.overwritten'],0)]]);
 rows('options',Object.entries(m.options||{}).map(([k,v])=>[k,/(?:cache-size)$/.test(k)&&Number.isFinite(Number(v))?fmt(Number(v)/1048576,2)+' MiB':v]));
 rows('service-info',[[tr('Uptime','Uptime'),duration(s['time.up'])],[tr('Memória RSS','RSS memory'),fmt(latest.process?.rss_bytes/1048576,2)+' MiB'],[tr('CPU (% de um núcleo)','CPU (% of one core)'),fmt(latest.process?.cpu_pct,2)+' %']]);
 $('zones').textContent=[m.status,m.list_auth_zones].filter(Boolean).join('\n\n');
}
let visible=[], chartKeys=[], chartStart=0, chartEnd=0;
const palette=['#0e9f9a','#3984e6','#e79b36'];
function graph(data){
 const svg=$('chart');svg.replaceChildren();
 const ns='http://www.w3.org/2000/svg', key=$('metric').value, period=$('period').value;
 const span=({'1h':3600,'6h':21600,'24h':86400,'7d':604800,'30d':2592000,'365d':31536000})[period]*Number($('zoom').value)/100;
 chartEnd=latest?.ts||Date.now()/1000;chartStart=chartEnd-span;
 visible=data.filter(p=>p.ts>=chartStart&&p.ts<=chartEnd);
 chartKeys=key==='total.num.queries'?[key,'total.num.cachehits','total.num.cachemiss']:[key];
 const value=(p,k)=>Number.isFinite(p[k])?p[k]*(k.startsWith('total.recursion.time.')?1000:k.startsWith('mem.cache.')?1/1048576:1):null;
 const max=Math.max(1,...visible.flatMap(p=>chartKeys.map(k=>value(p,k)??0)));
 const add=(tag,attrs,text)=>{const n=document.createElementNS(ns,tag);Object.entries(attrs).forEach(([k,v])=>n.setAttribute(k,v));if(text!==undefined)n.textContent=text;svg.append(n);return n;};
 for(let i=0;i<=4;i++){const y=15+i*45;add('line',{x1:65,x2:790,y1:y,y2:y,stroke:'currentColor','stroke-opacity':.15});add('text',{x:5,y:y+4,fill:'currentColor','font-size':12},fmt(max*(1-i/4)));}
 chartKeys.forEach((k,j)=>{
 let d='',prev=0;
 for(const p of visible){const v=value(p,k);if(v===null){prev=0;continue;}const x=65+725*(p.ts-chartStart)/span,y=195-180*v/max;d+=(prev&&p.ts-prev<=(['7d','30d','365d'].includes(period)?3700:30)?' L':' M')+x.toFixed(2)+' '+y.toFixed(2);prev=p.ts;}
 add('path',{d,fill:'none',stroke:palette[j],'stroke-width':2});
 });
 for(let i=0;i<=4;i++){const t=chartStart+i*span/4;const date=new Date(t*1000);add('text',{x:65+i*725/4,y:220,'text-anchor':i===0?'start':i===4?'end':'middle',fill:'currentColor','font-size':11},span>86400?date.toLocaleDateString():date.toLocaleTimeString([], {hour:'2-digit',minute:'2-digit'}));}
 const labels={'total.num.queries':'QPS','total.num.cachehits':tr('Hits/s','Hits/s'),'total.num.cachemiss':tr('Misses/s','Misses/s'), 'hit_ratio':'Cache hit %','servfail_pct':'SERVFAIL %','mem.cache.rrset':'RRset MiB','mem.cache.message':'Message MiB','total.recursion.time.avg':tr('Média acumulada (ms)','Lifetime mean (ms)'), 'total.recursion.time.median':tr('Mediana acumulada (ms)','Lifetime median (ms)')};
 $('legend').replaceChildren(...chartKeys.map((k,j)=>node('span',labels[k]||k,'legend-'+j)));
 $('history-note').textContent=visible.length?(['7d','30d','365d'].includes(period)?tr('Médias horárias das amostras disponíveis.','Hourly means of available samples.'):tr('Amostras brutas. Lacunas não são interpoladas.','Raw samples. Gaps are not interpolated.')):tr('Sem histórico para esta janela.','No history in this window.');
 svg.onpointermove=e=>{if(!visible.length)return;const matrix=svg.getScreenCTM();if(!matrix)return;const point=new DOMPoint(e.clientX,e.clientY).matrixTransform(matrix.inverse());const t=chartStart+(point.x-65)/725*span;const p=visible.reduce((a,b)=>Math.abs(b.ts-t)<Math.abs(a.ts-t)?b:a);$('tooltip').textContent=new Date(p.ts*1000).toLocaleString()+' · '+chartKeys.map(k=>(labels[k]||k)+': '+fmt(value(p,k),2)).join(' | ');};
 svg.onpointerleave=()=>{$('tooltip').textContent='';};
}
async function poll(){try{const period=$('period').value;const [a,b]=await Promise.all([fetch('api/latest',{cache:'no-store'}),fetch('api/history?period='+encodeURIComponent(period),{cache:'no-store'})]);if(!a.ok||!b.ok)throw Error();latest=await a.json();render();const data=await b.json();if(period===$('period').value){series=data;graph(series);}}catch{$('state').textContent=lang==='pt'?'Coleta indisponível':'Telemetry unavailable';}finally{setTimeout(poll,10000);}}
function translate(){document.documentElement.lang=lang;document.querySelectorAll('[data-pt]').forEach(e=>e.textContent=e.dataset[lang]);$('lang').textContent=lang==='pt'?'English':'Português';render();graph(series);route();}
$('lang').onclick=()=>{lang=lang==='pt'?'en':'pt';localStorage.setItem('lang',lang);translate();};
$('menu').onclick=()=>document.body.classList.toggle('menu-hidden');
let theme=localStorage.getItem('theme')||'auto';document.documentElement.dataset.theme=theme;
$('theme').onclick=()=>{theme=({auto:'light',light:'dark',dark:'auto'})[theme];document.documentElement.dataset.theme=theme;localStorage.setItem('theme',theme);};
$('metric').onchange=()=>graph(series);$('period').onchange=()=>{series=[];graph(series);};
const modules={overview:['cards','history'],queries:['types','protocols'],cache:['caches'],performance:['threads','histogram','history'],security:['errors'],configuration:['options'],service:['zones']};
function route(){const key=location.hash.slice(1);const page=Object.hasOwn(modules,key)?key:'overview';const ids=modules[page];document.querySelectorAll('main > section').forEach(s=>{if(s.id==='cards'||s.id==='history'){s.hidden=!ids.includes(s.id);return;}let shown=false;s.querySelectorAll('article.panel').forEach(a=>{const on=ids.some(id=>a.querySelector('#'+id));a.hidden=!on;shown||=on;});s.hidden=!shown;});document.querySelectorAll('#nav a').forEach(a=>{const on=a.hash==='#'+page;a.classList.toggle('active',on);if(on){a.setAttribute('aria-current','page');$('page-title').textContent=a.textContent;}else a.removeAttribute('aria-current');});}
window.addEventListener('hashchange',route);
$('zoom').oninput=()=>graph(series);
translate();poll();
