import React, { useState, useEffect } from 'react';
import { 
  Compass, 
  BarChart3, 
  Target, 
  Network, 
  Search, 
  FolderGit2, 
  FileCode, 
  Layers, 
  CheckCircle2, 
  AlertCircle,
  ArrowRight,
  TrendingUp,
  Code2
} from 'lucide-react';

const API_BASE_URL = 'http://localhost:8000';

export default function App() {
  const [activeTab, setActiveTab] = useState('overview');
  const [apiConnected, setApiConnected] = useState(false);
  const [repoPath, setRepoPath] = useState('.');
  const [issueText, setIssueText] = useState('Login fails after password reset');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  // Results State
  const [analysisReport, setAnalysisReport] = useState(null);
  const [rankingResults, setRankingResults] = useState(null);
  const [graphData, setGraphData] = useState(null);

  // Check API Health on Mount
  useEffect(() => {
    fetch(`${API_BASE_URL}/`)
      .then(res => res.json())
      .then(data => {
        if (data.message) setApiConnected(true);
      })
      .catch(() => setApiConnected(false));
  }, []);

  // Handler: Analyze Repository
  const handleAnalyzeRepo = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await fetch(`${API_BASE_URL}/repository/analyze`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ repo_url: repoPath })
      });
      if (!res.ok) throw new Error(`API Error ${res.status}: ${res.statusText}`);
      const data = await res.json();
      setAnalysisReport(data);
    } catch (err) {
      setError(err.message || 'Failed to analyze repository');
    } finally {
      setLoading(false);
    }
  };

  // Handler: Rank Candidate Files for Issue
  const handleRankIssue = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await fetch(`${API_BASE_URL}/ranking/`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ repo_path: repoPath, issue: issueText })
      });
      if (!res.ok) throw new Error(`API Error ${res.status}`);
      const data = await res.json();
      setRankingResults(data);
    } catch (err) {
      setError(err.message || 'Failed to rank candidate files');
    } finally {
      setLoading(false);
    }
  };

  // Handler: Load Dependency Graph
  const handleLoadGraph = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await fetch(`${API_BASE_URL}/repository/graph`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ repo_path: repoPath, issue: '' })
      });
      if (!res.ok) throw new Error(`API Error ${res.status}`);
      const data = await res.json();
      setGraphData(data);
    } catch (err) {
      setError(err.message || 'Failed to load repository graph');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="app-container">
      {/* Header */}
      <header className="header">
        <div className="brand">
          <div className="brand-icon">
            <Compass size={24} />
          </div>
          <div>
            <h1 className="brand-title">OpenSource Navigator</h1>
            <p style={{ fontSize: '0.85rem', color: 'var(--text-muted)' }}>
              AI-Powered Multi-Language Repository Analysis Platform
            </p>
          </div>
        </div>

        <div className="api-badge" style={{ borderColor: apiConnected ? 'rgba(16, 185, 129, 0.3)' : 'rgba(244, 63, 94, 0.3)', color: apiConnected ? 'var(--emerald)' : 'var(--rose)' }}>
          <span className="status-dot" style={{ backgroundColor: apiConnected ? 'var(--emerald)' : 'var(--rose)', boxShadow: apiConnected ? '0 0 8px var(--emerald)' : '0 0 8px var(--rose)' }}></span>
          {apiConnected ? 'FastAPI Connected (v1.0)' : 'API Disconnected'}
        </div>
      </header>

      {/* Main Tabs */}
      <nav className="tabs">
        <button 
          className={`tab-btn ${activeTab === 'overview' ? 'active' : ''}`}
          onClick={() => setActiveTab('overview')}
        >
          <BarChart3 size={18} /> Repository Overview
        </button>
        <button 
          className={`tab-btn ${activeTab === 'ranker' ? 'active' : ''}`}
          onClick={() => setActiveTab('ranker')}
        >
          <Target size={18} /> Issue Target Ranker
        </button>
        <button 
          className={`tab-btn ${activeTab === 'graph' ? 'active' : ''}`}
          onClick={() => setActiveTab('graph')}
        >
          <Network size={18} /> Dependency Graph
        </button>
      </nav>

      {/* Global Error Notice */}
      {error && (
        <div className="glass-card" style={{ borderLeft: '4px solid var(--rose)', background: 'rgba(244, 63, 94, 0.1)' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', color: 'var(--rose)' }}>
            <AlertCircle size={20} />
            <span style={{ fontWeight: 600 }}>Error:</span> {error}
          </div>
        </div>
      )}

      {/* TAB 1: OVERVIEW */}
      {activeTab === 'overview' && (
        <div>
          <div className="glass-card">
            <h2 style={{ fontSize: '1.2rem', fontWeight: 700, marginBottom: '0.5rem' }}>
              Analyze Repository
            </h2>
            <p style={{ fontSize: '0.9rem', color: 'var(--text-muted)' }}>
              Enter a GitHub Repository URL or relative directory path to inspect multi-language code metrics.
            </p>
            <div className="input-group">
              <input 
                type="text" 
                className="text-input" 
                value={repoPath} 
                onChange={e => setRepoPath(e.target.value)}
                placeholder="e.g. https://github.com/user/repo or ." 
              />
              <button 
                className="btn-primary" 
                onClick={handleAnalyzeRepo}
                disabled={loading}
              >
                {loading ? <div className="spinner"></div> : <><Search size={18} /> Analyze Repository</>}
              </button>
            </div>
          </div>

          {analysisReport && (
            <div>
              <div className="metrics-grid">
                <div className="metric-card">
                  <div className="metric-icon" style={{ background: 'rgba(99, 102, 241, 0.15)', color: 'var(--primary)' }}>
                    <FileCode size={24} />
                  </div>
                  <div>
                    <div className="metric-val">{analysisReport.total_files || 0}</div>
                    <div className="metric-label">Total Files</div>
                  </div>
                </div>

                <div className="metric-card">
                  <div className="metric-icon" style={{ background: 'rgba(6, 182, 212, 0.15)', color: 'var(--cyan)' }}>
                    <Layers size={24} />
                  </div>
                  <div>
                    <div className="metric-val">{analysisReport.total_directories || 0}</div>
                    <div className="metric-label">Total Directories</div>
                  </div>
                </div>

                <div className="metric-card">
                  <div className="metric-icon" style={{ background: 'rgba(168, 85, 247, 0.15)', color: 'var(--purple)' }}>
                    <Code2 size={24} />
                  </div>
                  <div>
                    <div className="metric-val">{Object.keys(analysisReport.languages || {}).length}</div>
                    <div className="metric-label">Detected Languages</div>
                  </div>
                </div>
              </div>

              <div className="glass-card">
                <h3 style={{ fontSize: '1.05rem', fontWeight: 600, marginBottom: '1rem' }}>Language Breakdown</h3>
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(180px, 1fr))', gap: '1rem' }}>
                  {Object.entries(analysisReport.languages || {}).map(([lang, count]) => (
                    <div key={lang} style={{ padding: '0.85rem', background: 'rgba(15, 23, 42, 0.5)', borderRadius: '10px', border: '1px solid var(--border-color)' }}>
                      <div style={{ fontSize: '0.85rem', color: 'var(--text-muted)' }}>{lang}</div>
                      <div style={{ fontSize: '1.25rem', fontWeight: 700, marginTop: '0.2rem' }}>{count} <span style={{ fontSize: '0.75rem', fontWeight: 400, color: 'var(--text-dim)' }}>files</span></div>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          )}
        </div>
      )}

      {/* TAB 2: ISSUE TARGET RANKER */}
      {activeTab === 'ranker' && (
        <div>
          <div className="glass-card">
            <h2 style={{ fontSize: '1.2rem', fontWeight: 700, marginBottom: '0.5rem' }}>
              Issue Target File Ranker
            </h2>
            <p style={{ fontSize: '0.9rem', color: 'var(--text-muted)' }}>
              Input a GitHub issue description. The ranking engine scores target files across Python, JS, TS, and Java using weighted keyword relevance, dependency connectivity, and AST complexity.
            </p>
            
            <div style={{ marginTop: '1.25rem' }}>
              <label style={{ fontSize: '0.85rem', fontWeight: 600, color: 'var(--text-muted)' }}>Repository Path</label>
              <input 
                type="text" 
                className="text-input" 
                style={{ width: '100%', marginTop: '0.35rem', marginBottom: '1rem' }}
                value={repoPath} 
                onChange={e => setRepoPath(e.target.value)}
              />

              <label style={{ fontSize: '0.85rem', fontWeight: 600, color: 'var(--text-muted)' }}>GitHub Issue Title / Description</label>
              <div className="input-group">
                <input 
                  type="text" 
                  className="text-input" 
                  value={issueText} 
                  onChange={e => setIssueText(e.target.value)}
                  placeholder="e.g. Fix authentication token expiration bug" 
                />
                <button 
                  className="btn-primary" 
                  onClick={handleRankIssue}
                  disabled={loading}
                >
                  {loading ? <div className="spinner"></div> : <><Target size={18} /> Rank Target Files</>}
                </button>
              </div>
            </div>
          </div>

          {rankingResults && (
            <div className="glass-card">
              <h3 style={{ fontSize: '1.1rem', fontWeight: 700, marginBottom: '1rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                <TrendingUp size={20} style={{ color: 'var(--cyan)' }} /> Ranked Target Candidates ({rankingResults.length} files)
              </h3>
              
              <table className="custom-table">
                <thead>
                  <tr>
                    <th>Rank</th>
                    <th>Target File</th>
                    <th>Issue Score (x5)</th>
                    <th>Dependency Score (x2)</th>
                    <th>AST Functions</th>
                    <th>Final Score</th>
                  </tr>
                </thead>
                <tbody>
                  {rankingResults.map((item, idx) => (
                    <tr key={idx}>
                      <td style={{ fontWeight: 700, color: idx === 0 ? 'var(--amber)' : 'var(--text-muted)' }}>#{idx + 1}</td>
                      <td style={{ fontFamily: 'var(--font-mono)', fontWeight: 600, color: 'white' }}>
                        {item.file}
                      </td>
                      <td style={{ color: 'var(--cyan)' }}>+{item.issue_score}</td>
                      <td style={{ color: 'var(--purple)' }}>+{item.dependency_score}</td>
                      <td style={{ color: 'var(--text-muted)' }}>{item.complexity_score}</td>
                      <td>
                        <span className="badge" style={{ background: idx === 0 ? 'rgba(245, 158, 11, 0.2)' : 'rgba(99, 102, 241, 0.2)', color: idx === 0 ? 'var(--amber)' : 'var(--primary)' }}>
                          {item.final_score} pts
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}

      {/* TAB 3: DEPENDENCY GRAPH */}
      {activeTab === 'graph' && (
        <div>
          <div className="glass-card">
            <h2 style={{ fontSize: '1.2rem', fontWeight: 700, marginBottom: '0.5rem' }}>
              Directed Dependency Graph
            </h2>
            <p style={{ fontSize: '0.9rem', color: 'var(--text-muted)' }}>
              Inspect directed module dependencies connecting local Python, JavaScript, TypeScript, and Java files.
            </p>
            <div className="input-group">
              <input 
                type="text" 
                className="text-input" 
                value={repoPath} 
                onChange={e => setRepoPath(e.target.value)}
              />
              <button 
                className="btn-primary" 
                onClick={handleLoadGraph}
                disabled={loading}
              >
                {loading ? <div className="spinner"></div> : <><Network size={18} /> Build Dependency Graph</>}
              </button>
            </div>
          </div>

          {graphData && (
            <div className="glass-card">
              <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '1rem' }}>
                <span style={{ fontSize: '0.9rem', fontWeight: 600, color: 'var(--text-muted)' }}>
                  Total Nodes: <strong style={{ color: 'white' }}>{graphData.nodes?.length || 0}</strong> | Edges: <strong style={{ color: 'var(--cyan)' }}>{graphData.edges?.length || 0}</strong>
                </span>
              </div>

              <div className="graph-canvas">
                {Object.entries(graphData.adjacency_list || {}).length === 0 ? (
                  <div style={{ color: 'var(--text-muted)', textAlign: 'center', padding: '3rem' }}>No local file dependencies detected.</div>
                ) : (
                  Object.entries(graphData.adjacency_list || {}).map(([node, neighbors]) => (
                    <div key={node} style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', flexWrap: 'wrap' }}>
                      <div className="node-chip" style={{ borderColor: 'var(--primary)' }}>
                        <FileCode size={16} style={{ color: 'var(--primary)' }} />
                        {node}
                      </div>
                      
                      {neighbors.length > 0 ? (
                        neighbors.map(target => (
                          <div key={target} style={{ display: 'inline-flex', alignItems: 'center', gap: '0.5rem' }}>
                            <ArrowRight className="arrow-icon" size={16} />
                            <div className="node-chip" style={{ borderColor: 'rgba(6, 182, 212, 0.4)' }}>
                              {target}
                            </div>
                          </div>
                        ))
                      ) : (
                        <span style={{ fontSize: '0.75rem', color: 'var(--text-dim)' }}>(No outbound local dependencies)</span>
                      )}
                    </div>
                  ))
                )}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
