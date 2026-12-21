import React, { useState } from 'react';
import { 
  GitPullRequest, 
  ArrowRight, 
  ArrowLeft, 
  AlertOctagon, 
  ShieldAlert, 
  Zap
} from 'lucide-react';

export default function ImpactView({ report, API_BASE_URL }) {
  const files = report?.ir?.files || [];
  const repoId = report?.repository_id || report?.repository_name;

  const [selectedFilePath, setSelectedFilePath] = useState(files[0]?.relative_path || '');
  const [impactData, setImpactData] = useState(null);
  const [dependencyData, setDependencyData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  // Fetch Dependencies & Impact Analysis for selected file
  const handleAnalyzeImpact = async () => {
    if (!selectedFilePath || !repoId) return;
    setLoading(true);
    setError(null);

    try {
      // 1. Fetch Dependencies & Dependents
      const depRes = await fetch(`${API_BASE_URL}/repository/${repoId}/dependencies/${encodeURIComponent(selectedFilePath)}`);
      if (depRes.ok) {
        const depJson = await depRes.json();
        setDependencyData(depJson);
      }

      // 2. Fetch Impact / Blast Radius Analysis
      const impactRes = await fetch(`${API_BASE_URL}/repository/${repoId}/impact/${encodeURIComponent(selectedFilePath)}?max_depth=3`);
      if (impactRes.ok) {
        const impactJson = await impactRes.json();
        setImpactData(impactJson);
      }
    } catch (err) {
      setError(err.message || 'Failed to fetch impact analysis');
    } finally {
      setLoading(false);
    }
  };

  if (!files || files.length === 0) {
    return (
      <div className="glass-card" style={{ textAlign: 'center', padding: '3rem 1.5rem' }}>
        <GitPullRequest size={48} style={{ color: 'var(--text-dim)', marginBottom: '1rem' }} />
        <h3 style={{ fontSize: '1.1rem', fontWeight: 600 }}>No Parsed Repository Data</h3>
        <p style={{ fontSize: '0.85rem', color: 'var(--text-muted)', marginTop: '0.5rem' }}>
          Run "Analyze Repository" in the Overview tab to enable Dependency & Blast Radius Impact Analysis.
        </p>
      </div>
    );
  }

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
      {/* File Selector Card */}
      <div className="glass-card">
        <h2 style={{ fontSize: '1.2rem', fontWeight: 700, marginBottom: '0.5rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
          <ShieldAlert size={22} style={{ color: 'var(--rose)' }} /> Change Impact & Blast Radius Analysis
        </h2>
        <p style={{ fontSize: '0.875rem', color: 'var(--text-muted)' }}>
          Select a target file to calculate its downstream dependencies, upstream dependents, and change impact blast radius.
        </p>

        <div className="input-group" style={{ marginTop: '1.25rem' }}>
          <select
            value={selectedFilePath}
            onChange={(e) => setSelectedFilePath(e.target.value)}
            className="text-input"
            style={{ fontFamily: 'var(--font-mono)' }}
          >
            {files.map((f) => (
              <option key={f.id} value={f.relative_path} style={{ background: '#f9f5ee', color: '#14241d' }}>
                {f.relative_path} ({f.language})
              </option>
            ))}
          </select>

          <button 
            className="btn-primary" 
            onClick={handleAnalyzeImpact}
            disabled={loading}
          >
            {loading ? <div className="spinner"></div> : <><Zap size={18} /> Calculate Impact</>}
          </button>
        </div>
      </div>

      {error && (
        <div className="glass-card" style={{ borderLeft: '4px solid var(--rose)', background: 'rgba(180, 67, 58, 0.08)', color: 'var(--rose)' }}>
          Error: {error}
        </div>
      )}

      {/* Main Results Display */}
      {(dependencyData || impactData) && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
          {/* Top Summary Banner */}
          {impactData && (
            <div className="glass-card" style={{ background: 'rgba(180, 67, 58, 0.07)', border: '1px solid rgba(180, 67, 58, 0.28)' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '1rem', flexWrap: 'wrap' }}>
                <div>
                  <h3 style={{ fontSize: '1.2rem', fontWeight: 700, color: 'var(--text-bright)', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                    <AlertOctagon size={22} style={{ color: 'var(--rose)' }} /> Blast Radius: {impactData.total_affected_nodes} Downstream Components Affected
                  </h3>
                  <p style={{ fontSize: '0.85rem', color: 'var(--text-muted)', marginTop: '0.25rem' }}>
                    If <span style={{ fontFamily: 'var(--font-mono)', color: 'var(--primary-deep)', fontWeight: 700 }}>{selectedFilePath}</span> is modified, reverse-dependency traversal detected up to depth {impactData.max_impact_depth}.
                  </p>
                </div>
                <div style={{ padding: '0.5rem 1.15rem', background: impactData.total_affected_nodes > 2 ? 'rgba(180, 67, 58, 0.14)' : 'rgba(61, 139, 103, 0.14)', border: `1px solid ${impactData.total_affected_nodes > 2 ? 'rgba(180, 67, 58, 0.35)' : 'rgba(61, 139, 103, 0.35)'}`, borderRadius: '8px', fontWeight: 700, fontSize: '0.85rem', color: impactData.total_affected_nodes > 2 ? 'var(--rose)' : 'var(--primary-deep)' }}>
                  {impactData.total_affected_nodes > 2 ? 'HIGH BLAST RADIUS' : 'LOW RISK'}
                </div>
              </div>
            </div>
          )}

          {/* 3-Column Column View: Dependencies | Dependents | Impacted Nodes */}
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))', gap: '1.25rem' }}>
            {/* Column 1: Direct Dependencies (Outgoing) */}
            <div className="glass-card">
              <h4 style={{ fontSize: '1rem', fontWeight: 700, marginBottom: '1rem', display: 'flex', alignItems: 'center', gap: '0.5rem', color: 'var(--cyan)' }}>
                <ArrowRight size={18} /> Dependencies (Outgoing)
              </h4>
              {(!dependencyData?.dependencies || dependencyData.dependencies.length === 0) ? (
                <p style={{ fontSize: '0.85rem', color: 'var(--text-dim)' }}>No outgoing dependencies.</p>
              ) : (
                <div style={{ display: 'flex', flexDirection: 'column', gap: '0.65rem' }}>
                  {dependencyData.dependencies.map((dep, idx) => (
                    <div key={idx} style={{ padding: '0.65rem', background: 'var(--surface-elevated)', borderRadius: '8px', border: '1px solid var(--border-color)', fontFamily: 'var(--font-mono)', fontSize: '0.85rem' }}>
                      <span style={{ color: 'var(--cyan)', fontWeight: 600 }}>{dep.name || dep.id}</span>
                      <div style={{ fontSize: '0.75rem', color: 'var(--text-dim)', marginTop: '0.2rem' }}>
                        {dep.qualified_name || dep.relative_path}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>

            {/* Column 2: Direct Dependents (Incoming) */}
            <div className="glass-card">
              <h4 style={{ fontSize: '1rem', fontWeight: 700, marginBottom: '1rem', display: 'flex', alignItems: 'center', gap: '0.5rem', color: 'var(--purple)' }}>
                <ArrowLeft size={18} /> Dependents (Incoming)
              </h4>
              {(!dependencyData?.dependents || dependencyData.dependents.length === 0) ? (
                <p style={{ fontSize: '0.85rem', color: 'var(--text-dim)' }}>No incoming dependents.</p>
              ) : (
                <div style={{ display: 'flex', flexDirection: 'column', gap: '0.65rem' }}>
                  {dependencyData.dependents.map((dep, idx) => (
                    <div key={idx} style={{ padding: '0.65rem', background: 'var(--surface-elevated)', borderRadius: '8px', border: '1px solid var(--border-color)', fontFamily: 'var(--font-mono)', fontSize: '0.85rem' }}>
                      <span style={{ color: 'var(--purple)', fontWeight: 600 }}>{dep.name || dep.id}</span>
                      <div style={{ fontSize: '0.75rem', color: 'var(--text-dim)', marginTop: '0.2rem' }}>
                        {dep.qualified_name || dep.relative_path}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>

            {/* Column 3: Change Blast Radius Impact */}
            <div className="glass-card">
              <h4 style={{ fontSize: '1rem', fontWeight: 700, marginBottom: '1rem', display: 'flex', alignItems: 'center', gap: '0.5rem', color: 'var(--rose)' }}>
                <ShieldAlert size={18} /> Potentially Affected ({impactData?.impacted_nodes?.length || 0})
              </h4>
              {(!impactData?.impacted_nodes || impactData.impacted_nodes.length === 0) ? (
                <p style={{ fontSize: '0.85rem', color: 'var(--text-dim)' }}>No downstream files affected.</p>
              ) : (
                <div style={{ display: 'flex', flexDirection: 'column', gap: '0.65rem' }}>
                  {impactData.impacted_nodes.map((item, idx) => (
                    <div key={idx} style={{ padding: '0.75rem', background: 'rgba(180, 67, 58, 0.06)', borderRadius: '8px', border: '1px solid rgba(180, 67, 58, 0.22)' }}>
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', fontFamily: 'var(--font-mono)', fontSize: '0.85rem', fontWeight: 600, color: 'var(--text-bright)' }}>
                        <span>{item.node_name}</span>
                        <span style={{ fontSize: '0.75rem', color: 'var(--rose)' }}>Depth {item.impact_depth}</span>
                      </div>
                      <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)', fontFamily: 'var(--font-mono)', marginTop: '0.25rem' }}>
                        {item.relative_path}
                      </div>
                      <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.75rem', color: 'var(--text-dim)', marginTop: '0.35rem' }}>
                        <span>Via: {item.relationship_type}</span>
                        <span>Score: {item.impact_score}</span>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
