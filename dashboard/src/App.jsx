import React, { useEffect, useMemo, useState } from 'react';
import { Search, RefreshCw, Home, ListFilter, Newspaper, BookOpen, ShieldAlert, BriefcaseBusiness, ArrowLeft, X, Trash2, Lock, Activity, Users, CalendarDays, ArrowUpRight, ArrowDownRight, GitCompareArrows, NotebookPen, Bell, BellRing, Download } from 'lucide-react';
import Markdown from 'markdown-to-jsx';

const LABELS = ['ALL','Watch','Research deeper','Entry zone','Avoid','Insufficient data'];
const SECTORS = {
  ZENITHBANK:'Banks',GTCO:'Banks',UBA:'Banks',FIRSTHOLDCO:'Banks',ACCESSCORP:'Banks',FIDELITYBK:'Banks',STANBIC:'Banks',FCMB:'Banks',
  MTNN:'Telecoms',AIRTELAFRI:'Telecoms',
  DANGCEM:'Cement & industrials',BUACEMENT:'Cement & industrials',HBMNG:'Cement & industrials',
  BUAFOODS:'Consumer & food',DANGSUGAR:'Consumer & food',NASCON:'Consumer & food',NESTLE:'Consumer & food',NB:'Consumer & food',GUINNESS:'Consumer & food',UNILEVER:'Consumer & food',PZ:'Consumer & food',
  DANGREF:'Energy',SEPLAT:'Energy',ARADEL:'Energy',OANDO:'Energy',TRANSCORP:'Energy & conglomerate',
  INTENEGINS:'Insurance',AIICO:'Insurance',MANSARD:'Insurance',NEM:'Insurance',
  NGXGROUP:'Market infrastructure',PRESCO:'Agriculture',OKOMUOIL:'Agriculture',ZICHIS:'Agriculture',
  AAPL:'US tech',MSFT:'US tech',NVDA:'US tech',TSLA:'US tech',AMD:'US tech',
};
const LEARN_SECTIONS = [
  {id:'foundations',title:'Foundations',intro:'Start here: money order, time horizon and what owning a share really means.',topics:[
    {title:'Emergency fund before stocks',body:'Money you may need soon should not depend on a market recovery. Build a starter buffer in a low-volatility, liquid place first; invest only long-horizon money.'},
    {title:'Saving is not investing',body:'Saving protects near-term goals. Investing buys ownership in real businesses for long-term growth, with real risk of loss. Match the tool to the time horizon.'},
    {title:'Income is the engine',body:'For a beginner, consistent earned income and regular contributions usually move wealth more than picking a perfect stock with small capital.'},
  ]},
  {id:'analysis',title:'Analysis',intro:'Three lenses, used together. No single chart, ratio or headline is enough.',topics:[
    {title:'What, when, who',body:'Fundamentals decide what is worth owning. Technicals only help with when. Sentiment and insider flow show who is moving.'},
    {title:'Quality before cheapness',body:'Check profit, operating cash flow, debt, dividend cover and governance. A low price-to-book or high yield can be a warning, not a bargain, until you know why.'},
    {title:'Valuation and margin of safety',body:'Compare P/E, price-to-book and dividend yield with sector, history, inflation and Treasury-bill or money-market alternatives. Leave room to be wrong.'},
    {title:'Technical timing',body:'Trend, moving averages, RSI, support and resistance can improve entry discipline. They do not prove a business is good or a price is fair.'},
    {title:'Sentiment and crowd cycle',body:'Quiet accumulation, recognition, popularity, distribution, neglect. Ask which phase you are joining and who is selling to you at this price.'},
  ]},
  {id:'risk',title:'Risk',intro:'Protect capital first: exit ability, position size and thesis invalidation.',topics:[
    {title:'Liquidity: can you exit?',body:'Before buying any small NGX stock, check average daily value traded and spread. Thin stocks can gap, hit price limits and trap sellers.'},
    {title:'Dividends are not guaranteed',body:'Read yield with earnings quality and payout sustainability. Past dividends can pause when capital, regulation or cash flow demands it.'},
    {title:'Write the invalidation',body:'Before buying, write what fact would prove the thesis wrong, when you will review, and the maximum position size. Decide while calm, not during panic.'},
    {title:'Dilution and corporate actions',body:'Rights issues, public offers, bonus issues and reconstructions change share count and price meaning. Compare market cap and adjusted history, not price alone.'},
  ]},
  {id:'portfolio',title:'Portfolio',intro:'Build a portfolio, not a pile of exciting tickers.',topics:[
    {title:'Diversify on purpose',body:'Spread across sectors and asset classes, stage entries, and cap any single stock. A teaching example of 25% in one name is concentrated for a beginner.'},
    {title:'Stage entries',body:'Buying in parts reduces the damage of one bad entry price, especially after a strong run. Keep cash for better evidence or better prices.'},
    {title:'Review, do not chase',body:'Re-check earnings, valuation, liquidity and crowd phase on a schedule. A rising price alone is not a reason to add; a falling price alone is not a bargain.'},
  ]},
  {id:'scams',title:'Scams & verification',intro:'Verify people, platforms, prices and filings before money moves.',topics:[
    {title:'Verify licensing and accounts',body:'Verify SEC licensing, never send investment money to personal accounts, and confirm prices, filings and dividends at primary sources.'},
    {title:'Guaranteed returns are a red flag',body:'No honest stock system guarantees returns. Pressure, secrecy, fake screenshots and urgent deadlines are reasons to stop and check.'},
    {title:'Source order',body:'NGX and company filings first, reputable business press second, social media last. A headline is a prompt to verify, not proof.'},
  ]},
  {id:'labels',title:'Labels',intro:'How Equity Lens labels should, and should not, be used.',topics:[
    {title:'Watch',body:'Monitor. Evidence is incomplete, price is not compelling, or the crowd phase is unclear.'},
    {title:'Research deeper',body:'Evidence is interesting. Verify filings, valuation, liquidity, insider flow and risks before any decision.'},
    {title:'Entry zone',body:'Quality, valuation, liquidity and timing align for research. It is not an instruction to buy and does not remove personal risk checks.'},
    {title:'Avoid / Insufficient data',body:'Risk or evidence fails the gate: weak liquidity, poor quality, conflicted data, dilution risk, or missing fundamentals.'},
  ]},
];
const EVENTS = [
  { title:'Otedola buys more FirstHoldCo', date:'30 Dec 2026', tickers:'FIRSTHOLDCO', body:'Calvados bought 114.82m shares at ₦109.99 (about ₦12.63bn), reported stake about 26.95%. Strategic accumulation: Research deeper at most; verify stake/route in NGX filing, watch free-float squeeze and valuation.' },
  { title:'TOE assumes Seplat chairmanship', date:'1 Jan 2027', tickers:'SEPLAT · UBA · TRANSCORP', body:'Governance/control catalyst. Research deeper at most; watch insider filings, related-party deals and capital allocation.' },
  { title:'Zichis crowd-cycle lesson', date:'Case study', tickers:'ZICHIS', body:'Popularity, suspension, peak, distribution and decline: know which phase you are joining.' },
];

function normalizeLabel(rating){
  if(!rating) return 'Insufficient data';
  const r=String(rating).toLowerCase();
  if(LABELS.map(x=>x.toLowerCase()).includes(r)) return rating;
  if(r.includes('buy')) return 'Research deeper';
  if(r.includes('sell')) return 'Avoid';
  if(r.includes('hold')) return 'Watch';
  return 'Insufficient data';
}
function money(stock){
  if(stock?.price==null) return '—';
  const cur = stock.market==='NGX' ? '₦' : '$';
  const n=Number(stock.price); return Number.isFinite(n)?cur+n.toLocaleString(undefined,{maximumFractionDigits:2}):'—';
}


function fmt(v,suffix=''){return v==null||v===''||!Number.isFinite(Number(v))?'—':Number(v).toLocaleString(undefined,{maximumFractionDigits:2})+suffix;}
function Chart({series,support,resistance}){
 const pts=(series||[]).filter(x=>Number.isFinite(Number(x.close)));
 if(pts.length<2) return <p className="muted">Chart needs at least 2 sessions of history. Consensus close is shown in metrics; no fake line is drawn.</p>;
 const vals=pts.flatMap(x=>[x.close,x.sma_20,x.sma_50].filter(v=>Number.isFinite(Number(v)))).map(Number);
 let min=Math.min(...vals),max=Math.max(...vals); if(min===max){min*=0.99;max*=1.01;}
 const W=640,H=220,P=14; const X=i=>P+i*(W-2*P)/(pts.length-1); const Y=v=>H-P-(Number(v)-min)*(H-2*P)/(max-min);
 const line=k=>pts.map((x,i)=>Number.isFinite(Number(x[k]))?`${X(i)},${Y(x[k])}`:null).filter(Boolean).join(' ');
 return <div className="chart-wrap"><svg className="price-chart" viewBox={`0 0 ${W} ${H}`} role="img" aria-label={`Price chart, ${pts.length} sessions, low ${fmt(min)} high ${fmt(max)}`}>
  {support!=null&&<line x1={P} x2={W-P} y1={Y(support)} y2={Y(support)} className="sr-line support"/>}
  {resistance!=null&&<line x1={P} x2={W-P} y1={Y(resistance)} y2={Y(resistance)} className="sr-line resistance"/>}
  <polyline points={line('sma_50')} className="chart-line sma50"/><polyline points={line('sma_20')} className="chart-line sma20"/>
  <polyline points={line('close')} className="chart-line close"/></svg>
  <div className="chart-legend"><span className="lg close">Close</span><span className="lg sma20">SMA20</span><span className="lg sma50">SMA50</span><span>{pts[0].date} → {pts[pts.length-1].date} · {pts.length} sessions</span></div></div>;
}
function MetricGrid({items}){return <div className="metrics">{items.map(([k,v])=><div key={k}><span>{k}</span><strong>{v}</strong></div>)}</div>;}

const HOLDING_KEY='equity-lens-private-holding-v1';
function loadHolding(){try{return JSON.parse(localStorage.getItem(HOLDING_KEY))||{};}catch{return{};}}
function HoldingAnalyser({stocks}){
 const [form,setForm]=useState(()=>({ticker:'',units:'',avgCost:'',target:'',horizon:'1-3 years',portfolioValue:'',reason:'',...loadHolding()}));
 const [detail,setDetail]=useState(null);
 const ticker=String(form.ticker||'').trim().toUpperCase();
 const stock=stocks.find(x=>x.symbol===ticker);
 useEffect(()=>{try{localStorage.setItem(HOLDING_KEY,JSON.stringify(form));}catch{}},[form]);
 useEffect(()=>{let live=true; if(!ticker){setDetail(null);return;} fetch(`${import.meta.env.BASE_URL}data/details/${ticker}.json`).then(r=>r.ok?r.json():null).then(d=>{if(live)setDetail(d);}).catch(()=>{if(live)setDetail(null);}); return()=>{live=false;};},[ticker]);
 const set=(k,v)=>setForm(f=>({...f,[k]:v}));
 const clear=()=>{try{localStorage.removeItem(HOLDING_KEY);}catch{} setForm({ticker:'',units:'',avgCost:'',target:'',horizon:'1-3 years',portfolioValue:'',reason:''}); setDetail(null);};
 const units=Number(form.units),avg=Number(form.avgCost),target=Number(form.target),port=Number(form.portfolioValue),price=Number(stock?.price);
 const valid=ticker&&units>0&&avg>0&&Number.isFinite(price)&&price>0;
 const cur=stock?.market==='NGX'||!stock?'₦':'$';
 const fmtM=v=>Number.isFinite(v)?cur+v.toLocaleString(undefined,{maximumFractionDigits:2}):'—';
 let a=null;
 if(valid){
  const cost=units*avg,value=units*price,gain=value-cost,gainPct=(price/avg-1)*100;
  const breakEven=avg*1.015; // rough round-trip cost estimate, labelled as estimate in UI
  const weight=port>0?value/port*100:null;
  const label=normalizeLabel(stock.recommendation);
  const rsi=Number(detail?.technical?.rsi_14), trend=detail?.technical?.trend||'';
  const crowd=detail?.sentiment?.crowd_phase||'';
  const reasons=[],invalid=[];
  reasons.push(`Equity Lens research label: ${label}.`);
  if(trend)reasons.push(`Technical trend in latest detail file: ${trend}${Number.isFinite(rsi)?`, RSI-14 ${rsi.toFixed(1)}`:''}.`);
  if(crowd)reasons.push(`Crowd phase: ${crowd}.`);
  reasons.push(gain>=0?`Position is above average cost by ${gainPct.toFixed(1)}% before selling costs.`:`Position is below average cost by ${Math.abs(gainPct).toFixed(1)}% before selling costs.`);
  if(weight!=null)reasons.push(`Weight is ${weight.toFixed(1)}% of the portfolio value you entered.`);
  if(target>0)reasons.push(price>=target?'Price is at or above your target; review whether the original thesis still justifies holding.':`Price is ${((target/price-1)*100).toFixed(1)}% below your target.`);
  invalid.push('Thesis break in filings: earnings, cash flow, debt, dividend cover or governance deteriorates.');
  invalid.push('Insider/significant-holder net selling, distribution crowd phase, or liquidity collapse in NGX disclosures.');
  invalid.push('Price closes below your pre-written review level with weakening trend; do not move the level only to avoid a decision.');
  let review='Hold';
  if(label==='Avoid'||(gainPct<=-25&&/down|bear/i.test(trend)))review='Exit review';
  else if((target>0&&price>=target)||gainPct>=60||(weight!=null&&weight>25)||(label==='Watch'&&gainPct>=25)||/distribution|mania|popularity/i.test(crowd))review='Trim into strength';
  else if(gainPct<0||label==='Insufficient data'||(Number.isFinite(rsi)&&rsi>=70)||(weight!=null&&weight>15))review='Watch closely';
  a={cost,value,gain,gainPct,breakEven,weight,review,reasons,invalid,label};
 }
 return <section className="panel holding-panel">
  <div className="panel-head"><h3><Lock size={17}/> Private holding analyser</h3><span>On this device only</span></div>
  <p className="muted">Enter one stock you own or are questioning. Inputs are saved only in this browser on this device, never sent to GitHub or shared publicly. Clear them any time.</p>
  <div className="holding-form">
   <label>Ticker<input list="holding-tickers" value={form.ticker} onChange={e=>set('ticker',e.target.value.toUpperCase())} placeholder="e.g. ZENITHBANK" autoComplete="off"/><datalist id="holding-tickers">{stocks.map(x=><option key={x.symbol} value={x.symbol}>{x.name}</option>)}</datalist></label>
   <label>Units / shares<input type="number" min="0" step="any" inputMode="decimal" value={form.units} onChange={e=>set('units',e.target.value)} placeholder="1000"/></label>
   <label>Average buy price<input type="number" min="0" step="any" inputMode="decimal" value={form.avgCost} onChange={e=>set('avgCost',e.target.value)} placeholder="50.00"/></label>
   <label>Target price (optional)<input type="number" min="0" step="any" inputMode="decimal" value={form.target} onChange={e=>set('target',e.target.value)} placeholder="75.00"/></label>
   <label>Time horizon<select value={form.horizon} onChange={e=>set('horizon',e.target.value)}>{['Under 6 months','6-12 months','1-3 years','3+ years'].map(x=><option key={x}>{x}</option>)}</select></label>
   <label>Total portfolio value (optional, for weight)<input type="number" min="0" step="any" inputMode="decimal" value={form.portfolioValue} onChange={e=>set('portfolioValue',e.target.value)} placeholder="500000"/></label>
   <label className="wide">Why did you buy it? (optional)<input value={form.reason} onChange={e=>set('reason',e.target.value)} placeholder="Dividend, growth, turnaround..."/></label>
  </div>
  <button type="button" className="text-btn danger" onClick={clear}><Trash2 size={15}/> Clear my holding data from this device</button>
  {ticker&&!stock&&<p className="muted">Ticker not in the current Equity Lens data file, so no price-based analysis yet. Check spelling or wait for it to be added to the watchlist.</p>}
  {stock&&!valid&&<p className="muted">Add units and average buy price to see value, gain/loss, break-even and a review label.</p>}
  {a&&<div className="holding-result" aria-live="polite">
   <div className="panel-head"><h3>{ticker} review</h3><em className={`label ${a.review.replaceAll(' ','-').toLowerCase()}`}>{a.review}</em></div>
   <MetricGrid items={[['Latest price in data file',fmtM(price)],['Current value',fmtM(a.value)],['Cost',fmtM(a.cost)],['Gain / loss',`${fmtM(a.gain)} (${a.gainPct.toFixed(1)}%)`],['Approx. break-even sell price',fmtM(a.breakEven)],['Portfolio weight',a.weight==null?'Add portfolio value':a.weight.toFixed(1)+'%'],['Horizon',form.horizon],['Research label',a.label]]}/>
   <p className="muted">Break-even uses a rough 1.5% round-trip cost estimate. Your broker/platform fees, spread and tax may differ; confirm before acting.</p>
   <h4>Why this review label</h4><ul className="plain-list">{a.reasons.map(x=><li key={x}>{x}</li>)}</ul>
   <h4>What would invalidate holding</h4><ul className="plain-list">{a.invalid.map(x=><li key={x}>{x}</li>)}</ul>
   {form.reason&&<p className="muted"><b>Your original reason:</b> {form.reason}. If that reason is no longer true in filings, the holding needs a fresh decision, not loyalty.</p>}
  </div>}
  <p className="muted disclaimer"><ShieldAlert size={15}/> Education and research only, not financial advice and not an instruction to hold, trim or sell. Labels are review prompts from delayed data; verify price, filings, insider dealings and fees at primary sources, and consider a licensed adviser for personal decisions.</p>
 </section>;
}


const COMPARE_KEY='equity-lens-compare-v1';
function CompareStocks({stocks}){
 const defaults=['ZENITHBANK','GTCO','UBA'];
 const [picked,setPicked]=useState(()=>{try{const v=JSON.parse(localStorage.getItem(COMPARE_KEY));return Array.isArray(v)&&v.length?v.slice(0,3):defaults;}catch{return defaults;}});
 useEffect(()=>{try{localStorage.setItem(COMPARE_KEY,JSON.stringify(picked));}catch{}},[picked]);
 const rows=picked.map(sym=>stocks.find(s=>s.symbol===sym)).filter(Boolean);
 const setAt=(i,v)=>setPicked(p=>p.map((x,j)=>j===i?v:x));
 const metrics=[['Price',s=>money(s)],['Label',s=>normalizeLabel(s.recommendation)],['Sector',s=>s.sector||SECTORS[s.symbol]||'—'],['Change',s=>s.change_pct!=null?Number(s.change_pct).toFixed(2)+'%':'—'],['Technical',s=>s.technical_score??'—'],['Fundamental',s=>s.fundamental_score??'—'],['Sentiment',s=>s.sentiment_score??'—'],['Risk score',s=>s.risk_score??'—'],['RSI',s=>fmt(s.rsi)],['Volatility',s=>fmt(s.volatility,'%')],['Crowd phase',s=>s.crowd_phase||'—'],['Consensus',s=>s.confidence||'—'],['Value traded',s=>fmt(s.value_traded)],['Latest headline',s=>s.latest_headline_date||'—']];
 return <section className="panel compare-panel" aria-label="Compare stocks">
  <div className="panel-head"><h3><GitCompareArrows size={17}/> Compare stocks</h3><span>Up to 3, saved on this device</span></div>
  <p className="muted">Side-by-side research prompts, not a ranking or buy list. Compare like with like where possible, then verify filings, valuation and liquidity in each detail drawer.</p>
  <div className="compare-selects">{[0,1,2].map(i=><label key={i}>Stock {i+1}<select value={picked[i]||''} onChange={e=>setAt(i,e.target.value)}><option value="">None</option>{stocks.map(s=><option key={s.symbol} value={s.symbol}>{s.symbol} · {s.name}</option>)}</select></label>)}</div>
  {rows.length?<div className="compare-scroll"><table className="compare-table"><thead><tr><th>Metric</th>{rows.map(s=><th key={s.symbol}>{s.symbol}<small>{s.name}</small></th>)}</tr></thead><tbody>{metrics.map(([name,fn])=><tr key={name}><th>{name}</th>{rows.map(s=><td key={s.symbol}>{fn(s)}</td>)}</tr>)}</tbody></table></div>:<p className="muted">Choose at least one stock from the current data file.</p>}
 </section>;
}

const PAPER_KEY='equity-lens-paper-diary-v1';
const ALERTS_KEY='equity-lens-alerts-v1';
function loadLocal(key,fallback){try{const v=JSON.parse(localStorage.getItem(key));return v??fallback;}catch{return fallback;}}
function PaperDiary({stocks}){
 const [entries,setEntries]=useState(()=>loadLocal(PAPER_KEY,[]));
 const [ticker,setTicker]=useState('ZENITHBANK'); const [thesis,setThesis]=useState(''); const [invalidation,setInvalidation]=useState('');
 useEffect(()=>{try{localStorage.setItem(PAPER_KEY,JSON.stringify(entries));}catch{}},[entries]);
 const stock=stocks.find(s=>s.symbol===ticker);
 const add=()=>{if(!stock)return; setEntries(e=>[{id:Date.now(),date:new Date().toISOString().slice(0,10),symbol:ticker,label:normalizeLabel(stock.recommendation),price:stock.price,crowd_phase:stock.crowd_phase||'',confidence:stock.confidence||'',thesis,invalidation,review_date:'',outcome:''},...e]); setThesis('');setInvalidation('');};
 const update=(id,k,v)=>setEntries(e=>e.map(x=>x.id===id?{...x,[k]:v}:x));
 const download=()=>{const blob=new Blob([JSON.stringify(entries,null,2)],{type:'application/json'});const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download='equity-lens-paper-diary.json';a.click();URL.revokeObjectURL(a.href);};
 return <section className="panel paper-panel" aria-label="Paper diary">
  <div className="panel-head"><h3><NotebookPen size={17}/> Paper diary</h3><span>Local device only</span></div>
  <p className="muted">Record a label before knowing the outcome. Review later with fees, spread and benchmark in mind. This is how Equity Lens earns trust; no ML probability is shown until calibration is proven.</p>
  <div className="holding-form">
   <label>Ticker<select value={ticker} onChange={e=>setTicker(e.target.value)}>{stocks.map(s=><option key={s.symbol} value={s.symbol}>{s.symbol} · {normalizeLabel(s.recommendation)} · {money(s)}</option>)}</select></label>
   <label>Thesis<input value={thesis} onChange={e=>setThesis(e.target.value)} placeholder="Why this label might work"/></label>
   <label className="wide">Invalidation<input value={invalidation} onChange={e=>setInvalidation(e.target.value)} placeholder="What fact would prove this wrong?"/></label>
  </div>
  <div className="button-row"><button type="button" className="text-btn" onClick={add} disabled={!stock}>Add paper signal</button><button type="button" className="text-btn" onClick={download} disabled={!entries.length}><Download size={15}/> Export JSON</button><button type="button" className="text-btn danger" onClick={()=>setEntries([])} disabled={!entries.length}><Trash2 size={15}/> Clear diary</button></div>
  {entries.length?<ul className="diary-list">{entries.map(x=>{const now=stocks.find(s=>s.symbol===x.symbol);const move=now&&x.price?((now.price/x.price-1)*100):null;return <li key={x.id}><div><strong>{x.date} · {x.symbol}</strong><span>{x.label} at {fmt(x.price)} · crowd {x.crowd_phase||'—'} · confidence {x.confidence||'—'}{move!=null?` · now ${move>=0?'+':''}${move.toFixed(1)}% before costs`:''}</span>{x.thesis&&<p><b>Thesis:</b> {x.thesis}</p>}{x.invalidation&&<p><b>Invalidation:</b> {x.invalidation}</p>}</div><label>Review date<input type="date" value={x.review_date||''} onChange={e=>update(x.id,'review_date',e.target.value)}/></label><label>Outcome<input value={x.outcome||''} onChange={e=>update(x.id,'outcome',e.target.value)} placeholder="Worked / failed / still open"/></label><button type="button" className="text-btn danger" onClick={()=>setEntries(e=>e.filter(y=>y.id!==x.id))}>Delete</button></li>;})}</ul>:<p className="muted">No paper signals yet. Add one when a label interests you, especially Entry zone, and review it honestly later.</p>}
 </section>;
}
function AlertsPanel({stocks}){
 const [alerts,setAlerts]=useState(()=>loadLocal(ALERTS_KEY,[]));
 const [ticker,setTicker]=useState('ZENITHBANK'); const [kind,setKind]=useState('price_above'); const [value,setValue]=useState('');
 useEffect(()=>{try{localStorage.setItem(ALERTS_KEY,JSON.stringify(alerts));}catch{}},[alerts]);
 const triggered=a=>{const s=stocks.find(x=>x.symbol===a.ticker); if(!s)return false; if(a.kind==='price_above')return Number(s.price)>=Number(a.value); if(a.kind==='price_below')return Number(s.price)<=Number(a.value); if(a.kind==='label_is')return normalizeLabel(s.recommendation)===a.value; if(a.kind==='crowd_is')return String(s.crowd_phase||'').toLowerCase().includes(String(a.value).toLowerCase()); return false;};
 const add=()=>{if(!ticker||!value)return; setAlerts(a=>[{id:Date.now(),ticker,kind,value,created:new Date().toISOString().slice(0,10)},...a]); setValue('');};
 const notify=async()=>{if(!('Notification' in window)){alert('Browser notifications are not supported here. Alerts still show in-app when data refreshes.');return;} const p=await Notification.requestPermission(); if(p==='granted')new Notification('Equity Lens alerts on',{body:'In-app alerts will be checked when Equity Lens data refreshes. No server push is configured yet.'});};
 return <section className="panel alerts-panel" aria-label="Alerts">
  <div className="panel-head"><h3><Bell size={17}/> Alerts</h3><span>In-app, local device</span></div>
  <p className="muted">Design: price, label and crowd-phase alerts are checked against the latest published Equity Lens data when you open or refresh the app. This is not real-time or server push yet; delayed data can trigger late. Dividend qualification and insider alerts need filing/insider feeds before they can be trusted.</p>
  <div className="holding-form">
   <label>Ticker<select value={ticker} onChange={e=>setTicker(e.target.value)}>{stocks.map(s=><option key={s.symbol} value={s.symbol}>{s.symbol} · {money(s)}</option>)}</select></label>
   <label>Condition<select value={kind} onChange={e=>setKind(e.target.value)}><option value="price_above">Price at or above</option><option value="price_below">Price at or below</option><option value="label_is">Label becomes</option><option value="crowd_is">Crowd phase contains</option></select></label>
   <label className="wide">{kind.startsWith('price')?'Price level':kind==='label_is'?'Label (Watch, Research deeper, Entry zone, Avoid)':'Crowd text (e.g. distribution)'}<input value={value} onChange={e=>setValue(e.target.value)} placeholder={kind.startsWith('price')?'120.00':kind==='label_is'?'Entry zone':'distribution'}/></label>
  </div>
  <div className="button-row"><button type="button" className="text-btn" onClick={add}>Add alert</button><button type="button" className="text-btn" onClick={notify}><BellRing size={15}/> Enable browser notification</button><button type="button" className="text-btn danger" onClick={()=>setAlerts([])} disabled={!alerts.length}>Clear alerts</button></div>
  {alerts.length?<ul className="diary-list">{alerts.map(a=>{const s=stocks.find(x=>x.symbol===a.ticker);const hit=triggered(a);return <li key={a.id} className={hit?'alert-hit':''}><div><strong>{a.ticker} · {a.kind.replaceAll('_',' ')} {a.value}</strong><span>{hit?'Triggered in latest data':'Not triggered'} · latest {s?money(s):'—'} · {s?normalizeLabel(s.recommendation):'—'} · crowd {s?.crowd_phase||'—'} · created {a.created}</span></div><button type="button" className="text-btn danger" onClick={()=>setAlerts(x=>x.filter(y=>y.id!==a.id))}>Delete</button></li>;})}</ul>:<p className="muted">No alerts yet.</p>}
 </section>;
}

export default function App(){
  const [stocks,setStocks]=useState([]);
  const [selected,setSelected]=useState('');
  const [detail,setDetail]=useState(null);
  const [loading,setLoading]=useState(true);
  const [error,setError]=useState('');
  const [query,setQuery]=useState('');
  const [label,setLabel]=useState('ALL');
  const [sector,setSector]=useState('ALL');
  const [tab,setTab]=useState('home');
  const [dataStatus,setDataStatus]=useState(null); const [detailTab,setDetailTab]=useState('technical'); const [detailOpen,setDetailOpen]=useState(false);
  const openStock=(symbol)=>{setSelected(symbol);setDetailTab('technical');setDetailOpen(true);};
  const closeDetail=()=>{setDetailOpen(false);setTab('watchlist');};
  useEffect(()=>{if(!detailOpen)return; const prev=document.body.style.overflow; document.body.style.overflow='hidden'; const onKey=e=>{if(e.key==='Escape')closeDetail();}; window.addEventListener('keydown',onKey); return()=>{document.body.style.overflow=prev;window.removeEventListener('keydown',onKey);};},[detailOpen]);

  const loadSummary=async()=>{
    setLoading(true); setError('');
    try{
      const res=await fetch(`${import.meta.env.BASE_URL}data/summary.json`);
      if(!res.ok) throw new Error('Research data not found yet. Run the daily pipeline first.');
      const data=await res.json();
      try{ const sr=await fetch(`${import.meta.env.BASE_URL}data/status.json`); if(sr.ok) setDataStatus(await sr.json()); }catch{}
      setStocks(Array.isArray(data)?data:[]);
      if(data?.length) setSelected(data[0].symbol);
    }catch(e){ setError(e.message||'Failed to load research data.'); }
    finally{ setLoading(false); }
  };
  useEffect(()=>{ loadSummary(); },[]);
  useEffect(()=>{
    if(!selected) return;
    fetch(`${import.meta.env.BASE_URL}data/details/${selected}.json`)
      .then(r=>r.ok?r.json():null).then(setDetail).catch(()=>setDetail(null));
  },[selected]);

  const filtered=useMemo(()=>stocks.filter(s=>{
    const q=query.toLowerCase();
    return (!q || s.symbol?.toLowerCase().includes(q) || s.name?.toLowerCase().includes(q)) &&
      (label==='ALL' || normalizeLabel(s.recommendation)===label) &&
      (sector==='ALL' || (s.sector||SECTORS[s.symbol]||'Other')===sector);
  }),[stocks,query,label,sector]);
  const sectors=useMemo(()=>['ALL',...new Set(stocks.map(s=>s.sector||SECTORS[s.symbol]||'Other'))],[stocks]);

  const counts=useMemo(()=>Object.fromEntries(LABELS.slice(1).map(l=>[l,stocks.filter(s=>normalizeLabel(s.recommendation)===l).length])),[stocks]);
  const selectedStock=stocks.find(s=>s.symbol===selected);

  return <div className="app"><a className="skip-link" href="#main-content">Skip to research</a>
    <aside className="sidebar">
      <div className="brand"><div className="logo">◉</div><div><strong>Equity Lens</strong><span>NGX-first research desk</span></div></div>
      <p className="welcome">A shared research desk<br/><b>Learn before you leap</b></p>
      {[['home',Home,'Overview'],['watchlist',ListFilter,'Watchlist'],['holding',BriefcaseBusiness,'My holding'],['events',Newspaper,'News & events'],['learn',BookOpen,'Learn']].map(([id,Icon,text])=>
        <button key={id} type="button" aria-current={tab===id?'page':undefined} className={tab===id?'nav active':'nav'} onClick={()=>setTab(id)}><Icon size={18}/>{text}</button>)}
      <div className="side-note"><ShieldAlert size={16}/> Research & education only. Not financial advice. No guaranteed returns.</div>
    </aside>

    <main id="main-content">
      <header className="topbar">
        <div><p className="eyebrow">NGX-first equity research</p><h1>Equity Lens</h1><p className="sub">What to research, when to wait, and who is moving.</p></div>
        <button type="button" className="icon-btn" onClick={loadSummary} disabled={loading} aria-label={loading?'Refreshing data':'Refresh data' }><RefreshCw size={18} className={loading?'spin':''}/></button>
      </header>

      {dataStatus && dataStatus.status && (dataStatus.status!=='fresh' || true) && <div className="error-box" role="status"><p>{dataStatus.status==='no_data' ? 'No research data yet. The desk is live; cards will appear after the next successful analysis run.' : dataStatus.status==='fresh' ? `Data fresh • Last synced ${dataStatus.generated_at?new Date(dataStatus.generated_at).toLocaleString('en-GB',{day:'numeric',month:'short',hour:'2-digit',minute:'2-digit'}):'unknown'} • ${dataStatus.analysed??''}/${dataStatus.total??''} analysed. Prices are delayed; NGX trade date is in each stock detail.` : `Research data may be stale${dataStatus.generated_at?` • Last synced ${new Date(dataStatus.generated_at).toLocaleString('en-GB',{day:'numeric',month:'short',hour:'2-digit',minute:'2-digit'})}`:''}. ${dataStatus.reason||'Do not treat prices or labels as current.'}`}</p></div>}
      {tab!=='learn' && tab!=='holding' && <section className="hero">
        <div><span className="pill">Research desk</span><h2>See the crowd before you join it.</h2>
        <p>Fundamentals for <b>what</b>, technicals for <b>when</b>, sentiment and insider flow for <b>who</b>.</p></div>
        <div className="hero-stats">
          <div><span>Stocks in data file</span><strong>{stocks.length}</strong></div>
          <div><span>Research deeper</span><strong>{counts['Research deeper']||0}</strong></div>
          <div><span>Entry zone</span><strong>{counts['Entry zone']||0}</strong></div>
        </div>
      </section>}

      {tab!=='learn' && tab!=='holding' && <section className="index-strip" aria-label="Market overview">
        {['NGX All-Share','Market breadth','Value traded','Data consensus'].map((x,i)=>
          <article key={x} className="index-card"><span>{x}</span><strong>{i===3?'Kobo/Mansa + NGN':'Awaiting feed'}</strong><small>{i===3?'Conflict flags before scoring':'No invented live values'}</small></article>)}
      </section>}

      {tab==='holding' && <><HoldingAnalyser stocks={stocks}/><PaperDiary stocks={stocks}/><AlertsPanel stocks={stocks}/></>}

      {tab==='learn' && <section className="panel learn-panel" aria-label="Learn">
        <div className="panel-head"><div><h3>Learn</h3><p className="muted">Beginner principles from the Nigerian investing guidebook, organised by topic.</p></div><span>Separate from the research dashboard</span></div>
        <nav className="chips learn-nav" aria-label="Learn topics">{LEARN_SECTIONS.map(section=><a key={section.id} className="chip learn-chip" href={`#learn-${section.id}`}>{section.title}</a>)}</nav>
        {LEARN_SECTIONS.map(section=><section key={section.id} id={`learn-${section.id}`} className="learn-section" aria-labelledby={`learn-${section.id}-title`}>
          <div className="learn-section-head"><h4 id={`learn-${section.id}-title`}>{section.title}</h4><p>{section.intro}</p></div>
          <div className="learn-grid">{section.topics.map(x=><article key={x.title} className="learn-card"><strong>{x.title}</strong><p>{x.body}</p></article>)}</div>
        </section>)}
        <p className="muted disclaimer"><ShieldAlert size={15}/> Education and research only, not financial advice or a recommendation to buy or sell any security. Prices can be delayed or stale; verify at NGX/company filings and consider a licensed adviser for personal decisions.</p>
      </section>}

      {(tab==='home'||tab==='watchlist') && <section className="panel">
        <div className="panel-head"><h3>Watchlist</h3><span>{filtered.length} shown</span></div>
        <label className="search"><span className="sr-only">Search ticker or company</span><Search size={18} aria-hidden="true"/><input type="search" autoComplete="off" value={query} onChange={e=>setQuery(e.target.value)} placeholder="Search ticker or company"/></label>
        <div className="chips">{LABELS.map(l=><button key={l} type="button" aria-pressed={label===l} className={label===l?'chip active':'chip'} onClick={()=>setLabel(l)}>{l}</button>)}</div>
        <div className="chips" aria-label="Filter by sector">{sectors.map(x=><button key={x} type="button" aria-pressed={sector===x} className={sector===x?'chip active':'chip'} onClick={()=>setSector(x)}>{x}</button>)}</div>
        {loading && <div className="skeleton-list" role="status" aria-label="Loading research data"><span/><span/><span/></div>}
        {error && <div className="error-box" role="alert"><p>{error}</p><button type="button" className="text-btn" onClick={loadSummary}>Try again</button></div>}
        {!loading && !filtered.length && <div className="empty"><Activity/><strong>No stocks match yet</strong><span>{stocks.length?'Try a different search or label.':'When the pipeline publishes summary data, research cards will appear here.'}</span>{stocks.length>0 && <button type="button" className="text-btn" onClick={()=>{setQuery('');setLabel('ALL');setSector('ALL');}}>Clear search and filters</button>}</div>}
        <div className="stock-list">{filtered.map(s=>{const lab=normalizeLabel(s.recommendation);const up=(s.change_pct||0)>=0;return (
          <button key={s.symbol} type="button" aria-pressed={selected===s.symbol} className={selected===s.symbol?'stock selected':'stock'} onClick={()=>openStock(s.symbol)}>
            <span className="avatar">{s.symbol?.slice(0,1)}</span>
            <span className="stock-main"><strong>{s.symbol}</strong><small>{s.name} · {s.sector||SECTORS[s.symbol]||s.market||'Market'}</small><em className={`label ${lab.replaceAll(' ','-').toLowerCase()}`}>{lab}</em></span>
            <span className="price"><strong>{money(s)}</strong><small className={up?'up':'down'}>{up?<ArrowUpRight size={13}/>:<ArrowDownRight size={13}/>} {s.change_pct!=null?`${Number(s.change_pct).toFixed(2)}%`:'—'}</small></span>
          </button>)})}</div>
      </section>}

      {(tab==='home'||tab==='watchlist') && <CompareStocks stocks={stocks}/>}

      {(tab==='home'||tab==='events') && <section className="grid2">
        <article className="panel"><div className="panel-head"><h3><Users size={17}/> Crowd & insider flow</h3></div>
          <ol className="phases">{['Quiet accumulation','Recognition','Popularity / mania','Distribution','Capitulation / neglect'].map((p,i)=><li key={p}><b>{i+1}</b>{p}</li>)}</ol>
          <p className="muted">Sentiment can raise a name to Research deeper. It cannot override quality, valuation, liquidity or dilution gates.</p></article>
        <article className="panel"><div className="panel-head"><h3><CalendarDays size={17}/> Events to watch</h3></div>
          {EVENTS.map(e=><div className="event" key={e.title}><span>{e.date} · {e.tickers}</span><strong>{e.title}</strong><p>{e.body}</p></div>)}</article>
      </section>}

      {detailOpen && selectedStock && <div className="detail-overlay" role="presentation" onMouseDown={e=>{if(e.target===e.currentTarget)closeDetail();}}><section className="panel detail detail-drawer" role="dialog" aria-modal="true" aria-label={`${selectedStock.symbol} stock detail`}>
        <div className="detail-sticky-head"><button type="button" className="back-btn" onClick={closeDetail} autoFocus><ArrowLeft size={18}/> Back to watchlist</button><button type="button" className="icon-btn detail-close" onClick={closeDetail} aria-label="Close stock detail"><X size={18}/></button><div className="detail-title"><span className="eyebrow">Stock detail</span><h3>{selectedStock.symbol} · {selectedStock.name}</h3><em className={`label ${normalizeLabel(selectedStock.recommendation).replaceAll(' ','-').toLowerCase()}`}>{normalizeLabel(selectedStock.recommendation)}</em></div></div>
        <MetricGrid items={[['Price in data file',money(selectedStock)],['Sector',selectedStock.sector||SECTORS[selectedStock.symbol]||'—'],['Consensus',detail?.technical?.consensus?.confidence||selectedStock.confidence||'—'],['Technical score',selectedStock.technical_score??'—'],['Fundamental score',selectedStock.fundamental_score??'—'],['Sentiment score',selectedStock.sentiment_score??'—']]}/>
        <div className="chips detail-tabs" role="tablist" aria-label="Stock detail tabs">
          {[['technical','Technical'],['fundamental','Fundamental'],['sentiment','Sentiment & insider'],['memo','Memo']].map(([id,text])=>
          <button key={id} type="button" role="tab" aria-selected={detailTab===id} className={detailTab===id?'chip active':'chip'} onClick={()=>setDetailTab(id)}>{text}</button>)}
        </div>
        {!detail && <p className="muted">Detail file not available for this ticker yet. Summary metrics above are from the last published run.</p>}
        {detail && detailTab==='technical' && <div>
          <Chart series={detail.technical?.series||detail.price_history?.map(x=>({date:String(x.Date).slice(0,10),close:x.Close,volume:x.Volume}))} support={detail.technical?.support_90d} resistance={detail.technical?.resistance_90d}/>
          <MetricGrid items={[['Trend',detail.technical?.trend||'—'],['SMA20',fmt(detail.technical?.sma_20)],['SMA50',fmt(detail.technical?.sma_50)],['SMA200',fmt(detail.technical?.sma_200)],['RSI-14',fmt(detail.technical?.rsi_14)],['MACD',fmt(detail.technical?.macd)],['MACD signal',fmt(detail.technical?.macd_signal)],['MACD hist',fmt(detail.technical?.macd_hist)],['Volatility',fmt(detail.technical?.volatility_pct,'%')],['Support 90d',fmt(detail.technical?.support_90d)],['Resistance 90d',fmt(detail.technical?.resistance_90d)],['History sessions',detail.technical?.history_days??'—'],['Return 30d',fmt(detail.technical?.returns_pct?.['30d'],'%')],['Return 90d',fmt(detail.technical?.returns_pct?.['90d'],'%')],['Distance to SMA20',fmt(detail.technical?.distance_pct?.sma_20,'%')],['Drawdown from 90d high',fmt(detail.technical?.drawdown_from_90d_high_pct,'%')],['ATR-14',fmt(detail.technical?.atr_14)],['Volume vs 20d avg',detail.technical?.volume_latest&&detail.technical?.volume_avg_20?fmt(detail.technical.volume_latest/detail.technical.volume_avg_20,'x'):'—']]}/>
          {detail.technical?.interpretation?.length>0 && <ul className="plain-list">{detail.technical.interpretation.map(x=><li key={x}>{x}</li>)}</ul>}
          {detail.technical?.missing?.length>0 && <p className="muted">Missing / unreliable yet: {detail.technical.missing.join('; ')}.</p>}
          <p className="muted"><b>ML:</b> {detail.technical?.ml?.note||'Paper validation only; no calibrated probability shown.'}</p>
        </div>}
        {detail && detailTab==='fundamental' && <div>
          <MetricGrid items={[['Market cap',fmt(detail.fundamental?.market_cap)],['Shares outstanding',fmt(detail.fundamental?.shares_outstanding)],['Value traded',fmt(detail.fundamental?.value_traded)],['52wk low',fmt(detail.fundamental?.low_52wk)],['52wk high',fmt(detail.fundamental?.high_52wk)],['YTD',fmt(detail.fundamental?.change_ytd_pct,'%')],['P/E',detail.fundamental?.valuation?.pe??'—'],['Price/book',detail.fundamental?.valuation?.price_to_book??'—'],['Dividend yield',detail.fundamental?.valuation?.dividend_yield_pct??'—'],['Profit margin',detail.fundamental?.valuation?.profit_margin_pct??'—'],['Revenue growth',detail.fundamental?.valuation?.revenue_growth_pct??'—'],['Debt/equity',detail.fundamental?.valuation?.debt_to_equity??'—']]}/>
          <MetricGrid items={[['Liquidity tier',detail.fundamental?.derived?.liquidity_tier||'—'],['Turnover % of market cap',fmt(detail.fundamental?.derived?.turnover_pct_of_market_cap,'%')],['Position in 52wk range',fmt(detail.fundamental?.derived?.position_in_52wk_pct,'%')],['Change 7d',fmt(detail.fundamental?.change_7d_pct,'%')]]}/>
          {detail.fundamental?.filing_checklist?.length>0 && <div><h4>Filing checklist</h4><ul className="plain-list checklist">{detail.fundamental.filing_checklist.map(x=><li key={x}><span>Verify in filing</span>{x}</li>)}</ul><p className="muted">Record period end, source URL and retrieval date for each item. Vendor ratios are hints only; missing filing data stays missing, never estimated.</p></div>}
          <p className="muted"><b>Source:</b> {detail.fundamental?.source||'Filing-first'}.</p>
          {detail.fundamental?.missing?.length>0 && <p className="muted"><b>Not in feed (verify in NGX filings):</b> {detail.fundamental.missing.join(', ')}. Missing is not zero; no P/E or yield is invented.</p>}
          <p className="muted">{detail.fundamental?.note}</p>
        </div>}
        {detail && detailTab==='sentiment' && <div>
          <MetricGrid items={[['Crowd phase',detail.sentiment?.crowd_phase||'—'],['Evidence',detail.sentiment?.crowd_evidence||'—'],['Headlines',detail.sentiment?.headline_count??0],['Fresh (≤21d)',detail.sentiment?.fresh_headline_count??'—'],['Latest headline',detail.sentiment?.latest_headline_date||'—'],['Tone score',detail.sentiment?.tone_score??'—'],['Sources',(detail.sentiment?.sources||[]).join(', ')||'—'],['Insider net (preview)',detail.sentiment?.insider?.net_shares!=null?fmt(detail.sentiment.insider.net_shares)+' shares':'—']]}/>
          {detail.sentiment?.stale && <p className="muted"><b>Stale news:</b> no headline within 21 days in this run; do not treat sentiment as current.</p>}
          {detail.sentiment?.insider?.latest && <p className="muted"><b>Latest insider preview:</b> {detail.sentiment.insider.latest.transaction_type} {fmt(detail.sentiment.insider.latest.volume)} shares at {fmt(detail.sentiment.insider.latest.price)} on {detail.sentiment.insider.latest.dealing_date} — {detail.sentiment.insider.latest.role||detail.sentiment.insider.latest.insider_name||'see NGX PDF'}.</p>}
          <p className="muted"><b>Insider flow:</b> {detail.sentiment?.insider?.note||'Verify director dealings in NGX disclosures.'}</p>
          {detail.sentiment?.headlines?.length ? <ul className="headlines">{detail.sentiment.headlines.map((h,i)=><li key={i}><span>{h.source}{h.date?` · ${h.date}`:''}{h.stale?' · stale':''}</span>{h.link?<a href={h.link} target="_blank" rel="noreferrer">{h.title}</a>:h.title}</li>)}</ul> : <p className="muted">No headlines in this run (deterministic tail or no recent BusinessDay/Google News matches).</p>}
          <p className="muted">{detail.sentiment?.note}</p>
        </div>}
        {detail && detailTab==='memo' && (detail.report_md ? <div className="memo"><Markdown>{detail.report_md}</Markdown></div> : <p className="muted">Detail memo not available for this ticker yet.</p>)}
        <p className="muted">Research prompts, not instructions. Legacy entry/target/stop stay hidden until valuation, liquidity and invalidation are verified.</p><button type="button" className="back-btn bottom-back" onClick={closeDetail}><ArrowLeft size={18}/> Back to watchlist</button>
      </section></div>}

      <footer>Equity Lens is a shared research and education desk. Not financial advice, not a stock-tip service, and no returns are guaranteed. Verify prices, filings and dividends at primary sources before any decision. Market data is delayed and vendor-derived; check Kobo/Mansa, NGN Market and NGX licence terms before public redistribution or commercial use.</footer>
    </main>

    <nav className="bottom-nav">
      {[['home',Home,'Home'],['watchlist',ListFilter,'Watchlist'],['holding',BriefcaseBusiness,'Holding'],['events',Newspaper,'Events'],['learn',BookOpen,'Learn']].map(([id,Icon,text])=>
        <button key={id} type="button" aria-current={tab===id?'page':undefined} className={tab===id?'active':''} onClick={()=>setTab(id)}><Icon size={20}/><span>{text}</span></button>)}
    </nav>
  </div>;
}
