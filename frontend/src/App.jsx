import React, { useState, useEffect } from 'react';
import { 
  Compass, 
  BarChart3, 
  FolderTree, 
  Network, 
  ShieldAlert, 
  AlertCircle,
  Sparkles
} from 'lucide-react';

import OverviewView from './components/OverviewView';
import FileExplorerView from './components/FileExplorerView';
import RepositoryGraphView from './components/RepositoryGraphView';
import ImpactView from './components/ImpactView';
import VectorSearchView from './components/VectorSearchView';

const API_BASE_URL = 'http://localhost:8000';

export default function App() {
  const [activeTab, setActiveTab] = useState('overview');
  const [apiConnected, setApiConnected] = useState(false);
  const [repoPath, setRepoPath] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  // Global State Stores
  const [analysisReport, setAnalysisReport] = useState(null);
  const [graphData, setGraphData] = useState(null);

  // Check API Health on Mount & Pre-load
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
      const targetPath = repoPath.trim() || '.';
      const res = await fetch(`${API_BASE_URL}/repository/analyze`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ repo_path: targetPath })
      });

      if (!res.ok) {
        const errData = await res.json().catch(() => ({}));
        throw new Error(errData.detail || `API Error ${res.status}: ${res.statusText}`);
      }
      const data = await res.json();
      setAnalysisReport(data);

      // Reuse graph payload already returned by /repository/analyze
      if (data.graph) {
        setGraphData(data.graph);
      }
    } catch (err) {
      setError(err.message || 'Failed to analyze repository');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="app-container">
      {/* Top Header Bar */}
      <header className="header">
        <div className="brand">
          <div className="brand-icon">
            <Compass size={24} />
          </div>
          <div>
            <h1 className="brand-title">Code Radar</h1>
            <p style={{ fontSize: '0.85rem', color: 'var(--text-muted)' }}>
              AI-Powered Multi-Language Repository Radar & Graph Intelligence Platform
            </p>

          </div>
        </div>

        <div className="api-badge" style={{
          background: apiConnected ? 'rgba(61, 139, 103, 0.12)' : 'rgba(180, 67, 58, 0.1)',
          borderColor: apiConnected ? 'rgba(61, 139, 103, 0.35)' : 'rgba(180, 67, 58, 0.35)',
          color: apiConnected ? 'var(--primary-deep)' : 'var(--rose)'
        }}>
          <span className="status-dot" style={{
            backgroundColor: apiConnected ? 'var(--primary)' : 'var(--rose)',
            boxShadow: apiConnected ? '0 0 8px rgba(61, 139, 103, 0.5)' : '0 0 8px rgba(180, 67, 58, 0.5)'
          }}></span>
          {apiConnected ? 'FastAPI Connected (v1.0)' : 'API Offline (http://localhost:8000)'}
        </div>
      </header>

      {/* Main Navigation Tabs */}
      <nav className="tabs">
        <button 
          className={`tab-btn ${activeTab === 'overview' ? 'active' : ''}`}
          onClick={() => setActiveTab('overview')}
        >
          <BarChart3 size={18} /> 1. Repository Overview
        </button>
        <button 
          className={`tab-btn ${activeTab === 'explorer' ? 'active' : ''}`}
          onClick={() => setActiveTab('explorer')}
        >
          <FolderTree size={18} /> 2. File Explorer
        </button>
        <button 
          className={`tab-btn ${activeTab === 'graph' ? 'active' : ''}`}
          onClick={() => setActiveTab('graph')}
        >
          <Network size={18} /> 3. Repository Graph
        </button>
        <button 
          className={`tab-btn ${activeTab === 'impact' ? 'active' : ''}`}
          onClick={() => setActiveTab('impact')}
        >
          <ShieldAlert size={18} /> 4. Dependency & Impact View
        </button>
        <button 
          className={`tab-btn ${activeTab === 'search' ? 'active' : ''}`}
          onClick={() => setActiveTab('search')}
        >
          <Sparkles size={18} /> 5. AI Vector Search (FAISS)
        </button>
      </nav>

      {/* Global Error Banner */}
      {error && (
        <div className="glass-card" style={{ borderLeft: '4px solid var(--rose)', background: 'rgba(180, 67, 58, 0.08)', color: 'var(--rose)' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
            <AlertCircle size={20} />
            <span style={{ fontWeight: 600 }}>Error:</span> {error}
          </div>
        </div>
      )}

      {/* TAB 1: REPOSITORY OVERVIEW */}
      {activeTab === 'overview' && (
        <OverviewView 
          repoPath={repoPath}
          setRepoPath={setRepoPath}
          handleAnalyzeRepo={handleAnalyzeRepo}
          loading={loading}
          report={analysisReport}
        />
      )}

      {/* TAB 2: FILE EXPLORER */}
      {activeTab === 'explorer' && (
        <FileExplorerView 
          key={analysisReport?.repository_id || 'empty'}
          report={analysisReport}
        />
      )}

      {/* TAB 3: REPOSITORY GRAPH */}
      {activeTab === 'graph' && (
        <RepositoryGraphView 
          key={analysisReport?.repository_id || 'empty'}
          graphData={graphData}
          report={analysisReport}
        />
      )}

      {/* TAB 4: DEPENDENCY & IMPACT VIEW */}
      {activeTab === 'impact' && (
        <ImpactView 
          key={analysisReport?.repository_id || 'empty'}
          report={analysisReport}
          API_BASE_URL={API_BASE_URL}
        />
      )}

      {/* TAB 5: AI VECTOR SEARCH (FAISS) */}
      {activeTab === 'search' && (
        <VectorSearchView 
          key={analysisReport?.repository_id || 'empty'}
          report={analysisReport}
          API_BASE_URL={API_BASE_URL}
        />
      )}
    </div>
  );
}
