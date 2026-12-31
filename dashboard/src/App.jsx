import React, { useState, useEffect } from 'react';
import { 
  Search, TrendingUp, TrendingDown, ShieldAlert, Award, 
  Star, Activity, Briefcase, RefreshCw, BarChart2, 
  BookOpen, Globe, DollarSign, Percent, AlertCircle 
} from 'lucide-react';
import { 
  ResponsiveContainer, AreaChart, Area, XAxis, YAxis, 
  Tooltip, CartesianGrid 
} from 'recharts';
import Markdown from 'markdown-to-jsx';

export default function App() {
  const [stocks, setStocks] = useState([]);
  const [selectedSymbol, setSelectedSymbol] = useState('');
  const [selectedStockDetail, setSelectedStockDetail] = useState(null);
  const [loadingList, setLoadingList] = useState(true);
  const [loadingDetail, setLoadingDetail] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const [marketFilter, setMarketFilter] = useState('ALL');
  const [ratingFilter, setRatingFilter] = useState('ALL');
  const [errorMsg, setErrorMsg] = useState('');

  // Fetch summary list of stocks on mount
  useEffect(() => {
    fetchSummary();
  }, []);

  // Fetch individual stock detail when selected symbol changes
  useEffect(() => {
    if (selectedSymbol) {
      fetchDetail(selectedSymbol);
    }
  }, [selectedSymbol]);

  const fetchSummary = async () => {
    setLoadingList(true);
    setErrorMsg('');
    try {
      const response = await fetch(`${import.meta.env.BASE_URL}data/summary.json`);
      if (!response.ok) {
        throw new Error('Summary data not found. Please run the pipeline script first to generate reports.');
      }
      const data = await response.json();
      setStocks(data);
      if (data.length > 0) {
        setSelectedSymbol(data[0].symbol);
      }
    } catch (err) {
      console.error(err);
      setErrorMsg(err.message || 'Failed to load stock list.');
    } finally {
      setLoadingList(false);
    }
  };

  const fetchDetail = async (symbol) => {
    setLoadingDetail(true);
    try {
      const response = await fetch(`${import.meta.env.BASE_URL}data/details/${symbol}.json`);
      if (!response.ok) {
        throw new Error(`Failed to load detail report for ${symbol}`);
      }
      const data = await response.json();
      setSelectedStockDetail(data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoadingDetail(false);
    }
  };


  const normalizeLabel = (rating) => {
    if (!rating) return 'Insufficient data';
    const r = String(rating).toLowerCase();
    if (['watch','research deeper','entry zone','avoid','insufficient data'].includes(r)) {
      return rating;
    }
    if (r.includes('strong buy') || r.includes('buy')) return 'Research deeper';
    if (r.includes('strong sell') || r.includes('sell')) return 'Avoid';
    if (r.includes('hold')) return 'Watch';
    return 'Insufficient data';
  };

  // Filter stocks
  const filteredStocks = stocks.filter(stock => {
    const matchesSearch = stock.symbol.toLowerCase().includes(searchQuery.toLowerCase()) || 
                          stock.name.toLowerCase().includes(searchQuery.toLowerCase());
    const matchesMarket = marketFilter === 'ALL' || stock.market === marketFilter;
    
    const matchesRating = ratingFilter === 'ALL' || normalizeLabel(stock.recommendation) === ratingFilter;
    
    return matchesSearch && matchesMarket && matchesRating;
  });

  const getRatingBadge = (rating) => {
    if (!rating) return null;
    const label = normalizeLabel(rating);
    const isResearch = label === 'Research deeper' || label === 'Entry zone';
    const isAvoid = label === 'Avoid';
    if (isResearch) {
      return (
        <span className="px-2.5 py-1 text-xs font-semibold rounded-full bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
          {label}
        </span>
      );
    }
    if (isAvoid) {
      return (
        <span className="px-2.5 py-1 text-xs font-semibold rounded-full bg-rose-500/10 text-rose-400 border border-rose-500/20">
          {label}
        </span>
      );
    }
    return (
      <span className="px-2.5 py-1 text-xs font-semibold rounded-full bg-amber-500/10 text-amber-400 border border-amber-500/20">
        {rating}
      </span>
    );
  };

  const getScoreColor = (score) => {
    if (score >= 7) return 'text-emerald-400 border-emerald-500/30 bg-emerald-500/5';
    if (score <= 4) return 'text-rose-400 border-rose-500/30 bg-rose-500/5';
    return 'text-amber-400 border-amber-500/30 bg-amber-500/5';
  };

  const formatLargeNumber = (num) => {
    if (!num) return 'N/A';
    if (num >= 1e9) return (num / 1e9).toFixed(2) + 'B';
    if (num >= 1e6) return (num / 1e6).toFixed(2) + 'M';
    if (num >= 1e3) return (num / 1e3).toFixed(2) + 'K';
    return num.toString();
  };

  return (
    <div className="min-h-screen bg-bg-dark text-slate-100 flex flex-col antialiased">
      {/* Premium Header */}
      <header className="sticky top-0 z-40 bg-bg-dark/80 backdrop-blur-md border-b border-border-dark py-4 px-6 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="h-10 w-10 rounded-xl bg-gradient-to-tr from-brand-purple to-purple-500 flex items-center justify-center shadow-lg shadow-brand-purple/20">
            <Activity className="h-5 w-5 text-white" />
          </div>
          <div>
            <h1 className="text-xl font-bold tracking-tight text-white flex items-center gap-1.5">
              Antigravity <span className="text-brand-purple">Stock Analytics PRO</span>
            </h1>
            <p className="text-xs text-slate-400">Agentic Multi-Market Investment Intelligence</p>
          </div>
        </div>
        <div className="flex items-center gap-4">
          <button 
            onClick={fetchSummary}
            className="p-2 rounded-lg bg-card-dark border border-border-dark hover:border-brand-purple hover:bg-brand-purple/5 transition-all duration-200 text-slate-300"
            title="Refresh Data"
          >
            <RefreshCw className={`h-4 w-4 ${loadingList ? 'animate-spin' : ''}`} />
          </button>
          <div className="hidden md:flex items-center gap-2 text-xs text-slate-400 bg-card-dark border border-border-dark px-3 py-1.5 rounded-lg">
            <span className="h-2 w-2 rounded-full bg-emerald-500 animate-pulse"></span>
            System Active
          </div>
        </div>
      </header>

      {/* Main Layout Grid */}
      <main className="flex-1 max-w-7xl w-full mx-auto p-4 md:p-6 grid grid-cols-1 lg:grid-cols-12 gap-6">
        
        {/* Error Notification */}
        {errorMsg && (
          <div className="col-span-12 glass-panel p-4 rounded-xl border-rose-500/20 flex items-start gap-3 bg-rose-950/20 text-rose-300">
            <AlertCircle className="h-5 w-5 text-rose-400 shrink-0 mt-0.5" />
            <div>
              <h3 className="font-bold text-white">Pipeline Data Missing</h3>
              <p className="text-sm mt-1">{errorMsg}</p>
              <div className="text-xs font-mono mt-3 bg-black/30 p-2.5 rounded-lg border border-white/5">
                Run the download pipeline first: <br />
                <span className="text-brand-purple">.venv\Scripts\python src/run_pipeline.py --all</span>
              </div>
            </div>
          </div>
        )}

        {/* Left Side: Stock Grid list & filters */}
        <section className="col-span-12 lg:col-span-5 flex flex-col gap-4">
          <div className="glass-panel p-4 rounded-2xl flex flex-col gap-4">
            <div className="flex items-center justify-between">
              <h2 className="text-lg font-bold text-white">Market Coverage</h2>
              <span className="text-xs text-slate-400">{filteredStocks.length} Stocks Listed</span>
            </div>

            {/* Filters */}
            <div className="flex flex-col gap-3">
              <div className="relative">
                <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
                <input 
                  type="text" 
                  placeholder="Search symbol or company name..."
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  className="w-full pl-10 pr-4 py-2 text-sm rounded-xl bg-bg-dark border border-border-dark focus:border-brand-purple focus:ring-1 focus:ring-brand-purple outline-none transition-all duration-200 placeholder-slate-500 text-slate-200"
                />
              </div>
              <div className="grid grid-cols-2 gap-2 text-xs">
                <div className="flex flex-col gap-1">
                  <label className="text-slate-400 font-medium">Market</label>
                  <select 
                    value={marketFilter}
                    onChange={(e) => setMarketFilter(e.target.value)}
                    className="w-full p-2 rounded-xl bg-bg-dark border border-border-dark outline-none focus:border-brand-purple text-slate-300"
                  >
                    <option value="ALL">All Markets</option>
                    <option value="US">US Stock Exchange</option>
                    <option value="NGX">Nigerian Exchange (NGX)</option>
                  </select>
                </div>
                <div className="flex flex-col gap-1">
                  <label className="text-slate-400 font-medium">Research label</label>
                  <select 
                    value={ratingFilter}
                    onChange={(e) => setRatingFilter(e.target.value)}
                    className="w-full p-2 rounded-xl bg-bg-dark border border-border-dark outline-none focus:border-brand-purple text-slate-300"
                  >
                    <option value="ALL">All Labels</option>
                    <option value="Research deeper">Research deeper</option>
                    <option value="Entry zone">Entry zone</option>
                    <option value="Watch">Watch</option>
                    <option value="Avoid">Avoid</option>
                    <option value="Insufficient data">Insufficient data</option>
                  </select>
                </div>
              </div>
            </div>
          </div>

          {/* Stock Table Grid */}
          <div className="glass-panel rounded-2xl overflow-hidden flex-1 min-h-[400px] flex flex-col">
            <div className="overflow-y-auto max-h-[600px] flex-1">
              {loadingList ? (
                <div className="h-full flex items-center justify-center p-8 text-slate-400 gap-2">
                  <RefreshCw className="h-5 w-5 animate-spin" /> Loading stock database...
                </div>
              ) : filteredStocks.length === 0 ? (
                <div className="h-full flex items-center justify-center p-8 text-slate-500">
                  No stocks match the filters.
                </div>
              ) : (
                <div className="divide-y divide-border-dark">
                  {filteredStocks.map((stock) => {
                    const isSelected = selectedSymbol === stock.symbol;
                    const changeVal = stock.change_pct;
                    const isPositive = changeVal >= 0;
                    
                    return (
                      <button
                        key={stock.symbol}
                        onClick={() => setSelectedSymbol(stock.symbol)}
                        className={`w-full p-4 flex items-center justify-between text-left transition-all duration-200 ${
                          isSelected ? 'bg-brand-purple/10 border-l-4 border-brand-purple' : 'hover:bg-card-dark/40 border-l-4 border-transparent'
                        }`}
                      >
                        <div className="flex items-center gap-3">
                          <div>
                            <div className="flex items-center gap-2">
                              <span className="font-bold text-white text-base tracking-tight">{stock.symbol}</span>
                              <span className="px-1.5 py-0.5 text-[9px] font-bold tracking-wide rounded bg-border-dark text-slate-400">
                                {stock.market}
                              </span>
                            </div>
                            <div className="text-xs text-slate-400 line-clamp-1 max-w-[200px] mt-0.5">{stock.name}</div>
                          </div>
                        </div>
                        <div className="text-right">
                          <div className="font-semibold text-white text-base">
                            {stock.market === 'US' ? '$' : '₦'}{stock.price.toLocaleString(undefined, {minimumFractionDigits: 2, maximumFractionDigits: 2})}
                          </div>
                          <div className={`text-xs font-semibold flex items-center justify-end gap-0.5 mt-0.5 ${
                            isPositive ? 'text-emerald-400' : 'text-rose-400'
                          }`}>
                            {isPositive ? <TrendingUp className="h-3 w-3" /> : <TrendingDown className="h-3 w-3" />}
                            {isPositive ? '+' : ''}{changeVal.toFixed(2)}%
                          </div>
                        </div>
                        <div className="ml-3">
                          {getRatingBadge(stock.recommendation)}
                        </div>
                      </button>
                    );
                  })}
                </div>
              )}
            </div>
          </div>
        </section>

        {/* Right Side: Chart, agent metrics cards, narrative markdown */}
        <section className="col-span-12 lg:col-span-7 flex flex-col gap-6">
          {loadingDetail ? (
            <div className="glass-panel p-12 rounded-2xl flex-1 flex items-center justify-center text-slate-400 gap-2">
              <RefreshCw className="h-6 w-6 animate-spin text-brand-purple" /> Compiling narrative reports from AI agents...
            </div>
          ) : selectedStockDetail ? (
            <div className="flex flex-col gap-6">
              
              {/* Header Info Panel */}
              <div className="glass-panel p-6 rounded-2xl flex flex-col md:flex-row md:items-center justify-between gap-4">
                <div>
                  <div className="flex items-center gap-3">
                    <h2 className="text-2xl font-bold text-white tracking-tight">{selectedStockDetail.name}</h2>
                    <span className="px-2 py-0.5 text-xs font-bold rounded-lg bg-card-dark border border-border-dark text-slate-300">
                      {selectedStockDetail.symbol}
                    </span>
                    <span className="px-2 py-0.5 text-xs font-semibold rounded-lg bg-brand-purple/10 text-brand-purple border border-brand-purple/20">
                      {selectedStockDetail.market} Exchange
                    </span>
                  </div>
                  <p className="text-sm text-slate-400 mt-1">Multi-Agent Consensus Verdict</p>
                </div>
                <div className="flex items-center gap-3">
                  <div className="text-right">
                    <span className="text-xs text-slate-400">Current Price</span>
                    <div className="text-2xl font-bold text-white mt-0.5">
                      {selectedStockDetail.market === 'US' ? '$' : '₦'}
                      {selectedStockDetail.price.toLocaleString(undefined, {minimumFractionDigits: 2, maximumFractionDigits: 2})}
                    </div>
                  </div>
                  <div className="h-10 border-l border-border-dark"></div>
                  <div>
                    <span className="text-xs text-slate-400 block mb-1">Recommendation</span>
                    {getRatingBadge(selectedStockDetail.recommendation)}
                  </div>
                </div>
              </div>

              {/* Chart Panel */}
              <div className="glass-panel p-4 rounded-2xl flex flex-col gap-3">
                <div className="flex items-center justify-between px-2">
                  <span className="text-sm font-bold text-white flex items-center gap-1.5">
                    <BarChart2 className="h-4 w-4 text-brand-purple" /> Price History (Trailing 100 periods)
                  </span>
                  <span className="text-xs text-slate-400">Calculated Volatility: {selectedStockDetail.volatility.toFixed(1)}%</span>
                </div>
                
                {/* Recharts Area Chart */}
                <div className="h-[220px] w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <AreaChart 
                      data={selectedStockDetail.price_history}
                      margin={{ top: 10, right: 10, left: -20, bottom: 0 }}
                    >
                      <defs>
                        <linearGradient id="colorClose" x1="0" y1="0" x2="0" y2="1">
                          <stop offset="5%" stopColor="#aa3bff" stopOpacity={0.2}/>
                          <stop offset="95%" stopColor="#aa3bff" stopOpacity={0}/>
                        </linearGradient>
                      </defs>
                      <CartesianGrid strokeDasharray="3 3" stroke="#1f2130" opacity={0.5} />
                      <XAxis 
                        dataKey="Date" 
                        stroke="#475569" 
                        fontSize={10}
                        tickLine={false}
                        tickFormatter={(str) => {
                          try {
                            const d = new Date(str);
                            return d.toLocaleDateString(undefined, { month: 'short', day: 'numeric' });
                          } catch (e) {
                            return str;
                          }
                        }}
                      />
                      <YAxis 
                        stroke="#475569" 
                        fontSize={10} 
                        tickLine={false}
                        domain={['auto', 'auto']}
                        tickFormatter={(val) => val.toLocaleString()}
                      />
                      <Tooltip 
                        contentStyle={{ backgroundColor: '#12131c', borderColor: '#1f2130', borderRadius: '8px', color: '#f3f4f6' }}
                        labelFormatter={(str) => new Date(str).toLocaleDateString(undefined, { weekday: 'long', year: 'numeric', month: 'long', day: 'numeric' })}
                        formatter={(val) => [`${selectedStockDetail.market === 'US' ? '$' : '₦'}${val.toFixed(2)}`, 'Close Price']}
                      />
                      <Area 
                        type="monotone" 
                        dataKey="Close" 
                        stroke="#aa3bff" 
                        strokeWidth={2}
                        fillOpacity={1} 
                        fill="url(#colorClose)" 
                      />
                    </AreaChart>
                  </ResponsiveContainer>
                </div>
              </div>

              {/* Agent Scores Grid */}
              <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                <div className={`p-4 rounded-xl border flex flex-col items-center text-center transition-all ${getScoreColor(selectedStockDetail.technical_score)}`}>
                  <Star className="h-5 w-5 mb-1.5" />
                  <span className="text-[10px] uppercase font-bold tracking-wider opacity-60">Technical</span>
                  <span className="text-xl font-bold mt-0.5">{selectedStockDetail.technical_score} <span className="text-xs opacity-50">/10</span></span>
                </div>
                <div className={`p-4 rounded-xl border flex flex-col items-center text-center transition-all ${getScoreColor(selectedStockDetail.fundamental_score)}`}>
                  <Briefcase className="h-5 w-5 mb-1.5" />
                  <span className="text-[10px] uppercase font-bold tracking-wider opacity-60">Fundamental</span>
                  <span className="text-xl font-bold mt-0.5">{selectedStockDetail.fundamental_score} <span className="text-xs opacity-50">/10</span></span>
                </div>
                <div className={`p-4 rounded-xl border flex flex-col items-center text-center transition-all ${getScoreColor(selectedStockDetail.sentiment_score)}`}>
                  <Globe className="h-5 w-5 mb-1.5" />
                  <span className="text-[10px] uppercase font-bold tracking-wider opacity-60">Sentiment</span>
                  <span className="text-xl font-bold mt-0.5">{selectedStockDetail.sentiment_score} <span className="text-xs opacity-50">/10</span></span>
                </div>
                <div className={`p-4 rounded-xl border flex flex-col items-center text-center transition-all ${getScoreColor(11 - selectedStockDetail.risk_score)}`}>
                  <ShieldAlert className="h-5 w-5 mb-1.5" />
                  <span className="text-[10px] uppercase font-bold tracking-wider opacity-60">Risk Profile</span>
                  <span className="text-xl font-bold mt-0.5">{selectedStockDetail.risk_score} <span className="text-xs opacity-50">/10</span></span>
                </div>
              </div>

              {/* Trade Execution Cards */}
              <div className="glass-panel p-6 rounded-2xl">
                <h3 className="text-sm font-bold text-white uppercase tracking-wider mb-4 flex items-center gap-1.5">
                  <Award className="h-4 w-4 text-brand-purple" /> Tactical Execution Setup
                </h3>
                <div className="grid grid-cols-1 md:grid-cols-4 gap-4 text-center">
                  <div className="bg-bg-dark/50 border border-border-dark p-3.5 rounded-xl">
                    <span className="text-[10px] uppercase font-bold tracking-wider text-slate-400">Entry Range</span>
                    <p className="text-base font-bold text-white mt-1">{selectedStockDetail.entry_range}</p>
                  </div>
                  <div className="bg-bg-dark/50 border border-border-dark p-3.5 rounded-xl border-emerald-500/10">
                    <span className="text-[10px] uppercase font-bold tracking-wider text-emerald-400 flex items-center justify-center gap-1">Target 1</span>
                    <p className="text-base font-bold text-emerald-400 mt-1">{selectedStockDetail.target_1}</p>
                  </div>
                  <div className="bg-bg-dark/50 border border-border-dark p-3.5 rounded-xl border-emerald-500/20">
                    <span className="text-[10px] uppercase font-bold tracking-wider text-emerald-300 flex items-center justify-center gap-1">Target 2</span>
                    <p className="text-base font-bold text-emerald-300 mt-1">{selectedStockDetail.target_2}</p>
                  </div>
                  <div className="bg-bg-dark/50 border border-border-dark p-3.5 rounded-xl border-rose-500/25">
                    <span className="text-[10px] uppercase font-bold tracking-wider text-rose-400 flex items-center justify-center gap-1">Stop-Loss</span>
                    <p className="text-base font-bold text-rose-400 mt-1">{selectedStockDetail.stop_loss}</p>
                  </div>
                </div>
              </div>

              {/* Markdown Report Panel */}
              <div className="glass-panel p-6 rounded-2xl flex flex-col gap-4">
                <h3 className="text-sm font-bold text-white uppercase tracking-wider border-b border-border-dark pb-3 flex items-center gap-1.5">
                  <BookOpen className="h-4 w-4 text-brand-purple" /> Full Agent Narrative Investment Memo
                </h3>
                
                {/* Render Markdown using markdown-to-jsx */}
                <article className="prose prose-invert max-w-none text-slate-300 text-sm leading-relaxed prose-headings:text-white prose-headings:font-bold prose-h1:text-xl prose-h2:text-base prose-h3:text-sm prose-strong:text-white prose-strong:font-semibold prose-a:text-brand-purple hover:prose-a:underline prose-ul:list-disc prose-ul:pl-5 flex flex-col gap-4">
                  <Markdown>{selectedStockDetail.report_md}</Markdown>
                </article>
              </div>

            </div>
          ) : (
            <div className="glass-panel p-12 rounded-2xl flex-1 flex flex-col items-center justify-center text-slate-500 text-center gap-2">
              <BarChart2 className="h-10 w-10 text-border-dark" />
              Select a stock from the list to explore narrative reports.
            </div>
          )}
        </section>
        
      </main>

      {/* Footer */}
      <footer className="mt-auto border-t border-border-dark py-6 text-center text-xs text-slate-500">
        © {new Date().getFullYear()} Antigravity Stock Analytics PRO. Designed for automated multi-agent stock market intelligence.
      </footer>
    </div>
  );
}
