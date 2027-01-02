import React, { useEffect, useMemo, useState } from 'react';
import { Search, RefreshCw, Home, ListFilter, Newspaper, BookOpen, ShieldAlert, BriefcaseBusiness, ArrowLeft, X, Trash2, Lock, Activity, Users, CalendarDays, ArrowUpRight, ArrowDownRight, GitCompareArrows, NotebookPen, Bell, BellRing, Download, PiggyBank } from 'lucide-react';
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
  {id:'charts',title:'Charts in plain English',intro:'Technical analysis is only about timing and crowd behaviour. It cannot tell you a business is good or a price is fair.',topics:[
    {title:'How to read the chart in 30 seconds',body:'Left is older, right is newer. The Close line is the price at the end of each trading day. Ask three questions: is it generally rising, falling or moving sideways? Is price above or below its averages? Is the move calm or wild? That is enough to start.'},
    {title:'SMA20, SMA50 and SMA200',body:'SMA means simple moving average: the average closing price over the last 20, 50 or 200 trading days. It smooths daily noise. Price above a rising SMA20 suggests short-term strength; price below suggests short-term weakness. SMA200 is the long-term trend line. An average needs that many days of history, so SMA200 cannot exist until about 200 sessions are stored.'},
    {title:'RSI-14: has it run too far, too fast?',body:'RSI scores recent momentum from 0 to 100 over 14 days. Above 70 often means stretched or overbought: buyers may be crowded, so chasing is risky. Below 30 often means oversold: it has fallen hard, but that alone does not make it cheap or safe. Between 30 and 70 is the normal zone. RSI needs at least about 15 closes and is unreliable on thinly traded stocks.'},
    {title:'MACD: is momentum turning?',body:'MACD compares a faster and a slower average to show whether momentum is strengthening or fading. When MACD is above its signal line, momentum is improving; below it, momentum is weakening. The histogram is simply the gap between them. It lags price, so treat it as confirmation, not prediction. It needs roughly 35 or more sessions before it means much.'},
    {title:'Support and resistance',body:'Support is a price area where buyers stepped in before, so falls slowed there. Resistance is where sellers stepped in before, so rises stalled there. They are zones, not magic walls: prices break through them, especially on news or thin trading. Near resistance, reward may be limited; near support, risk is clearer only if the business and liquidity still pass.'},
    {title:'Volume: how many shares changed hands',body:'Volume shows participation. A rise on much higher volume than usual means many buyers agreed; a rise on tiny volume can be one order moving a thin stock. Equity Lens compares latest volume with its 20-day average: 2x means double the usual activity. Low volume also warns that selling later may be hard.'},
    {title:'ATR-14 and volatility: how wild is the ride?',body:'ATR is the average true range: roughly how much the price typically moves in a day, in naira or dollars. Volatility expresses movement as a percentage. Higher ATR or volatility means bigger daily swings, so position size should be smaller and stop or review levels need more room. A calm stock and a wild stock should never be sized the same.'},
    {title:'Why some stocks show no technical analysis',body:'Indicators need history. A chart needs at least 2 sessions, SMA20 needs 20 closes, SMA50 needs 50, SMA200 needs 200, and RSI and MACD need several weeks. Some NGX names trade rarely or the free data feed returns only a few sessions, so Equity Lens shows a dash rather than inventing a line. Daily snapshots are now stored, so history builds over time.'},
    {title:'What to do while history is incomplete',body:'Wait on timing. Use the Fundamental and Sentiment tabs, check liquidity and filings, add the stock to your paper diary, and revisit when more sessions exist. Missing technicals is a reason to slow down, not a reason to guess. Never buy only because a chart is missing or because one indicator flashes green.'},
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
    {title:'Avoid / Insufficient data',body:'Avoid means risk fails the gate. Insufficient data means evidence is missing: thin price history, no filing fundamentals in feed, conflicted prices, or no fresh news. It is a wait-and-verify label, not a verdict on the company. Each stock detail now lists exactly what is missing and what would fill it.'},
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



function cleanMemo(md){
  return String(md||'')
    .replace(/\b(None|nan|NaN|inf|-inf)\b/g,'not available')
    .replace(/\[\]|\{\}/g,'not available')
    .replace(/^.*\b(computed in python|python dict|python list)\b.*$/gim,'')
    .replace(/\n{3,}/g,'\n\n').trim();
}
function normalizeHeadlines(items){
  const byKey=new Map();
  for(const raw of items||[]){
    if(!raw?.title) continue;
    let title=String(raw.title).replace(/\s+/g,' ').trim();
    let publisher=raw.publisher||'';
    if((raw.source==='Google News'||!raw.source)&&!publisher&&title.includes(' - ')){
      const parts=title.split(' - '); publisher=parts.pop().trim(); title=parts.join(' - ').trim();
    }
    const published=raw.published_at||raw.date||null;
    const dt=published?new Date(published):null;
    const validDate=dt&&!Number.isNaN(dt.getTime());
    const age=raw.age_days??(validDate?Math.max(0,Math.floor((Date.now()-dt.getTime())/86400000)):null);
    const item={title,source:raw.source||'News',publisher,link:raw.link||'',
      published_at:validDate?dt.toISOString():null,date:validDate?dt.toISOString().slice(0,10):null,
      age_days:age,stale:raw.stale??(age!=null&&age>21)};
    const titleKey=title.toLowerCase().replace(/[^a-z0-9 ]/g,'').replace(/\s+/g,' ').trim();
    const linkKey=item.link?item.link.replace(/[?#].*$/,'').replace(/\/$/,'').toLowerCase():'';
    const rank=[item.published_at?1:0,item.source==='BusinessDay'?1:0,item.link?1:0,title.length];
    const existing=byKey.get(titleKey)||(linkKey&&byKey.get(linkKey));
    if(!existing||rank.join(',')>existing.rank.join(',')){
      const entry={rank,item}; byKey.set(titleKey,entry); if(linkKey)byKey.set(linkKey,entry);
    }
  }
  return [...new Set([...byKey.values()].map(x=>x.item))]
    .sort((a,b)=>(b.published_at||'').localeCompare(a.published_at||'')||Number(b.source==='BusinessDay')-Number(a.source==='BusinessDay'))
    .slice(0,12);
}
function sentimentView(detail){
  const raw=detail?.sentiment||{}; const headlines=normalizeHeadlines(raw.headlines);
  const fresh=headlines.filter(h=>h.age_days!=null&&h.age_days<=21);
  return {...raw,headlines,headline_count:headlines.length,fresh_headline_count:fresh.length,
    stale_headline_count:headlines.filter(h=>h.stale).length,
    latest_headline_date:headlines.find(h=>h.date)?.date||raw.latest_headline_date||null,
    stale:headlines.length>0&&fresh.length===0,
    sources:[...new Set(headlines.map(h=>h.source).filter(Boolean))],
    crowd_phase:raw.crowd_phase||'insufficient evidence',
    crowd_evidence:raw.crowd_evidence||'No crowd evidence in this detail file',
    tone_score:raw.tone_score??0,insider:raw.insider||{note:'Verify director dealings in NGX disclosures.'},
    note:raw.note||'BusinessDay first for NGX, Google News second; headlines are sentiment context, NGX filings are truth.'};
}
function formatSync(value){
  if(!value) return 'unknown';
  const d=new Date(value); if(Number.isNaN(d.getTime())) return 'unknown';
  return d.toLocaleString('en-GB',{timeZone:'Africa/Lagos',day:'numeric',month:'short',hour:'2-digit',minute:'2-digit'})+' WAT';
}

function fmt(v,suffix=''){return v==null||v===''||!Number.isFinite(Number(v))?'—':Number(v).toLocaleString(undefined,{maximumFractionDigits:2})+suffix;}

const TA_GLOSSARY=[
 ['Close','The last traded price of the day. The main chart line connects daily closes.'],
 ['Trend','The general direction: rising, falling or sideways. One green day is not a trend.'],
 ['SMA20 / SMA50 / SMA200','Average close over the last 20, 50 or 200 trading days. Above a rising average suggests strength; below suggests weakness. Each needs that many sessions of history.'],
 ['RSI-14','Momentum score from 0 to 100. Above 70 can mean stretched and crowded; below 30 can mean oversold after a hard fall. Neither is an automatic buy or sell.'],
 ['MACD','Compares fast and slow averages. Above its signal line, momentum is improving; below it, momentum is weakening. It confirms, it does not predict.'],
 ['Support','A price zone where buyers stepped in before and falls slowed. A zone, not a guaranteed floor.'],
 ['Resistance','A price zone where sellers stepped in before and rises stalled. A zone, not a guaranteed ceiling.'],
 ['Volume','How many shares changed hands. Compare it with the 20-day average: high volume means broad participation, tiny volume means one order can move the price.'],
 ['ATR-14','Average daily price range. Bigger ATR means wilder daily swings, so smaller position size.'],
 ['Volatility','How much price moves, as a percentage. Higher means a rougher ride and more room needed for being wrong.'],
 ['Drawdown from 90d high','How far price has fallen from its highest point in about 90 days. A big drawdown is a question to investigate, not proof of a bargain.'],
 ['History sessions','How many trading days of price data Equity Lens has for this stock. Fewer sessions means fewer indicators can be calculated honestly.'],
];
function numOrNull(v){const n=Number(v);return v!=null&&v!==''&&Number.isFinite(n)?n:null;}

function dataGapsFor(stock,detail){
  const gaps=[...(detail?.data_gaps||stock?.data_gaps||[])];
  const sessions=detail?.technical?.history_days??stock?.history_days;
  const thinPlaceholder=stock?.rsi===50&&(stock?.volatility===0||stock?.volatility==null);
  if(!gaps.length){
    if(sessions!=null&&sessions<20) gaps.push(`Thin price history: ${sessions} session(s) stored, so SMA20, RSI and MACD cannot be calculated honestly yet. Daily snapshots now accumulate, so this fills over time.`);
    else if(thinPlaceholder) gaps.push('Thin price history: RSI 50 and volatility 0 in older data are placeholders, not real readings. Treat technicals as unavailable until 20+ sessions accumulate.');
    if(stock?.market==='NGX') gaps.push('Dividend history and NGX filing links are in the feed. EPS/P/E, book value, dividend cover, cash flow and debt still need the filing itself.');
    if(stock?.market==='US') gaps.push('US price is single-source; fundamentals come from SEC filings. No second price witness yet.');
    if(!stock?.headline_count) gaps.push('No fresh headlines in this run: sentiment is insufficient evidence until a dated item or filing is checked.');
    if(stock?.crowd_phase==='insufficient evidence') gaps.push('Crowd phase is insufficient evidence: year-to-date move and insider flow are not complete enough to name a phase. That means wait and verify, not buy or avoid.');
  }
  return {gaps,sessions,thin:(sessions!=null&&sessions<20)||thinPlaceholder};
}
function DataCompleteness({stock,detail}){
  const {gaps,sessions}=dataGapsFor(stock,detail);
  if(!gaps.length) return null;
  return <section className="data-gaps" aria-label="Data completeness"><strong>What data is missing, in plain English</strong>
    <p>“Insufficient data” does not mean the company is bad. It means Equity Lens does not yet have enough evidence to judge timing or value honestly, so it shows a dash instead of inventing a number.{sessions!=null?` Price history stored: ${sessions} session(s). SMA20 needs 20, SMA50 needs 50, SMA200 needs 200.`:''}</p>
    <ul>{gaps.map((g,i)=><li key={i}>{g}</li>)}</ul>
    <p><b>What to do:</b> slow down, read Fundamental and Sentiment, check the NGX filing, use the paper diary, and revisit as history builds.</p></section>;
}

function TechnicalGuide({detail,stock}){
 const t=detail?.technical||{};
 const series=(t.series||detail?.price_history||[]).filter(x=>(x.close??x.Close)!=null&&Number.isFinite(Number(x.close??x.Close)));
 const sessions=numOrNull(t.history_days)??series.length;
 const price=numOrNull(stock?.price)??numOrNull(series[series.length-1]?.close??series[series.length-1]?.Close);
 const sma20=numOrNull(t.sma_20),sma50=numOrNull(t.sma_50),rsi=numOrNull(t.rsi_14);
 const macd=numOrNull(t.macd),signal=numOrNull(t.macd_signal),hist=numOrNull(t.macd_hist);
 const support=numOrNull(t.support_90d),resistance=numOrNull(t.resistance_90d),atr=numOrNull(t.atr_14);
 const volRatio=(numOrNull(t.volume_latest)&&numOrNull(t.volume_avg_20))?t.volume_latest/t.volume_avg_20:null;
 const lines=[];
 if(sessions<20){
   lines.push(`Only ${sessions} session${sessions===1?'':'s'} of price history is stored for this stock, so most indicators cannot be calculated honestly yet. SMA20 needs 20 closes, SMA50 needs 50 and SMA200 needs 200.`);
   lines.push('What to do: wait on timing. Read the Fundamental and Sentiment tabs, check liquidity and filings, use the paper diary, and revisit as daily snapshots build history. A dash here means “not enough evidence”, not “bad stock” and not “buy”.');
 } else {
   if(t.trend) lines.push(`Trend reads “${t.trend}”. In plain English, that is the general direction of recent closes, not a promise about tomorrow.`);
   if(price!=null&&sma20!=null) lines.push(price>=sma20?`Price is above its 20-day average (${fmt(sma20)}), so short-term buyers have recently been in control. That can also mean the easy move has happened, so check valuation before chasing.`:`Price is below its 20-day average (${fmt(sma20)}), so short-term sellers have recently been in control. Falling does not automatically mean cheap; find out why first.`);
   if(sma20!=null&&sma50!=null) lines.push(sma20>=sma50?'The 20-day average sits above the 50-day average, which usually means the shorter-term trend is stronger than the medium-term trend.':'The 20-day average sits below the 50-day average, which usually means short-term weakness inside the medium-term picture.');
   if(rsi!=null) lines.push(rsi>70?`RSI is ${fmt(rsi)}, above 70. Momentum looks stretched: buyers may be crowded and a pause or pullback would be normal. This is a warning against chasing, not a sell instruction.`:(rsi<30?`RSI is ${fmt(rsi)}, below 30. The stock looks oversold after a hard fall, but oversold can stay oversold if the business or liquidity is weak. Investigate the cause before calling it a bargain.`:`RSI is ${fmt(rsi)}, inside the normal 30 to 70 zone. Momentum is neither obviously stretched nor washed out.`));
   if(macd!=null&&signal!=null) lines.push(macd>=signal?'MACD is above its signal line, so momentum is improving or holding up. Treat it as confirmation of the trend, not a prediction.':'MACD is below its signal line, so momentum is weakening. Treat it as a caution flag and look for fundamental or news reasons.');
   else if(hist!=null) lines.push(hist>=0?'The MACD histogram is positive, so momentum is leaning up. It confirms; it does not predict.':'The MACD histogram is negative, so momentum is leaning down. It is a caution flag, not a verdict.');
   if(price!=null&&support!=null&&resistance!=null&&resistance>support){
     const pos=(price-support)/(resistance-support)*100;
     lines.push(`Support is near ${fmt(support)} and resistance near ${fmt(resistance)}. Price sits about ${fmt(Math.max(0,Math.min(100,pos)))}% of the way from support to resistance. Near resistance, upside may stall; near support, risk is clearer only if quality and liquidity pass. These are zones, not walls.`);
   }
   if(volRatio!=null) lines.push(volRatio>=1.5?`Latest volume is about ${fmt(volRatio,'x')} the 20-day average, so participation is unusually high. Moves with broad participation deserve more attention, in either direction.`:(volRatio<0.5?`Latest volume is only about ${fmt(volRatio,'x')} the 20-day average. Trading is thin, so one order can move the price and selling later may be harder.`:`Latest volume is about ${fmt(volRatio,'x')} the 20-day average, close to normal participation.`));
   if(atr!=null&&price) lines.push(`ATR-14 is ${fmt(atr)}, roughly ${fmt(atr/price*100,'%')} of price. That is the typical daily swing: expect moves of about that size without panicking, and size any position for that roughness.`);
   if(sessions<50) lines.push(`History is still short (${sessions} sessions), so SMA50, SMA200 and MACD readings are missing or fragile. Give the chart less weight until more sessions build up.`);
   else if(sessions<200) lines.push(`History is ${sessions} sessions, enough for short and medium indicators, but SMA200 needs 200 sessions, so the long-term trend line is not available yet.`);
 }
 return <section className="ta-guide" aria-label="Technical analysis in plain English">
  <h4>How to read this chart, in plain English</h4>
  <ol className="ta-steps">
   <li><b>Direction first:</b> left is older, right is newer. Is the Close line generally rising, falling or sideways?</li>
   <li><b>Then averages:</b> SMA20 and SMA50 smooth the noise. Price above them suggests strength; below suggests weakness.</li>
   <li><b>Then stretch and participation:</b> RSI shows if momentum ran too far, volume shows if many people took part, ATR shows how wild the daily ride is.</li>
  </ol>
  <div className="ta-reading"><strong>What this stock’s chart is saying</strong>
   {lines.length?<ul className="plain-list">{lines.map(x=><li key={x}>{x}</li>)}</ul>:<p className="muted">Not enough technical evidence in this run. Wait, check fundamentals, sentiment and liquidity, and revisit when more price history exists.</p>}
  </div>
  <details className="ta-glossary"><summary>Beginner glossary: SMA, RSI, MACD, support, volume, ATR</summary>
   <dl>{TA_GLOSSARY.map(([term,def])=><div key={term}><dt>{term}</dt><dd>{def}</dd></div>)}</dl>
   <p className="muted">Full lessons are in the Learn tab under “Charts in plain English”. Technicals help with timing only; they never prove a business is good or a price is fair.</p>
  </details>
 </section>;
}

function Chart({series,support,resistance}){
 const pts=(series||[]).filter(x=>Number.isFinite(Number(x.close)));
 if(pts.length<2) return <p className="muted">Not enough price history to draw an honest chart yet: a line needs at least 2 sessions, and indicators need far more. The latest consensus close is shown in the metrics below. Equity Lens will not invent a line; daily snapshots build this history over time.</p>;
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
 useEffect(()=>{let live=true; if(!ticker){setDetail(null);return;} fetch(`${import.meta.env.BASE_URL}data/details/${ticker}.json?v=${Date.now()}`,{cache:'no-store'}).then(r=>r.ok?r.json():null).then(d=>{if(live)setDetail(d&&d.symbol===ticker?d:null);}).catch(()=>{if(live)setDetail(null);}); return()=>{live=false;};},[ticker]);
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
 const rows=picked.map(sym=>stocks.find(x=>x.symbol===sym)).filter(Boolean);
 const setAt=(i,v)=>setPicked(prev=>prev.map((x,j)=>j===i?v:x));
 const metrics=[['Price',x=>money(x)],['Label',x=>normalizeLabel(x.recommendation)],['Sector',x=>x.sector||SECTORS[x.symbol]||'—'],['Change',x=>x.change_pct!=null?Number(x.change_pct).toFixed(2)+'%':'—'],['Technical',x=>x.technical_score??'—'],['Fundamental',x=>x.fundamental_score??'—'],['Sentiment',x=>x.sentiment_score??'—'],['Risk score',x=>x.risk_score??'—'],['RSI',x=>fmt(x.rsi)],['Volatility',x=>fmt(x.volatility,'%')],['Crowd phase',x=>x.crowd_phase||'—'],['Consensus',x=>x.confidence||'—'],['Value traded',x=>fmt(x.value_traded)],['Headlines',x=>x.headline_count??'—'],['Latest headline',x=>x.latest_headline_date||'—']];
 return <section className="panel compare-panel" aria-label="Compare stocks">
  <div className="panel-head"><h3><GitCompareArrows size={17}/> Compare stocks</h3><span>Up to 3, saved on this device</span></div>
  <p className="muted">Side-by-side research prompts, not a ranking or buy list. Compare like with like where possible, then verify filings, valuation and liquidity in each detail drawer.</p>
  <div className="compare-selects">{[0,1,2].map(i=><label key={i}>Stock {i+1}<select value={picked[i]||''} onChange={e=>setAt(i,e.target.value)}><option value="">None</option>{stocks.map(x=><option key={x.symbol} value={x.symbol}>{x.symbol} · {x.name}</option>)}</select></label>)}</div>
  {rows.length?<div className="compare-scroll"><table className="compare-table"><thead><tr><th>Metric</th>{rows.map(x=><th key={x.symbol}>{x.symbol}<small>{x.name}</small></th>)}</tr></thead><tbody>{metrics.map(([name,fn])=><tr key={name}><th>{name}</th>{rows.map(x=><td key={x.symbol}>{fn(x)}</td>)}</tr>)}</tbody></table></div>:<p className="muted">Choose at least one stock from the current data file.</p>}
 </section>;
}
const PAPER_KEY='equity-lens-paper-diary-v1';
const ALERTS_KEY='equity-lens-alerts-v1';
function loadLocal(key,fallback){try{const v=JSON.parse(localStorage.getItem(key));return v??fallback;}catch{return fallback;}}
function PaperDiary({stocks}){
 const [entries,setEntries]=useState(()=>loadLocal(PAPER_KEY,[]));
 const [ticker,setTicker]=useState('ZENITHBANK'); const [thesis,setThesis]=useState(''); const [invalidation,setInvalidation]=useState('');
 useEffect(()=>{try{localStorage.setItem(PAPER_KEY,JSON.stringify(entries));}catch{}},[entries]);
 const stock=stocks.find(x=>x.symbol===ticker);
 const add=()=>{if(!stock)return; setEntries(e=>[{id:Date.now(),date:new Date().toISOString().slice(0,10),symbol:ticker,label:normalizeLabel(stock.recommendation),price:stock.price,crowd_phase:stock.crowd_phase||'',confidence:stock.confidence||'',thesis,invalidation,review_date:'',outcome:''},...e]); setThesis('');setInvalidation('');};
 const update=(id,k,v)=>setEntries(e=>e.map(x=>x.id===id?{...x,[k]:v}:x));
 const download=()=>{const blob=new Blob([JSON.stringify(entries,null,2)],{type:'application/json'});const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download='equity-lens-paper-diary.json';a.click();URL.revokeObjectURL(a.href);};
 return <section className="panel paper-panel" aria-label="Paper diary">
  <div className="panel-head"><h3><NotebookPen size={17}/> Paper diary</h3><span>Local device only</span></div>
  <p className="muted">Record a label before knowing the outcome. Review later with fees, spread and benchmark in mind. This is how Equity Lens earns trust; no ML probability is shown until calibration is proven.</p>
  <div className="holding-form">
   <label>Ticker<select value={ticker} onChange={e=>setTicker(e.target.value)}>{stocks.map(x=><option key={x.symbol} value={x.symbol}>{x.symbol} · {normalizeLabel(x.recommendation)} · {money(x)}</option>)}</select></label>
   <label>Thesis<input value={thesis} onChange={e=>setThesis(e.target.value)} placeholder="Why this label might work"/></label>
   <label className="wide">Invalidation<input value={invalidation} onChange={e=>setInvalidation(e.target.value)} placeholder="What fact would prove this wrong?"/></label>
  </div>
  <div className="button-row"><button type="button" className="text-btn" onClick={add} disabled={!stock}>Add paper signal</button><button type="button" className="text-btn" onClick={download} disabled={!entries.length}><Download size={15}/> Export JSON</button><button type="button" className="text-btn danger" onClick={()=>setEntries([])} disabled={!entries.length}><Trash2 size={15}/> Clear diary</button></div>
  {entries.length?<ul className="diary-list">{entries.map(x=>{const now=stocks.find(y=>y.symbol===x.symbol);const move=now&&x.price?((now.price/x.price-1)*100):null;return <li key={x.id}><div><strong>{x.date} · {x.symbol}</strong><span>{x.label} at {fmt(x.price)} · crowd {x.crowd_phase||'—'} · confidence {x.confidence||'—'}{move!=null?` · now ${move>=0?'+':''}${move.toFixed(1)}% before costs`:''}</span>{x.thesis&&<p><b>Thesis:</b> {x.thesis}</p>}{x.invalidation&&<p><b>Invalidation:</b> {x.invalidation}</p>}</div><label>Review date<input type="date" value={x.review_date||''} onChange={e=>update(x.id,'review_date',e.target.value)}/></label><label>Outcome<input value={x.outcome||''} onChange={e=>update(x.id,'outcome',e.target.value)} placeholder="Worked / failed / still open"/></label><button type="button" className="text-btn danger" onClick={()=>setEntries(e=>e.filter(y=>y.id!==x.id))}>Delete</button></li>;})}</ul>:<p className="muted">No paper signals yet. Add one when a label interests you, especially Entry zone, and review it honestly later.</p>}
 </section>;
}
function AlertsPanel({stocks}){
 const [alerts,setAlerts]=useState(()=>loadLocal(ALERTS_KEY,[]));
 const [ticker,setTicker]=useState('ZENITHBANK'); const [kind,setKind]=useState('price_above'); const [value,setValue]=useState('');
 useEffect(()=>{try{localStorage.setItem(ALERTS_KEY,JSON.stringify(alerts));}catch{}},[alerts]);
 const triggered=a=>{const x=stocks.find(y=>y.symbol===a.ticker); if(!x)return false; if(a.kind==='price_above')return Number(x.price)>=Number(a.value); if(a.kind==='price_below')return Number(x.price)<=Number(a.value); if(a.kind==='label_is')return normalizeLabel(x.recommendation)===a.value; if(a.kind==='crowd_is')return String(x.crowd_phase||'').toLowerCase().includes(String(a.value).toLowerCase()); return false;};
 const add=()=>{if(!ticker||!value)return; setAlerts(a=>[{id:Date.now(),ticker,kind,value,created:new Date().toISOString().slice(0,10)},...a]); setValue('');};
 const notify=async()=>{if(!('Notification' in window)){alert('Browser notifications are not supported here. Alerts still show in-app when data refreshes.');return;} const p=await Notification.requestPermission(); if(p==='granted')new Notification('Equity Lens alerts on',{body:'In-app alerts will be checked when Equity Lens data refreshes. No server push is configured yet.'});};
 return <section className="panel alerts-panel" aria-label="Alerts">
  <div className="panel-head"><h3><Bell size={17}/> Alerts</h3><span>In-app, local device</span></div>
  <p className="muted">Price, label and crowd-phase alerts are checked against the latest published Equity Lens data when you open or refresh the app. This is not real-time or server push yet; delayed data can trigger late. Dividend qualification and insider alerts need filing/insider feeds before they can be trusted.</p>
  <div className="holding-form">
   <label>Ticker<select value={ticker} onChange={e=>setTicker(e.target.value)}>{stocks.map(x=><option key={x.symbol} value={x.symbol}>{x.symbol} · {money(x)}</option>)}</select></label>
   <label>Condition<select value={kind} onChange={e=>setKind(e.target.value)}><option value="price_above">Price at or above</option><option value="price_below">Price at or below</option><option value="label_is">Label becomes</option><option value="crowd_is">Crowd phase contains</option></select></label>
   <label className="wide">{kind.startsWith('price')?'Price level':kind==='label_is'?'Label (Watch, Research deeper, Entry zone, Avoid)':'Crowd text (e.g. distribution)'}<input value={value} onChange={e=>setValue(e.target.value)} placeholder={kind.startsWith('price')?'120.00':kind==='label_is'?'Entry zone':'distribution'}/></label>
  </div>
  <div className="button-row"><button type="button" className="text-btn" onClick={add}>Add alert</button><button type="button" className="text-btn" onClick={notify}><BellRing size={15}/> Enable browser notification</button><button type="button" className="text-btn danger" onClick={()=>setAlerts([])} disabled={!alerts.length}>Clear alerts</button></div>
  {alerts.length?<ul className="diary-list">{alerts.map(a=>{const x=stocks.find(y=>y.symbol===a.ticker);const hit=triggered(a);return <li key={a.id} className={hit?'alert-hit':''}><div><strong>{a.ticker} · {a.kind.replaceAll('_',' ')} {a.value}</strong><span>{hit?'Triggered in latest data':'Not triggered'} · latest {x?money(x):'—'} · {x?normalizeLabel(x.recommendation):'—'} · crowd {x?.crowd_phase||'—'} · created {a.created}</span></div><button type="button" className="text-btn danger" onClick={()=>setAlerts(prev=>prev.filter(y=>y.id!==a.id))}>Delete</button></li>;})}</ul>:<p className="muted">No alerts yet.</p>}
 </section>;
}

function fmtNgn(v){const n=Number(v);if(!Number.isFinite(n))return '—';if(Math.abs(n)>=1e12)return '₦'+(n/1e12).toFixed(2)+'trn';if(Math.abs(n)>=1e9)return '₦'+(n/1e9).toFixed(1)+'bn';if(Math.abs(n)>=1e6)return '₦'+(n/1e6).toFixed(1)+'m';return '₦'+n.toLocaleString('en-NG',{maximumFractionDigits:0});}
function FundsTab({data}){
 const [q,setQ]=useState(''); const [sort,setSort]=useState('featured'); const [visible,setVisible]=useState(12);
 const [amount,setAmount]=useState('100000'); const [months,setMonths]=useState('12'); const [pick,setPick]=useState('');
 const funds=data?.funds||[];
 const shown=useMemo(()=>{let list=funds.filter(f=>!q||(f.name+' '+f.manager).toLowerCase().includes(q.toLowerCase()));
  if(sort==='yield')list=[...list].sort((a,b)=>(b.yield_pct||0)-(a.yield_pct||0));
  else if(sort==='size')list=[...list].sort((a,b)=>(b.nav_ngn||0)-(a.nav_ngn||0));
  else list=[...list].sort((a,b)=>(b.featured-a.featured)||((b.yield_pct||0)-(a.yield_pct||0)));
  return list;},[funds,q,sort]);
 const chosen=funds.find(f=>f.name===pick)||funds.find(f=>f.featured)||funds[0];
 const amt=Number(amount)||0, m=Number(months)||0, y=chosen?.yield_pct||0;
 const gross=amt*y/100*m/12;
 if(!data) return <section className="panel"><div className="panel-head"><h3>Funds</h3></div><p className="muted">Fund data loads with the next pipeline run. SEC weekly NAV is the primary source; no yield is shown until it is sourced and dated.</p></section>;
 return <section className="panel funds-panel" aria-label="Money market and mutual funds">
  <div className="panel-head"><div><h3>Money market funds</h3><p className="muted">Nigerian MMFs from SEC weekly NAV. Yield is annualised, moves weekly, and is not guaranteed ROI.</p></div><span>{data.count} funds</span></div>
  <p className="muted"><b>Source:</b> {data.source} · <b>Week ended {data.week_ended}</b>{data.stale?' · STALE, verify before acting':''}. SEC publishes weekly with a lag, especially around holidays, so this is the latest sourced week, not necessarily this calendar week. {data.note} {data.source_url&&<a href={data.source_url} target="_blank" rel="noreferrer">SEC source</a>}</p>
  <div className="learn-grid">
   <article className="learn-card"><strong>What is an MMF, in plain English?</strong><p>Many people pool money; a manager buys short-term Treasury bills, commercial paper and bank placements. You earn the pool's income minus fees. It is usually steadier than stocks, but it is not a bank deposit and not NDIC-insured.</p></article>
   <article className="learn-card"><strong>How to read the yield</strong><p>17% p.a. means about ₦17,000 gross in a year on ₦100,000 if that rate held all year. It will not hold exactly: next week's SEC figure can rise or fall. Compare yield with fund size, manager, fees, minimum and redemption terms, not yield alone.</p></article>
  </div>
  <div className="holding-form funds-calc">
   <label>Calculator fund<select value={chosen?.name||''} onChange={e=>setPick(e.target.value)}>{funds.map(f=><option key={f.name} value={f.name}>{f.name} · {f.yield_pct!=null?Number(f.yield_pct).toFixed(2):'—'}% p.a.</option>)}</select></label>
   <label>Amount (₦)<input inputMode="numeric" value={amount} onChange={e=>setAmount(e.target.value.replace(/[^0-9.]/g,''))}/></label>
   <label>Months<input inputMode="numeric" value={months} onChange={e=>setMonths(e.target.value.replace(/[^0-9.]/g,''))}/></label>
  </div>
  <p className="muted"><b>Illustration only:</b> {fmtNgn(amt)} at {y}% p.a. for {m} month{m===1?'':'s'} ≈ <b>{fmtNgn(gross)} gross</b> (about {fmtNgn(m?gross/m:0)}/month) before tax, fees and rate changes. Past SEC yield does not promise this result.</p>
  <label className="search"><span className="sr-only">Search fund or manager</span><Search size={18} aria-hidden="true"/><input type="search" value={q} onChange={e=>setQ(e.target.value)} placeholder="Search fund or manager, e.g. Stanbic, ARM, Coronation"/></label>
  <div className="chips">{[['featured','Featured first'],['yield','Highest yield'],['size','Largest fund']].map(([id,text])=><button key={id} type="button" aria-pressed={sort===id} className={sort===id?'chip active':'chip'} onClick={()=>setSort(id)}>{text}</button>)}</div>
  <p className="muted">Showing {Math.min(visible,shown.length)} of {shown.length} funds. Featured means familiar/large managers first, not best yield; use Highest yield to rank by SEC yield.</p><div className="funds-list">{shown.slice(0,visible).map(f=><article key={f.name} className="fund-card">
   <div className="fund-head"><div><strong>{f.name}</strong>{f.featured?<span className="badge">Featured</span>:null}<small>{f.manager}</small></div><div className="fund-yield"><strong>{f.yield_pct!=null?f.yield_pct.toFixed(2)+'%':'—'}</strong><small>p.a. SEC week {data.week_ended}</small></div></div>
   <div className="fund-meta"><span>Fund size <b>{fmtNgn(f.nav_ngn)}</b></span><span>Unitholders <b>{f.unitholders?Number(f.unitholders).toLocaleString('en-NG'):'—'}</b></span><span>Unit price <b>{f.unit_price!=null?'₦'+Number(f.unit_price).toLocaleString('en-NG',{maximumFractionDigits:4}):'—'}</b></span></div>
   <p><b>Access:</b> {f.access}. <b>Minimum:</b> {f.minimum_note}.</p>
   <p className="muted"><b>Risk:</b> {f.risk} <b>Liquidity:</b> {f.liquidity}</p>
  </article>)}</div>
  {shown.length>visible&&<button type="button" className="chip" onClick={()=>setVisible(v=>v+12)}>Show more funds ({shown.length-visible} remaining)</button>}{!shown.length&&<p className="muted">No funds match that search.</p>}
  <h3 className="funds-subhead">Platforms and access</h3>
  <div className="learn-grid">{(data.platforms||[]).map(p=><article key={p.name} className="learn-card"><strong>{p.name}</strong><p>{p.note}</p></article>)}</div>
  <h3 className="funds-subhead">Platform savings, separate from MMFs</h3>
  <p className="muted">Dated snapshot {data.platform_savings_as_of||''}. These are app/bank savings products, not SEC money market funds. Base, locked and promo rates are labelled separately. OPay figures are reported app terms as of {data.platform_savings_as_of||'the snapshot date'}; verify live in the OPay app before depositing. {data.platform_savings_note||''}</p>
  <div className="funds-list">{(data.platform_savings||[]).map(p=><article key={p.platform+p.product} className="fund-card">
   <div className="fund-head"><div><strong>{p.platform} {p.product}</strong><small>{p.rate_type}</small></div><div className={/promo/i.test(p.rate_type||'')?'fund-yield promo-yield':'fund-yield'}><strong>{p.rate_label}</strong>{/promo/i.test(p.rate_type||'')&&<small>PROMO, conditional</small>}</div></div>
   <p><b>Cap/tier:</b> {p.cap}</p><p><b>Lock/access:</b> {p.lock}</p>{p.protection&&<p><b>Protection:</b> {p.protection}</p>}{p.source&&<p className="muted"><b>Source:</b> {p.source}</p>}<p className="muted">{p.note}</p>
  </article>)}</div>
  {data.treasury_bills&&<><h3 className="funds-subhead">Treasury bills</h3><p className="muted">{data.treasury_bills.as_of} · {data.treasury_bills.source}. {data.treasury_bills.note}</p><div className="learn-grid">{data.treasury_bills.bills.map(b=><article key={b.tenor} className="learn-card"><strong>{b.tenor} T-bill</strong><p>Stop rate <b>{b.stop_rate_pct}%</b> · effective yield about <b>{b.effective_yield_pct}%</b>. Locked to maturity unless sold early.</p></article>)}</div></>}
  <p className="muted disclaimer"><ShieldAlert size={15}/> Education only, not financial advice or a recommendation. Verify SEC registration, current yield, fees, minimum, holding period and redemption terms with the manager or platform before investing.</p>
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
  const [dataStatus,setDataStatus]=useState(null); const [autoEvents,setAutoEvents]=useState([]); const [fundsData,setFundsData]=useState(null); const [detailTab,setDetailTab]=useState('technical'); const [detailOpen,setDetailOpen]=useState(false);
  const openStock=(symbol)=>{setDetail(null);setSelected(symbol);setDetailTab('technical');setDetailOpen(true);};
  const closeDetail=()=>{setDetailOpen(false);setTab('watchlist');};
  useEffect(()=>{if(!detailOpen)return; const prev=document.body.style.overflow; document.body.style.overflow='hidden'; const onKey=e=>{if(e.key==='Escape')closeDetail();}; window.addEventListener('keydown',onKey); return()=>{document.body.style.overflow=prev;window.removeEventListener('keydown',onKey);};},[detailOpen]);

  const loadSummary=async()=>{
    setLoading(true); setError('');
    try{
      const res=await fetch(`${import.meta.env.BASE_URL}data/summary.json?v=${Date.now()}`,{cache:'no-store'});
      if(!res.ok) throw new Error('Research data not found yet. Run the daily pipeline first.');
      const data=await res.json();
      try{ const sr=await fetch(`${import.meta.env.BASE_URL}data/status.json?v=${Date.now()}`,{cache:'no-store'}); if(sr.ok) setDataStatus(await sr.json()); }catch{}
      try{ const er=await fetch(`${import.meta.env.BASE_URL}data/events.json?v=${Date.now()}`,{cache:'no-store'}); if(er.ok){ const ej=await er.json(); setAutoEvents(Array.isArray(ej.events)?ej.events:[]); } }catch{}
      try{ const fr=await fetch(`${import.meta.env.BASE_URL}data/funds.json?v=${Date.now()}`,{cache:'no-store'}); if(fr.ok) setFundsData(await fr.json()); }catch{}
      setStocks(Array.isArray(data)?data:[]);
      if(data?.length) setSelected(data[0].symbol);
    }catch(e){ setError(e.message||'Failed to load research data.'); }
    finally{ setLoading(false); }
  };
  useEffect(()=>{ loadSummary(); },[]);
  useEffect(()=>{
    if(!selected) return;
    let live=true; setDetail(null);
    fetch(`${import.meta.env.BASE_URL}data/details/${selected}.json?v=${Date.now()}`,{cache:'no-store'})
      .then(r=>r.ok?r.json():null).then(d=>{if(live)setDetail(d&&d.symbol===selected?d:null);}).catch(()=>{if(live)setDetail(null);});
    return ()=>{live=false;};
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
  const marketOverview=useMemo(()=>{
    const ngx=stocks.filter(s=>s.market==='NGX');
    const changed=ngx.filter(s=>Number.isFinite(Number(s.change_pct)));
    const advancers=changed.filter(s=>Number(s.change_pct)>0).length;
    const decliners=changed.filter(s=>Number(s.change_pct)<0).length;
    const unchanged=changed.length-advancers-decliners;
    const valueTraded=ngx.reduce((sum,s)=>sum+(Number(s.value_traded)||0),0);
    const medium=ngx.filter(s=>s.confidence==='Medium').length;
    const conflicts=ngx.filter(s=>s.confidence==='Conflict').length;
    const sorted=[...changed].map(s=>Number(s.change_pct)).sort((a,b)=>a-b);
    const median=sorted.length?sorted[Math.floor(sorted.length/2)]:null;
    const latestHeadline=stocks.map(s=>s.latest_headline_date).filter(Boolean).sort().at(-1)||null;
    return {ngxCount:ngx.length,advancers,decliners,unchanged,valueTraded,medium,conflicts,median,latestHeadline};
  },[stocks]);
  const sentiment=sentimentView(detail);
  const initialLoading=loading&&!stocks.length;
  const filtersActive=Boolean(query)||label!=='ALL'||sector!=='ALL';
  const clearFilters=()=>{setQuery('');setLabel('ALL');setSector('ALL');};

  return <div className="app"><a className="skip-link" href="#main-content">Skip to research</a>
    <aside className="sidebar">
      <div className="brand"><div className="logo">◉</div><div><strong>Equity Lens</strong><span>NGX-first research desk</span></div></div>
      <p className="welcome">A shared research desk<br/><b>Learn before you leap</b></p>
      {[['home',Home,'Overview'],['watchlist',ListFilter,'Watchlist'],['funds',PiggyBank,'Funds'],['holding',BriefcaseBusiness,'My holding'],['events',Newspaper,'News & events'],['learn',BookOpen,'Learn']].map(([id,Icon,text])=>
        <button key={id} type="button" aria-current={tab===id?'page':undefined} className={tab===id?'nav active':'nav'} onClick={()=>setTab(id)}><Icon size={18}/>{text}</button>)}
      <div className="side-note"><ShieldAlert size={16}/> Research & education only. Not financial advice. No guaranteed returns.</div>
    </aside>

    <main id="main-content">
      <header className="topbar">
        <div><p className="eyebrow">NGX-first equity research</p><h1>Equity Lens</h1><p className="sub">What to research, when to wait, and who is moving.</p></div>
        <button type="button" className="icon-btn" onClick={loadSummary} disabled={loading} aria-label={loading?'Refreshing data':'Refresh data' }><RefreshCw size={18} className={loading?'spin':''}/></button>
      </header>

      {dataStatus && dataStatus.status && <div className={dataStatus.status==='fresh'?'status-box fresh':'status-box stale'} role="status"><p>{dataStatus.status==='no_data' ? 'No research data yet. The desk is live; cards will appear after the next successful analysis run.' : `${dataStatus.status==='fresh'?'Data fresh':'Research data may be stale'} • Last synced ${formatSync(dataStatus.synced_at||dataStatus.generated_at)}${` • Site deployed ${formatSync(dataStatus.deployed_at||document.lastModified)}`} • ${dataStatus.analysed??stocks.length}/${dataStatus.total??stocks.length} analysed. Prices are delayed; NGX trade date is in each stock detail.${dataStatus.status!=='fresh'&&dataStatus.reason?` ${dataStatus.reason}`:''}`}</p></div>}
      {tab==='home' && <section className="hero">
        <div><span className="pill">Research desk</span><h2>See the crowd before you join it.</h2>
        <p>Fundamentals for <b>what</b>, technicals for <b>when</b>, sentiment and insider flow for <b>who</b>.</p></div>
        <div className="hero-stats">
          <div><span>Stocks in data file</span><strong>{initialLoading?'—':stocks.length}</strong></div>
          <div><span>Research deeper</span><strong>{initialLoading?'—':(counts['Research deeper']||0)}</strong></div>
          <div><span>Entry zone</span><strong>{initialLoading?'—':(counts['Entry zone']||0)}</strong></div>
        </div>
      </section>}

      {tab==='home' && <section className="index-strip" aria-label="Market overview from Equity Lens data">
        <article className="index-card"><span>NGX watchlist breadth</span><strong>{initialLoading?'Loading…':`${marketOverview.advancers} up · ${marketOverview.decliners} down`}</strong><small>{initialLoading?'Loading breadth…':`${marketOverview.unchanged} unchanged of ${marketOverview.ngxCount} NGX names; median change ${fmt(marketOverview.median,'%')}`}</small></article>
        <article className="index-card"><span>Watchlist value traded</span><strong>{marketOverview.valueTraded?'₦'+fmt(marketOverview.valueTraded):'—'}</strong><small>{initialLoading?'Loading value traded…':'Sum of NGX names in this data file, not whole-market turnover'}</small></article>
        <article className="index-card"><span>Data consensus</span><strong>{initialLoading?'—':`${marketOverview.medium}/${marketOverview.ngxCount} Medium`}</strong><small>{initialLoading?'Loading consensus…':`${marketOverview.conflicts} conflict flag${marketOverview.conflicts===1?'':'s'} · Kobo/Mansa + NGN Market`}</small></article>
        <article className="index-card"><span>Latest headline in file</span><strong>{marketOverview.latestHeadline||'—'}</strong><small>{initialLoading?'Loading headlines…':'BusinessDay first, Google News second; filings remain truth'}</small></article>
      </section>}
      {tab==='funds' && <FundsTab data={fundsData}/>}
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
        <div className="panel-head"><h3>Watchlist</h3><span>{initialLoading?'Loading…':`${filtered.length} of ${stocks.length} shown`}</span></div>
        <label className="search"><span className="sr-only">Search ticker or company</span><Search size={18} aria-hidden="true"/><input type="search" autoComplete="off" value={query} onChange={e=>setQuery(e.target.value)} placeholder="Search ticker or company"/></label>
        <div className="filter-bar">
          <label className="filter-field"><span>Label</span><select value={label} onChange={e=>setLabel(e.target.value)} aria-label="Filter by label">{LABELS.map(l=><option key={l} value={l}>{l==='ALL'?'All labels':initialLoading?l:`${l} (${counts[l]||0})`}</option>)}</select></label>
          <label className="filter-field"><span>Sector</span><select value={sector} onChange={e=>setSector(e.target.value)} aria-label="Filter by sector">{sectors.map(x=><option key={x} value={x}>{x==='ALL'?'All sectors':x}</option>)}</select></label>
          <button type="button" className="clear-filters" onClick={clearFilters} disabled={!filtersActive}>Clear filters</button>
        </div>
        {loading && <div className="skeleton-list" role="status" aria-label="Loading research data"><span/><span/><span/></div>}
        {error && <div className="error-box" role="alert"><p>{error}</p><button type="button" className="text-btn" onClick={loadSummary}>Try again</button></div>}
        {!loading && !filtered.length && <div className="empty"><Activity/><strong>No stocks match yet</strong><span>{stocks.length?'Try a different search or label.':'When the pipeline publishes summary data, research cards will appear here.'}</span>{stocks.length>0 && <button type="button" className="text-btn" onClick={clearFilters}>Clear search and filters</button>}</div>}
        <div className="stock-list">{filtered.map(s=>{const lab=normalizeLabel(s.recommendation);const up=(s.change_pct||0)>=0;return (
          <button key={s.symbol} type="button" aria-pressed={selected===s.symbol} className={selected===s.symbol?'stock selected':'stock'} onClick={()=>openStock(s.symbol)}>
            <span className="avatar">{s.symbol?.slice(0,1)}</span>
            <span className="stock-main"><strong>{s.symbol}</strong><small>{s.name} · {s.sector||SECTORS[s.symbol]||s.market||'Market'}</small><em className={`label ${lab.replaceAll(' ','-').toLowerCase()}`}>{lab}</em>{dataGapsFor(s).thin&&<em className="label thin-history">Thin history</em>}</span>
            <span className="price"><strong>{money(s)}</strong><small className={up?'up':'down'}>{up?<ArrowUpRight size={13}/>:<ArrowDownRight size={13}/>} {s.change_pct!=null?`${Number(s.change_pct).toFixed(2)}%`:'—'}</small></span>
          </button>)})}</div>
      </section>}

      {(tab==='home'||tab==='watchlist') && stocks.length>0 && <CompareStocks stocks={stocks}/>}
      {(tab==='home'||tab==='events') && <section className="grid2">
        <article className="panel"><div className="panel-head"><h3><Users size={17}/> Crowd & insider flow</h3></div>
          <ol className="phases">{['Quiet accumulation','Recognition','Popularity / mania','Distribution','Capitulation / neglect'].map((p,i)=><li key={p}><b>{i+1}</b>{p}</li>)}</ol>
          <p className="muted">Sentiment can raise a name to Research deeper. It cannot override quality, valuation, liquidity or dilution gates.</p></article>
        <article className="panel"><div className="panel-head"><h3><CalendarDays size={17}/> Events to watch</h3></div>
          {[...autoEvents,...EVENTS].filter((e,i,arr)=>arr.findIndex(x=>x.title===e.title&&x.date===e.date)===i).slice(0,20).map(e=><div className="event" key={e.date+e.tickers+e.title}><span>{e.date} · {e.tickers}{e.auto?' · auto-updated':''}</span><strong>{e.title}</strong><p>{e.body}</p></div>)}</article>
      </section>}

      {detailOpen && selectedStock && <div className="detail-overlay" role="presentation" onMouseDown={e=>{if(e.target===e.currentTarget)closeDetail();}}><section className="panel detail detail-drawer" role="dialog" aria-modal="true" aria-label={`${selectedStock.symbol} stock detail`}>
        <div className="detail-sticky-head"><button type="button" className="back-btn" onClick={closeDetail} autoFocus><ArrowLeft size={18}/> Back to watchlist</button><button type="button" className="icon-btn detail-close" onClick={closeDetail} aria-label="Close stock detail"><X size={18}/></button><div className="detail-title"><span className="eyebrow">Stock detail</span><h3>{selectedStock.symbol} · {selectedStock.name}</h3><em className={`label ${normalizeLabel(selectedStock.recommendation).replaceAll(' ','-').toLowerCase()}`}>{normalizeLabel(selectedStock.recommendation)}</em></div></div>
        <MetricGrid items={[['Price in data file',money(selectedStock)],['Sector',selectedStock.sector||SECTORS[selectedStock.symbol]||'—'],['Consensus',detail?.technical?.consensus?.confidence||selectedStock.confidence||'—'],['Technical score',selectedStock.technical_score??'—'],['Fundamental score',selectedStock.fundamental_score??'—'],['Sentiment score',selectedStock.sentiment_score??'—']]}/>
        <DataCompleteness stock={selectedStock} detail={detail}/>
        <div className="chips detail-tabs" role="tablist" aria-label="Stock detail tabs">
          {[['technical','Technical'],['fundamental','Fundamental'],['sentiment','Sentiment & insider'],['memo','Memo']].map(([id,text])=>
          <button key={id} type="button" role="tab" aria-selected={detailTab===id} className={detailTab===id?'chip active':'chip'} onClick={()=>setDetailTab(id)}>{text}</button>)}
        </div>
        {!detail && <p className="muted">Detail file not available for this ticker yet. Summary metrics above are from the last published run.</p>}
        {detail && detailTab==='technical' && <div>
          <TechnicalGuide detail={detail} stock={selectedStock}/>
          <Chart series={detail.technical?.series||detail.price_history?.map(x=>({date:String(x.Date).slice(0,10),close:x.Close,volume:x.Volume}))} support={detail.technical?.support_90d} resistance={detail.technical?.resistance_90d}/>
          <MetricGrid items={[['Trend',detail.technical?.trend||'—'],['SMA20',fmt(detail.technical?.sma_20)],['SMA50',fmt(detail.technical?.sma_50)],['SMA200',fmt(detail.technical?.sma_200)],['RSI-14',fmt(detail.technical?.rsi_14)],['MACD',fmt(detail.technical?.macd)],['MACD signal',fmt(detail.technical?.macd_signal)],['MACD hist',fmt(detail.technical?.macd_hist)],['Volatility',fmt(detail.technical?.volatility_pct,'%')],['Support 90d',fmt(detail.technical?.support_90d)],['Resistance 90d',fmt(detail.technical?.resistance_90d)],['History sessions',detail.technical?.history_days??'—'],['Return 30d',fmt(detail.technical?.returns_pct?.['30d'],'%')],['Return 90d',fmt(detail.technical?.returns_pct?.['90d'],'%')],['Distance to SMA20',fmt(detail.technical?.distance_pct?.sma_20,'%')],['Drawdown from 90d high',fmt(detail.technical?.drawdown_from_90d_high_pct,'%')],['ATR-14',fmt(detail.technical?.atr_14)],['Volume vs 20d avg',detail.technical?.volume_latest&&detail.technical?.volume_avg_20?fmt(detail.technical.volume_latest/detail.technical.volume_avg_20,'x'):'—']]}/>
          {detail.technical?.interpretation?.length>0 && <ul className="plain-list">{detail.technical.interpretation.map(x=><li key={x}>{x}</li>)}</ul>}
          {detail.technical?.missing?.length>0 && <p className="muted">Not available yet because history or feed data is incomplete: {detail.technical.missing.join('; ')}.</p>}
          <p className="muted"><b>ML:</b> {detail.technical?.ml?.note||'Paper validation only; no calibrated probability shown.'}</p>
        </div>}
        {detail && detailTab==='fundamental' && <div>
          <MetricGrid items={[['Market cap',fmt(detail.fundamental?.market_cap)],['Shares outstanding',fmt(detail.fundamental?.shares_outstanding)],['Value traded',fmt(detail.fundamental?.value_traded)],['52wk low',fmt(detail.fundamental?.low_52wk)],['52wk high',fmt(detail.fundamental?.high_52wk)],['YTD',fmt(detail.fundamental?.change_ytd_pct,'%')],['P/E',detail.fundamental?.valuation?.pe??'—'],['Price/book',detail.fundamental?.valuation?.price_to_book??'—'],['Dividend yield',detail.fundamental?.valuation?.dividend_yield_pct??'—'],['Profit margin',detail.fundamental?.valuation?.profit_margin_pct??'—'],['Revenue growth',detail.fundamental?.valuation?.revenue_growth_pct??'—'],['Debt/equity',detail.fundamental?.valuation?.debt_to_equity??'—']]}/>
          <MetricGrid items={[['Liquidity tier',detail.fundamental?.derived?.liquidity_tier||'—'],['Turnover % of market cap',fmt(detail.fundamental?.derived?.turnover_pct_of_market_cap,'%')],['Position in 52wk range',fmt(detail.fundamental?.derived?.position_in_52wk_pct,'%')],['Change 7d',fmt(detail.fundamental?.change_7d_pct,'%')]]}/>
          <MetricGrid items={[['Change 1m',fmt(detail.fundamental?.change_1m_pct,'%')],['Change 52wk',fmt(detail.fundamental?.change_52w_pct,'%')],['Dividend/share TTM',fmt(detail.fundamental?.valuation?.dps_ttm)],['EPS (annual, SEC)',fmt(detail.fundamental?.valuation?.eps_diluted_annual)],['Book value/share',fmt(detail.fundamental?.valuation?.book_value_per_share)]]}/>
          {detail.fundamental?.dividends?.latest && <p className="muted"><b>Latest dividend:</b> {fmt(detail.fundamental.dividends.latest.dividend_per_share)} per share, ex-date {detail.fundamental.dividends.latest.ex_dividend_date||'—'}, pay date {detail.fundamental.dividends.latest.pay_date||'—'}. Yield uses trailing 12-month dividends; past dividends are not guaranteed.</p>}
          {detail.fundamental?.disclosures?.items?.length>0 && <div><p className="muted"><b>Latest NGX filings</b> (official PDFs):</p><ul className="headlines">{detail.fundamental.disclosures.items.slice(0,5).map((d,i)=><li key={i}><span>{d.category||d.submission_type||'filing'} · {(d.disclosed_at||'').slice(0,10)}</span>{d.document_url?<a href={d.document_url} target="_blank" rel="noreferrer">{d.title||d.submission_type||'NGX filing'}</a>:(d.title||'NGX filing')}</li>)}</ul></div>}
          {detail.fundamental?.sec_fundamentals && <p className="muted"><b>SEC filing data:</b> EPS period ended {detail.fundamental.sec_fundamentals.eps_diluted_annual?.period_end||'—'} ({detail.fundamental.sec_fundamentals.eps_diluted_annual?.form||'filing'}); revenue, operating cash flow, debt and equity are in the detail data with filing provenance.</p>}
          {detail.fundamental?.filing_checklist?.length>0 && <p className="muted"><b>Filing checklist for this sector:</b> {detail.fundamental.filing_checklist.join(' · ')}.</p>}
          <p className="muted"><b>Source:</b> {detail.fundamental?.source||'Filing-first'}.</p>
          {detail.fundamental?.missing?.length>0 && <p className="muted"><b>Not in feed (verify in NGX filings):</b> {detail.fundamental.missing.join(', ')}. Missing is not zero; no P/E or yield is invented.</p>}
          <p className="muted">{detail.fundamental?.note}</p>
        </div>}
        {detail && detailTab==='sentiment' && <div>
          <MetricGrid items={[['Crowd phase',sentiment?.crowd_phase||'—'],['Evidence',sentiment?.crowd_evidence||'—'],['Headlines',sentiment?.headline_count??0],['Fresh (≤21d)',sentiment?.fresh_headline_count??'—'],['Latest headline',sentiment?.latest_headline_date||'—'],['Tone score',sentiment?.tone_score??'—'],['Sources',(sentiment?.sources||[]).join(', ')||'—'],['Insider net (preview)',sentiment?.insider?.net_shares!=null?fmt(sentiment.insider.net_shares)+' shares':'—']]}/>
          {sentiment?.stale && <p className="muted"><b>Stale news:</b> no headline within 21 days in this run; do not treat sentiment as current.</p>}
          {sentiment?.insider?.latest && <p className="muted"><b>Latest insider preview:</b> {sentiment.insider.latest.transaction_type} {fmt(sentiment.insider.latest.volume)} shares at {fmt(sentiment.insider.latest.price)} on {sentiment.insider.latest.dealing_date} — {sentiment.insider.latest.role||sentiment.insider.latest.insider_name||'see NGX PDF'}.</p>}
          <p className="muted"><b>Insider flow:</b> {sentiment?.insider?.note||'Verify director dealings in NGX disclosures.'}</p>
          {sentiment?.headlines?.length ? <ul className="headlines">{sentiment.headlines.map((h,i)=><li key={i}><span>{h.source}{h.publisher?` · ${h.publisher}`:''}{h.date?` · ${h.date}`:''}{h.stale?' · stale':''}</span>{h.link?<a href={h.link} target="_blank" rel="noreferrer">{h.title}</a>:h.title}</li>)}</ul> : <p className="muted">No headlines in this run. Sentiment is insufficient evidence until a dated BusinessDay/Google News item or NGX filing is checked.</p>}
          <p className="muted">{sentiment?.note}</p>
        </div>}
        {detail && detailTab==='memo' && (detail.report_md ? <div className="memo"><Markdown>{cleanMemo(detail.report_md)}</Markdown></div> : <p className="muted">Detail memo not available for this ticker yet.</p>)}
        <p className="muted">Research prompts, not instructions. Legacy entry/target/stop stay hidden until valuation, liquidity and invalidation are verified.</p><button type="button" className="back-btn bottom-back" onClick={closeDetail}><ArrowLeft size={18}/> Back to watchlist</button>
      </section></div>}

      <footer>Equity Lens is a shared research and education desk. Not financial advice, not a stock-tip service, and no returns are guaranteed. Verify prices, filings and dividends at primary sources before any decision.</footer>
    </main>

    <nav className="bottom-nav">
      {[['home',Home,'Home'],['watchlist',ListFilter,'Watch'],['funds',PiggyBank,'Funds'],['holding',BriefcaseBusiness,'Holding'],['events',Newspaper,'Events'],['learn',BookOpen,'Learn']].map(([id,Icon,text])=>
        <button key={id} type="button" aria-current={tab===id?'page':undefined} className={tab===id?'active':''} onClick={()=>setTab(id)}><Icon size={20}/><span>{text}</span></button>)}
    </nav>
  </div>;
}
