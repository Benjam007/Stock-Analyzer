import React, { useEffect, useMemo, useState } from 'react';
import { Search, RefreshCw, Home, ListFilter, Newspaper, Briefcase, ShieldAlert, Activity, Users, CalendarDays, ArrowUpRight, ArrowDownRight } from 'lucide-react';
import Markdown from 'markdown-to-jsx';

const LABELS = ['ALL','Watch','Research deeper','Entry zone','Avoid','Insufficient data'];
const HOLDINGS = [
  { symbol:'ZENITHBANK', name:'Zenith Bank', units:43, note:'Possible long-term dividend accumulation' },
  { symbol:'UBA', name:'United Bank for Africa', units:117, note:'Watch TOE / Heirs related-party flow' },
  { symbol:'INTENEGINS', name:'International Energy Insurance', units:3500, note:'Exit watch: ₦4.50 strength / ₦3.35 near break-even' },
];
const EVENTS = [
  { title:'TOE assumes Seplat chairmanship', date:'1 Jan 2027', tickers:'SEPLAT · UBA · TRANSCORP', body:'Governance/control catalyst. Research deeper at most; watch insider filings, related-party deals and capital allocation.' },
  { title:'FirstHoldCo strategic accumulation', date:'Case study', tickers:'FIRSTHOLDCO', body:'Big-buyer flow can lift price, but late entry faces control, free-float and reversal risk.' },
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

export default function App(){
  const [stocks,setStocks]=useState([]);
  const [selected,setSelected]=useState('');
  const [detail,setDetail]=useState(null);
  const [loading,setLoading]=useState(true);
  const [error,setError]=useState('');
  const [query,setQuery]=useState('');
  const [label,setLabel]=useState('ALL');
  const [tab,setTab]=useState('home');
  const [dataStatus,setDataStatus]=useState(null);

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
      (label==='ALL' || normalizeLabel(s.recommendation)===label);
  }),[stocks,query,label]);

  const counts=useMemo(()=>Object.fromEntries(LABELS.slice(1).map(l=>[l,stocks.filter(s=>normalizeLabel(s.recommendation)===l).length])),[stocks]);
  const selectedStock=stocks.find(s=>s.symbol===selected);

  return <div className="app"><a className="skip-link" href="#main-content">Skip to research</a>
    <aside className="sidebar">
      <div className="brand"><div className="logo">◉</div><div><strong>Equity Lens</strong><span>NGX-first research desk</span></div></div>
      <p className="welcome">Welcome back,<br/><b>Benjamin</b></p>
      {[['home',Home,'Overview'],['watchlist',ListFilter,'Watchlist'],['events',Newspaper,'News & events'],['portfolio',Briefcase,'Portfolio']].map(([id,Icon,text])=>
        <button key={id} type="button" aria-current={tab===id?'page':undefined} className={tab===id?'nav active':'nav'} onClick={()=>setTab(id)}><Icon size={18}/>{text}</button>)}
      <div className="side-note"><ShieldAlert size={16}/> Research & education only. Not financial advice. No guaranteed returns.</div>
    </aside>

    <main id="main-content">
      <header className="topbar">
        <div><p className="eyebrow">NGX-first equity research</p><h1>Equity Lens</h1><p className="sub">What to research, when to wait, and who is moving.</p></div>
        <button type="button" className="icon-btn" onClick={loadSummary} disabled={loading} aria-label={loading?'Refreshing data':'Refresh data' }><RefreshCw size={18} className={loading?'spin':''}/></button>
      </header>

      {dataStatus && dataStatus.status && dataStatus.status!=='fresh' && <div className="error-box" role="status"><p>{dataStatus.status==='no_data' ? 'No research data yet. The desk is live; cards will appear after the next successful analysis run.' : `Research data may be stale${dataStatus.generated_at?` • Last synced ${new Date(dataStatus.generated_at).toLocaleString('en-GB',{day:'numeric',month:'short',hour:'2-digit',minute:'2-digit'})}`:''}. ${dataStatus.reason||'Do not treat prices or labels as current.'}`}</p></div>}
      <section className="hero">
        <div><span className="pill">Research desk</span><h2>See the crowd before you join it.</h2>
        <p>Fundamentals for <b>what</b>, technicals for <b>when</b>, sentiment and insider flow for <b>who</b>.</p></div>
        <div className="hero-stats">
          <div><span>Stocks in data file</span><strong>{stocks.length}</strong></div>
          <div><span>Research deeper</span><strong>{counts['Research deeper']||0}</strong></div>
          <div><span>Entry zone</span><strong>{counts['Entry zone']||0}</strong></div>
        </div>
      </section>

      <section className="index-strip" aria-label="Market overview">
        {['NGX All-Share','Market breadth','Value traded','Data consensus'].map((x,i)=>
          <article key={x} className="index-card"><span>{x}</span><strong>{i===3?'Kobo/Mansa + NGN':'Awaiting feed'}</strong><small>{i===3?'Conflict flags before scoring':'No invented live values'}</small></article>)}
      </section>

      {(tab==='home'||tab==='portfolio') && <section className="panel">
        <div className="panel-head"><h3>Your holdings watch</h3><span>Units you confirmed</span></div>
        <div className="holding-grid">{HOLDINGS.map(h=>{const s=stocks.find(x=>x.symbol===h.symbol);return <article key={h.symbol} className="holding">
          <div className="avatar">{h.symbol.slice(0,1)}</div><div><strong>{h.symbol}</strong><span>{h.name}</span><small>{h.units.toLocaleString()} units · {h.note}</small></div>
          <b>{s?money(s):'—'}</b></article>})}</div>
      </section>}

      {(tab==='home'||tab==='watchlist') && <section className="panel">
        <div className="panel-head"><h3>Watchlist</h3><span>{filtered.length} shown</span></div>
        <label className="search"><span className="sr-only">Search ticker or company</span><Search size={18} aria-hidden="true"/><input type="search" autoComplete="off" value={query} onChange={e=>setQuery(e.target.value)} placeholder="Search ticker or company"/></label>
        <div className="chips">{LABELS.map(l=><button key={l} type="button" aria-pressed={label===l} className={label===l?'chip active':'chip'} onClick={()=>setLabel(l)}>{l}</button>)}</div>
        {loading && <div className="skeleton-list" role="status" aria-label="Loading research data"><span/><span/><span/></div>}
        {error && <div className="error-box" role="alert"><p>{error}</p><button type="button" className="text-btn" onClick={loadSummary}>Try again</button></div>}
        {!loading && !filtered.length && <div className="empty"><Activity/><strong>No stocks match yet</strong><span>{stocks.length?'Try a different search or label.':'When the pipeline publishes summary data, research cards will appear here.'}</span>{stocks.length>0 && <button type="button" className="text-btn" onClick={()=>{setQuery('');setLabel('ALL');}}>Clear search and filters</button>}</div>}
        <div className="stock-list">{filtered.map(s=>{const lab=normalizeLabel(s.recommendation);const up=(s.change_pct||0)>=0;return (
          <button key={s.symbol} type="button" aria-pressed={selected===s.symbol} className={selected===s.symbol?'stock selected':'stock'} onClick={()=>setSelected(s.symbol)}>
            <span className="avatar">{s.symbol?.slice(0,1)}</span>
            <span className="stock-main"><strong>{s.symbol}</strong><small>{s.name} · {s.market||'Market'}</small><em className={`label ${lab.replaceAll(' ','-').toLowerCase()}`}>{lab}</em></span>
            <span className="price"><strong>{money(s)}</strong><small className={up?'up':'down'}>{up?<ArrowUpRight size={13}/>:<ArrowDownRight size={13}/>} {s.change_pct!=null?`${Number(s.change_pct).toFixed(2)}%`:'—'}</small></span>
          </button>)})}</div>
      </section>}

      {(tab==='home'||tab==='events') && <section className="grid2">
        <article className="panel"><div className="panel-head"><h3><Users size={17}/> Crowd & insider flow</h3></div>
          <ol className="phases">{['Quiet accumulation','Recognition','Popularity / mania','Distribution','Capitulation / neglect'].map((p,i)=><li key={p}><b>{i+1}</b>{p}</li>)}</ol>
          <p className="muted">Sentiment can raise a name to Research deeper. It cannot override quality, valuation, liquidity or dilution gates.</p></article>
        <article className="panel"><div className="panel-head"><h3><CalendarDays size={17}/> Events to watch</h3></div>
          {EVENTS.map(e=><div className="event" key={e.title}><span>{e.date} · {e.tickers}</span><strong>{e.title}</strong><p>{e.body}</p></div>)}</article>
      </section>}

      {selectedStock && <section className="panel detail" aria-live="polite">
        <div className="panel-head"><div><span className="eyebrow">Stock detail</span><h3>{selectedStock.symbol} · {selectedStock.name}</h3></div>
        <em className={`label ${normalizeLabel(selectedStock.recommendation).replaceAll(' ','-').toLowerCase()}`}>{normalizeLabel(selectedStock.recommendation)}</em></div>
        <div className="metrics">
          {[['Price in data file',money(selectedStock)],['RSI',selectedStock.rsi?.toFixed?.(1)??'—'],['Volatility',selectedStock.volatility?`${Number(selectedStock.volatility).toFixed(1)}%`:'—'],['Risk score',selectedStock.risk_score??'—'],['Fundamental score',selectedStock.fundamental_score??'—'],['Sentiment score',selectedStock.sentiment_score??'—']].map(([k,v])=><div key={k}><span>{k}</span><strong>{v}</strong></div>)}
        </div>
        <p className="muted">Legacy entry/target/stop fields are hidden until valuation, liquidity and invalidation are verified. Treat memos as research prompts, not instructions.</p>
        {detail?.report_md ? <div className="memo"><Markdown>{detail.report_md}</Markdown></div> : <p className="muted">Detail memo not available for this ticker yet.</p>}
      </section>}

      <footer>Research and education only. Verify prices, filings and dividends at primary sources before any decision.</footer>
    </main>

    <nav className="bottom-nav">
      {[['home',Home,'Home'],['watchlist',ListFilter,'Watchlist'],['events',Newspaper,'Events'],['portfolio',Briefcase,'Portfolio']].map(([id,Icon,text])=>
        <button key={id} type="button" aria-current={tab===id?'page':undefined} className={tab===id?'active':''} onClick={()=>setTab(id)}><Icon size={20}/><span>{text}</span></button>)}
    </nav>
  </div>;
}
