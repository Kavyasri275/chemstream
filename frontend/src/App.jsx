import React, { useState, useEffect, useRef } from 'react';
import axios from 'axios';
import { Search, Beaker, History, Database, Download, Trash2, Send, Sparkles } from 'lucide-react';

export default function App() {
  const [query, setQuery] = useState(""); 
  const [chatInput, setChatInput] = useState(""); 
  const [results, setResults] = useState([]);
  const [chatMessages, setChatMessages] = useState([
    { role: 'ai', text: "Systems online. You can now filter by MW, LogP, and Docking. Try asking: 'Find molecules with MW > 400'." }
  ]);
  const [loading, setLoading] = useState(false);
  const [history, setHistory] = useState([]);
  const chatEndRef = useRef(null);

  useEffect(() => {
    const saved = JSON.parse(localStorage.getItem('chem_history') || '[]');
    setHistory(saved);
  }, []);

  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [chatMessages]);

  // --- UPDATED DISCOVERY FUNCTION ---
  const runMainDiscovery = async (e) => {
    if (e) e.preventDefault();
    if (!query || loading) return;

    setLoading(true);
    const searchTopic = query;
    setQuery(""); 

    try {
      const response = await axios.post("http://localhost:8000/discover", { query: searchTopic });
      const molecules = response.data.data || [];
      
      setResults(molecules);

      setChatMessages(prev => [...prev, 
        { role: 'ai', text: `Discovery complete for "${searchTopic}". Found ${molecules.length} candidates with updated RDKit properties.` }
      ]);

      if (molecules.length > 0) {
        const newEntry = { id: Date.now(), query: searchTopic, date: new Date().toLocaleDateString(), leads: molecules };
        const newHistory = [newEntry, ...history];
        setHistory(newHistory);
        localStorage.setItem('chem_history', JSON.stringify(newHistory));
      }
    } catch (err) {
      setChatMessages(prev => [...prev, { role: 'ai', text: "Error: Discovery engine unreachable. Check backend." }]);
    }
    setLoading(false);
  };

  // --- UPDATED CHAT AGENT ---
  const sendChatMessage = async () => {
    if (!chatInput || loading) return;

    const userMsg = chatInput;
    setChatInput(""); 
    setChatMessages(prev => [...prev, { role: 'user', text: userMsg }]);

    try {
      const response = await axios.post("http://localhost:8000/discover", { query: userMsg });
      const aiText = response.data.chat_response || response.data.summary || "I've processed your request.";
      
      setChatMessages(prev => [...prev, { role: 'ai', text: aiText }]);
      
      // If the chat query resulted in new discovery data, update the table
      if (response.data.data && response.data.data.length > 0) {
        setResults(response.data.data);
      }
    } catch (err) {
      setChatMessages(prev => [...prev, { role: 'ai', text: "Error: AI Agent is offline." }]);
    }
  };

  // --- UPDATED CSV DOWNLOAD (Includes new columns) ---
  const downloadCSV = (item) => {
    const headers = "SMILES,MW,LogP,HBA,HBD,Docking,QED\n";
    const rows = item.leads.map(m => 
      `"${m.SMILES}",${m.MW},${m.LogP},${m.HBA},${m.HBD},${m.Docking},${m.QED}`
    ).join("\n");
    
    const blob = new Blob([headers + rows], { type: 'text/csv' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${item.query.replace(/\s+/g, '_')}_leads.csv`;
    a.click();
  };

  return (
    <div className="flex h-screen bg-[#020617] text-slate-200 font-sans overflow-hidden">
      
      {/* SIDEBAR */}
      <div className="w-64 border-r border-slate-800 bg-[#0f172a]/30 p-5 flex flex-col">
        <div className="flex items-center gap-2 mb-10"><Beaker className="text-cyan-400" size={24} /><span className="font-bold tracking-tighter">CHEMSTREAM</span></div>
        <h2 className="text-[10px] font-bold text-slate-500 uppercase mb-4 flex items-center gap-2"><History size={12}/> Discovery History</h2>
        <div className="flex-1 overflow-y-auto space-y-2 pr-2 custom-scrollbar">
          {history.map(item => (
            <div key={item.id} onClick={() => downloadCSV(item)} className="p-3 bg-slate-900/50 border border-slate-800 rounded-lg hover:border-cyan-500 cursor-pointer group transition-all">
              <p className="text-[11px] truncate group-hover:text-cyan-400 font-medium">{item.query}</p>
              <p className="text-[9px] text-slate-600 mt-1">{item.date}</p>
            </div>
          ))}
        </div>
      </div>

      {/* CENTER: SEARCH & TABLE */}
      <div className="flex-1 flex flex-col p-8 overflow-hidden">
        <form onSubmit={runMainDiscovery} className="flex items-center gap-4 mb-8 bg-slate-900 p-2 rounded-2xl border border-slate-800 shadow-2xl focus-within:border-cyan-500/50 transition-all">
          <Search className="ml-3 text-slate-500" size={20}/>
          <input className="bg-transparent border-none outline-none flex-1 py-3 px-2 text-white placeholder:text-slate-600" 
                 placeholder="Search by target or filter (e.g., 'high mw > 400')..." 
                 value={query} onChange={e => setQuery(e.target.value)}/>
          <button type="submit" disabled={loading} className="bg-cyan-600 hover:bg-cyan-500 px-8 py-3 rounded-xl font-bold transition-all disabled:opacity-50">
            {loading ? "PROCESSING..." : "DISCOVER"}
          </button>
        </form>

        <div className="flex-1 bg-[#0f172a]/40 border border-slate-800 rounded-2xl overflow-hidden flex flex-col">
          <div className="p-4 border-b border-slate-800 bg-slate-900/50 text-[10px] font-bold text-cyan-400 uppercase tracking-widest flex justify-between items-center">
            <span><Database size={14} className="inline mr-2 mb-1"/> Lead Candidate Ranking</span>
            <span className="text-slate-500 lowercase font-normal italic">Showing top results with RDKit descriptors</span>
          </div>
          
          <div className="flex-1 overflow-y-auto">
            <table className="w-full text-left text-xs border-collapse">
              <thead className="sticky top-0 bg-slate-950 text-slate-500 z-10">
                <tr>
                  <th className="p-4 font-semibold border-b border-slate-800">SMILES</th>
                  <th className="p-4 font-semibold border-b border-slate-800">MW</th>
                  <th className="p-4 font-semibold border-b border-slate-800">LogP</th>
                  <th className="p-4 font-semibold border-b border-slate-800">HBA/D</th>
                  <th className="p-4 font-semibold border-b border-slate-800">Docking</th>
                  <th className="p-4 font-semibold border-b border-slate-800">QED</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/50">
                {results.map((mol, i) => (
                  <tr key={i} className="hover:bg-cyan-400/5 transition-colors font-mono group">
                    <td className="p-4 truncate max-w-[180px] text-slate-400 group-hover:text-slate-200" title={mol.SMILES}>{mol.SMILES}</td>
                    <td className="p-4 text-cyan-300/80">{mol.MW?.toFixed(1)}</td>
                    <td className="p-4 text-purple-400/80">{mol.LogP?.toFixed(2)}</td>
                    <td className="p-4">
                        <span className="text-blue-400">{mol.HBA}</span> / <span className="text-orange-400">{mol.HBD}</span>
                    </td>
                    <td className="p-4 text-emerald-400 font-bold">
                      {mol.Docking?.toFixed(2)}
                    </td>
                    <td className="p-4 text-slate-500">
                      {mol.QED?.toFixed(3)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
            {results.length === 0 && !loading && (
              <div className="flex flex-col items-center justify-center h-full text-slate-700">
                <Beaker size={48} className="mb-4 opacity-10"/>
                <p className="text-sm">Initiate discovery to populate leads</p>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* RIGHT SIDEBAR: CHAT */}
      <div className="w-80 border-l border-slate-800 bg-[#020617] flex flex-col shadow-2xl">
        <div className="p-5 border-b border-slate-800 font-bold text-[10px] text-cyan-500 tracking-widest uppercase flex items-center gap-2">
          <Sparkles size={14}/> AI Research Assistant
        </div>
        <div className="flex-1 overflow-y-auto p-4 space-y-4 custom-scrollbar">
          {chatMessages.map((msg, i) => (
            <div key={i} className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}>
              <div className={`max-w-[90%] p-3 rounded-2xl text-[11px] leading-relaxed shadow-sm ${
                msg.role === 'user' 
                ? 'bg-cyan-700 text-white rounded-tr-none' 
                : 'bg-slate-900 border border-slate-800 text-slate-300 rounded-tl-none'
              }`}>
                {msg.text}
              </div>
            </div>
          ))}
          <div ref={chatEndRef} />
        </div>
        <div className="p-4 border-t border-slate-800 bg-slate-900/30">
          <div className="flex gap-2 bg-slate-950 p-1 rounded-xl border border-slate-800 focus-within:border-cyan-500/50 transition-all">
            <input className="flex-1 bg-transparent border-none outline-none p-2 text-xs text-white" 
                   placeholder="Ask about these results..." 
                   value={chatInput} 
                   onChange={e => setChatInput(e.target.value)} 
                   onKeyDown={e => e.key === 'Enter' && sendChatMessage()}/>
            <button onClick={sendChatMessage} className="p-2 text-cyan-500 hover:text-cyan-400 transition-colors">
              <Send size={18}/>
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}