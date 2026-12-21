import React from 'react';
import { 
  FileCode, 
  Layers, 
  Code2, 
  GitBranch, 
  Cpu, 
  AlertTriangle,
  Boxes,
  Activity,
  Search,
  Zap,
  Folder,
  Globe
} from 'lucide-react';


export default function OverviewView({ 
  repoPath, 
  setRepoPath, 
  handleAnalyzeRepo, 
  loading, 
  report 
}) {
  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
      {/* Search / Analyze Header Card */}
      <div className="glass-card">
        <h2 style={{ fontSize: '1.25rem', fontWeight: 700, marginBottom: '0.35rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
          <Search size={22} style={{ color: 'var(--cyan)' }} /> Analyze Repository
        </h2>
        <p style={{ fontSize: '0.875rem', color: 'var(--text-muted)' }}>
          Enter or paste a local directory path (e.g. <code>.</code>) or a public GitHub URL to run full multi-language AST analysis, IR conversion, and Knowledge Graph indexing.
        </p>

        <div className="input-group" style={{ marginTop: '1rem' }}>
          <input 
            type="text" 
            className="text-input" 
            value={repoPath} 
            onChange={e => setRepoPath(e.target.value)}
            onFocus={e => e.target.select()}
            placeholder="Enter local path (or leave empty for current directory .) or GitHub URL..." 
          />

          {repoPath && (
            <button
              type="button"
              className="btn-secondary"
              onClick={() => setRepoPath('')}
              disabled={loading}
              style={{ padding: '0.8rem 1rem' }}
              title="Clear input"
            >
              Clear
            </button>
          )}

          <button 
            className="btn-primary" 
            onClick={handleAnalyzeRepo}
            disabled={loading}
          >
            {loading ? <div className="spinner"></div> : <><Zap size={18} /> Analyze Repository</>}
          </button>
        </div>

        {/* Quick Clickable Preset Shortcuts */}
        <div style={{ display: 'flex', gap: '0.5rem', marginTop: '1rem', flexWrap: 'wrap', alignItems: 'center' }}>
          <span style={{ fontSize: '0.8rem', color: 'var(--text-muted)', fontWeight: 600 }}>Quick Presets:</span>
          <button
            type="button"
            onClick={() => setRepoPath('.')}
            style={{
              background: repoPath === '.' ? 'rgba(61, 139, 103, 0.16)' : 'var(--surface-elevated)',
              border: repoPath === '.' ? '1.5px solid var(--primary)' : '1px solid var(--border-color)',
              borderRadius: '16px',
              padding: '4px 12px',
              fontSize: '0.8rem',
              fontWeight: 600,
              color: repoPath === '.' ? 'var(--primary-deep)' : 'var(--text-muted)',
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              gap: '0.35rem'
            }}
          >
            <Folder size={12} /> Current Directory (.)
          </button>

          <button
            type="button"
            onClick={() => setRepoPath('https://github.com/pallets/flask')}
            style={{
              background: 'var(--surface-elevated)',
              border: '1px solid var(--border-color)',
              borderRadius: '16px',
              padding: '4px 12px',
              fontSize: '0.8rem',
              fontWeight: 600,
              color: 'var(--cyan)',
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              gap: '0.35rem'
            }}
          >
            <Globe size={12} /> Flask Sample (GitHub)
          </button>
        </div>
      </div>


      {report && (
        <>
          {/* Main Repository Title Badge */}
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <div>
              <h3 style={{ fontSize: '1.4rem', fontWeight: 800, color: 'var(--text-bright)' }}>
                {report.repository_name}
              </h3>

              <span style={{ fontSize: '0.85rem', fontFamily: 'var(--font-mono)', color: 'var(--text-muted)' }}>
                {report.repository_path}
              </span>
            </div>
            {report.graph_statistics?.has_cycles ? (
              <div style={{ padding: '0.5rem 1rem', background: 'rgba(168, 104, 31, 0.12)', border: '1px solid rgba(168, 104, 31, 0.35)', borderRadius: '8px', color: 'var(--amber)', fontSize: '0.85rem', fontWeight: 600, display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                <AlertTriangle size={16} /> {report.graph_statistics.total_cycles} Circular Dependencies Detected
              </div>
            ) : (
              <div style={{ padding: '0.5rem 1rem', background: 'rgba(61, 139, 103, 0.14)', border: '1px solid rgba(61, 139, 103, 0.35)', borderRadius: '8px', color: 'var(--primary-deep)', fontSize: '0.85rem', fontWeight: 600, display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                <Activity size={16} /> Clean Architecture (0 Cycles)
              </div>
            )}
          </div>

          {/* Core Metrics Grid */}
          <div className="metrics-grid">
            <div className="metric-card">
              <div className="metric-icon" style={{ background: 'rgba(61, 139, 103, 0.14)', color: 'var(--primary-deep)', borderColor: 'rgba(61, 139, 103, 0.3)' }}>
                <FileCode size={24} />
              </div>
              <div>
                <div className="metric-val">{report.total_files_scanned || 0}</div>
                <div className="metric-label">Source Files Scanned</div>
              </div>
            </div>

            <div className="metric-card">
              <div className="metric-icon" style={{ background: 'rgba(47, 125, 134, 0.14)', color: 'var(--cyan)', borderColor: 'rgba(47, 125, 134, 0.3)' }}>
                <Boxes size={24} />
              </div>
              <div>
                <div className="metric-val">
                  {(report.complexity_analysis?.total_classes || 0) + (report.complexity_analysis?.total_interfaces || 0)}
                </div>
                <div className="metric-label">Total Classes & Interfaces</div>
              </div>
            </div>

            <div className="metric-card">
              <div className="metric-icon" style={{ background: 'rgba(71, 101, 125, 0.14)', color: 'var(--purple)', borderColor: 'rgba(71, 101, 125, 0.3)' }}>
                <Code2 size={24} />
              </div>
              <div>
                <div className="metric-val">
                  {(report.complexity_analysis?.total_functions || 0) + (report.complexity_analysis?.total_methods || 0)}
                </div>
                <div className="metric-label">Functions & Methods</div>
              </div>
            </div>

            <div className="metric-card">
              <div className="metric-icon" style={{ background: 'rgba(38, 92, 68, 0.14)', color: 'var(--emerald)', borderColor: 'rgba(38, 92, 68, 0.3)' }}>
                <GitBranch size={24} />
              </div>
              <div>
                <div className="metric-val">{report.graph_statistics?.total_nodes || 0}</div>
                <div className="metric-label">Knowledge Graph Nodes</div>
              </div>
            </div>
          </div>

          {/* Breakdown Section: Languages & Graph Details */}
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(340px, 1fr))', gap: '1.5rem' }}>
            {/* Language Breakdown */}
            <div className="glass-card">
              <h3 style={{ fontSize: '1.1rem', fontWeight: 700, marginBottom: '0.5rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                <Layers size={20} style={{ color: 'var(--primary)' }} /> Languages Breakdown
              </h3>
              <p style={{ fontSize: '0.8rem', color: 'var(--text-muted)', marginBottom: '1rem' }}>
                <span style={{ padding: '2px 6px', background: 'rgba(61, 139, 103, 0.15)', border: '1px solid rgba(61, 139, 103, 0.35)', borderRadius: '4px', color: 'var(--primary-deep)', fontSize: '0.75rem', fontWeight: 700 }}>AST</span> languages are fully parsed into unified IR symbol nodes & graph dependencies. Non-AST files (docs/configs) are scanned for repository metrics.
              </p>

              <div style={{ display: 'flex', flexDirection: 'column', gap: '0.85rem' }}>
                {(() => {
                  const astLanguages = new Set(['Python', 'JavaScript', 'JavaScript (React)', 'TypeScript', 'TypeScript (React)', 'Java', 'Go', 'PHP', 'Ruby']);
                  const entries = Object.entries(report.language_summary || {});
                  const total = entries.reduce((acc, [_, count]) => acc + count, 0);

                  // Sort AST languages first, then by count descending
                  entries.sort(([langA, countA], [langB, countB]) => {
                    const isAstA = astLanguages.has(langA);
                    const isAstB = astLanguages.has(langB);
                    if (isAstA && !isAstB) return -1;
                    if (!isAstA && isAstB) return 1;
                    return countB - countA;
                  });

                  return entries.map(([lang, count]) => {
                    const rawPct = total > 0 ? (count / total) * 100 : 0;
                    let pctStr = '0%';
                    if (count > 0 && rawPct < 0.1) pctStr = '<0.1%';
                    else if (rawPct >= 0.1 && rawPct < 1) pctStr = `${rawPct.toFixed(1)}%`;
                    else pctStr = `${Math.round(rawPct)}%`;

                    const isAst = astLanguages.has(lang);
                    const barWidth = Math.max(rawPct, count > 0 ? 1.5 : 0);

                    return (
                      <div key={lang}>
                        <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.85rem', marginBottom: '0.35rem', fontWeight: 600 }}>
                          <span style={{ display: 'flex', alignItems: 'center', gap: '0.4rem' }}>
                            {lang}
                            {isAst && (
                              <span style={{ padding: '1px 6px', background: 'rgba(61, 139, 103, 0.14)', border: '1px solid rgba(61, 139, 103, 0.35)', borderRadius: '4px', color: 'var(--primary-deep)', fontSize: '0.65rem', fontWeight: 700 }}>
                                AST Supported
                              </span>
                            )}
                          </span>
                          <span style={{ color: 'var(--text-muted)' }}>{count} files ({pctStr})</span>
                        </div>
                        <div style={{ height: '8px', background: 'var(--surface-soft)', borderRadius: '4px', overflow: 'hidden' }}>
                          <div style={{ 
                            width: `${barWidth}%`, 
                            height: '100%', 
                            background: isAst 
                              ? 'linear-gradient(90deg, var(--primary-deep), var(--primary-light))' 
                              : 'rgba(79, 102, 91, 0.35)', 
                            borderRadius: '4px' 
                          }}></div>
                        </div>
                      </div>
                    );
                  });
                })()}
              </div>
            </div>


            {/* Code Complexity & Graph Stats */}
            <div className="glass-card">
              <h3 style={{ fontSize: '1.1rem', fontWeight: 700, marginBottom: '1rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                <Cpu size={20} style={{ color: 'var(--purple)' }} /> Complexity & Architecture Metrics
              </h3>
              <div style={{ display: 'flex', flexDirection: 'column', gap: '0.85rem' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', borderBottom: '1px solid var(--border-color)', paddingBottom: '0.5rem' }}>
                  <span style={{ color: 'var(--text-muted)', fontSize: '0.9rem' }}>Total Lines of Code</span>
                  <span style={{ fontWeight: 700, fontFamily: 'var(--font-mono)' }}>{report.complexity_analysis?.total_lines_of_code || 0}</span>
                </div>
                <div style={{ display: 'flex', justifyContent: 'space-between', borderBottom: '1px solid var(--border-color)', paddingBottom: '0.5rem' }}>
                  <span style={{ color: 'var(--text-muted)', fontSize: '0.9rem' }}>Avg Function Length</span>
                  <span style={{ fontWeight: 700, fontFamily: 'var(--font-mono)' }}>{report.complexity_analysis?.overall_avg_function_length || 0} lines</span>
                </div>
                <div style={{ display: 'flex', justifyContent: 'space-between', borderBottom: '1px solid var(--border-color)', paddingBottom: '0.5rem' }}>
                  <span style={{ color: 'var(--text-muted)', fontSize: '0.9rem' }}>Overall Cyclomatic Complexity</span>
                  <span style={{ fontWeight: 700, color: 'var(--cyan)', fontFamily: 'var(--font-mono)' }}>{report.complexity_analysis?.overall_cyclomatic_complexity || 0}</span>
                </div>
                <div style={{ display: 'flex', justifyContent: 'space-between', borderBottom: '1px solid var(--border-color)', paddingBottom: '0.5rem' }}>
                  <span style={{ color: 'var(--text-muted)', fontSize: '0.9rem' }}>Knowledge Graph Edges</span>
                  <span style={{ fontWeight: 700, fontFamily: 'var(--font-mono)' }}>{report.graph_statistics?.total_edges || 0} relationships</span>
                </div>
                <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                  <span style={{ color: 'var(--text-muted)', fontSize: '0.9rem' }}>Local File Dependencies</span>
                  <span style={{ fontWeight: 700, fontFamily: 'var(--font-mono)', color: 'var(--emerald)' }}>{report.dependency_analysis?.total_local_dependencies || 0}</span>
                </div>
              </div>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
