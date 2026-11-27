'use strict';
const $=id=>document.getElementById(id);
let lang='pt', latest=null;
const fmt=(v,d=1)=>Number.isFinite(v)?v.toLocaleString(lang==='pt'?'pt-BR':'en-US',{maximumFractionDigits:d}):'—';
function node(tag,text,cls){const n=document.createElement(tag);n.textContent=text;if(cls)n.className=cls;return n;}
function rows(id,data){$(id).replaceChildren(...data.map(([k,v])=>{const n=node('div','','row');n.append(node('span',k),node('strong',v));return n;}));}
function render(){
 if(!latest)return;
 const {stats:s,rates:r,metadata:m,stale}=latest;
 $('state').textContent=(stale?(lang==='pt'?'Dados antigos':'Stale'):(lang==='pt'?'Coleta ativa':'Collecting'))+' · '+new Date(latest.ts*1000).toLocaleTimeString();
 const cards=[['QPS',fmt(r['total.num.queries'],2)],['Cache hit %',fmt(r.hit_ratio,2)],['SERVFAIL %',fmt(r.servfail_pct,3)],[lang==='pt'?'Latência acumulada':'Lifetime latency',fmt(s['total.recursion.time.avg']*1000)+' ms']];
 $('cards').replaceChildren(...cards.map(([k,v])=>{const n=node('article','','metric');n.append(node('small',k),node('strong',v));return n;}));
 rows('caches',[['Message',fmt(s['mem.cache.message']/1048576)+' MiB'],['RRset',fmt(s['mem.cache.rrset']/1048576)+' MiB'],['Infrastructure',fmt(s['infra.cache.count'],0)],['Key',fmt(s['key.cache.count'],0)]]);
 rows('errors',[['DNSSEC secure',fmt(s['num.answer.secure'],0)],['DNSSEC bogus',fmt(s['num.answer.bogus'],0)],['SERVFAIL',fmt(s['num.answer.rcode.SERVFAIL'],0)],['RPZ NXDOMAIN',fmt(s['num.rpz.action.rpz-nxdomain'],0)],['Requestlist exceeded',fmt(s['total.requestlist.exceeded'],0)],['Requestlist overwritten',fmt(s['total.requestlist.overwritten'],0)]]);
 $('options').textContent=Object.entries(m.options||{}).map(([k,v])=>k+': '+v).join('\n');
 $('zones').textContent=[m.status,m.list_auth_zones].filter(Boolean).join('\n\n');
}
function graph(data){
 const svg=$('chart');svg.replaceChildren();
 const ns='http://www.w3.org/2000/svg', key='total.num.queries';
 const max=Math.max(1,...data.map(p=>p[key]||0)), end=Date.now()/1000,start=end-3600;
 const add=(tag,attrs,text)=>{const n=document.createElementNS(ns,tag);Object.entries(attrs).forEach(([k,v])=>n.setAttribute(k,v));if(text)n.textContent=text;svg.append(n);};
 for(let i=0;i<=4;i++){let y=15+i*45;add('line',{x1:65,x2:790,y1:y,y2:y,stroke:'currentColor','stroke-opacity':.15});add('text',{x:5,y:y+4,fill:'currentColor','font-size':12},fmt(max*(1-i/4)));}
 let d='',previous=0;
 for(const p of data){if(!Number.isFinite(p[key])){previous=0;continue;} const x=65+725*(p.ts-start)/3600,y=195-180*p[key]/max;d+=(previous&&p.ts-previous<=30?' L':' M')+x.toFixed(2)+' '+y.toFixed(2);previous=p.ts;}
 add('path',{d,fill:'none',stroke:'currentColor','stroke-width':2});add('text',{x:65,y:220,fill:'currentColor','font-size':12},'-60 min');add('text',{x:750,y:220,fill:'currentColor','font-size':12},'Now');
}
async function poll(){try{const [a,b]=await Promise.all([fetch('api/latest',{cache:'no-store'}),fetch('api/history',{cache:'no-store'})]);if(!a.ok||!b.ok)throw Error();latest=await a.json();render();graph(await b.json());}catch{$('state').textContent=lang==='pt'?'Coleta indisponível':'Telemetry unavailable';}finally{setTimeout(poll,10000);}}
$('lang').onclick=()=>{lang=lang==='pt'?'en':'pt';document.documentElement.lang=lang;document.querySelectorAll('[data-pt]').forEach(e=>e.textContent=e.dataset[lang]);$('lang').textContent=lang==='pt'?'English':'Português';render();};
poll();
