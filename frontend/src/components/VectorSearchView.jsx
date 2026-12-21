import React, { useState } from 'react';
import { Search, Sparkles, FileText, CheckCircle2, Network, Sliders } from 'lucide-react';

export default function VectorSearchView({ report, API_BASE_URL = 'http://localhost:8000' }) {
  const [query, setQuery] = useState('');
  const [searchResults, setSearchResults] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);


  // Hybrid Weights State (Default: 0.6 Semantic + 0.2 Existing + 0.2 Graph)
  const [wSemantic, setWSemantic] = useState(0.6);
  const [wExisting, setWExisting] = useState(0.2);
  const [wGraph, setWGraph] = useState(0.2);

  const handleSearch = async (e) => {
    if (e) e.preventDefault();
    if (!query.trim()) return;

    const repoId = report?.repository_id || report?.repository_name;
    if (!repoId) {
      setError('Please analyze a repository first in the Overview tab.');
      return;
    }

    setLoading(true);
    setError(null);

    try {
      const res = await fetch(`${API_BASE_URL}/ranking/hybrid?w_semantic=${wSemantic}&w_existing=${wExisting}&w_graph=${wGraph}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          repo_path: repoId,
          issue: query
        })
      });

      if (!res.ok) {
        // Fallback to standard vector search
        const fallbackRes = await fetch(`${API_BASE_URL}/repository/${repoId}/search?q=${encodeURIComponent(query)}&top_k=5`);
        if (!fallbackRes.ok) {
          throw new Error('Search request failed.');
        }
        const fallbackData = await fallbackRes.json();
        setSearchResults(fallbackData);
      } else {
        const data = await res.json();
        setSearchResults({
          query,
          total_results: data.length,
          results: data
        });
      }
    } catch (err) {
      setError(err.message || 'Failed to execute hybrid search');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="view-section">
      <div className="glass-card" style={{ padding: '1.75rem', marginBottom: '1.5rem' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', marginBottom: '0.5rem' }}>
          <div style={{ background: 'linear-gradient(135deg, var(--primary), var(--primary-deep))', padding: '9px', borderRadius: '10px', color: '#f9f5ee', display: 'flex' }}>
            <Sparkles size={20} />
          </div>
          <div>
            <h2 style={{ fontSize: '1.3rem', fontWeight: '700', color: 'var(--text-bright)' }}>
              Hybrid Ranking (Semantic + Existing Score + Graph Relevance)
            </h2>
            <p style={{ fontSize: '0.85rem', color: 'var(--text-muted)' }}>
              Formula: <code>Final Score = {wSemantic} × Semantic + {wExisting} × Existing + {wGraph} × Graph Relevance</code>
            </p>
          </div>
        </div>

        <form onSubmit={handleSearch} style={{ display: 'flex', gap: '0.75rem', marginTop: '1.25rem', flexWrap: 'wrap' }}>
          <div style={{ position: 'relative', flex: 1, minWidth: '280px' }}>
            <Search size={18} style={{ position: 'absolute', left: '14px', top: '50%', transform: 'translateY(-50%)', color: 'var(--text-muted)' }} />
            <input
              type="text"
              className="glass-input"
              style={{ width: '100%', paddingLeft: '2.5rem' }}
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="e.g. Describe an issue or question (e.g. Where is password reset implemented?)"

            />
          </div>
          <button type="submit" className="glass-btn primary" disabled={loading} style={{ minWidth: '140px', justifyContent: 'center' }}>
            <Sparkles size={16} />
            {loading ? 'Searching...' : 'Hybrid Search'}
          </button>
        </form>

        {/* Weights Adjuster Box */}
        <div style={{ marginTop: '1.25rem', padding: '0.8rem 1rem', background: 'var(--surface-soft)', borderRadius: '10px', border: '1px solid var(--border-color)', display: 'flex', gap: '1.5rem', flexWrap: 'wrap', alignItems: 'center' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.4rem', fontSize: '0.85rem', fontWeight: 600, color: 'var(--text-bright)' }}>
            <Sliders size={16} style={{ color: 'var(--primary-deep)' }} /> Formula Weights:
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', fontSize: '0.82rem', color: 'var(--text-muted)' }}>
            <span>Semantic ({wSemantic}):</span>
            <input
              type="range"
              min="0.1"
              max="0.8"
              step="0.1"
              value={wSemantic}
              onChange={(e) => setWSemantic(parseFloat(e.target.value))}
              style={{ accentColor: 'var(--cyan)', cursor: 'pointer' }}
            />
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', fontSize: '0.82rem', color: 'var(--text-muted)' }}>
            <span>Existing AST ({wExisting}):</span>
            <input
              type="range"
              min="0.1"
              max="0.5"
              step="0.1"
              value={wExisting}
              onChange={(e) => setWExisting(parseFloat(e.target.value))}
              style={{ accentColor: 'var(--amber)', cursor: 'pointer' }}
            />
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', fontSize: '0.82rem', color: 'var(--text-muted)' }}>
            <span>Graph Rel ({wGraph}):</span>
            <input
              type="range"
              min="0.1"
              max="0.5"
              step="0.1"
              value={wGraph}
              onChange={(e) => setWGraph(parseFloat(e.target.value))}
              style={{ accentColor: 'var(--primary)', cursor: 'pointer' }}
            />
          </div>
        </div>
      </div>

      {/* Error Message */}
      {error && (
        <div className="glass-card" style={{ borderLeft: '4px solid var(--rose)', background: 'rgba(180, 67, 58, 0.08)', color: 'var(--rose)', marginBottom: '1.5rem' }}>
          {error}
        </div>
      )}

      {/* Search Results Display */}
      {searchResults && (
        <div>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1rem', gap: '0.75rem', flexWrap: 'wrap' }}>
            <h3 style={{ fontSize: '1.1rem', fontWeight: 700, color: 'var(--text-bright)' }}>
              Ranked Results ({searchResults.total_results || searchResults.results.length} matches)
            </h3>
            <span className="badge info" style={{ background: 'rgba(47, 125, 134, 0.12)', color: 'var(--cyan)', border: '1px solid rgba(47, 125, 134, 0.3)' }}>
              Query: "{searchResults.query}"
            </span>
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '1.25rem' }}>
            {searchResults.results.map((res, idx) => {
              const finalScore = res.final_score ?? res.similarity_score ?? 0;
              const simPercent = Math.round(finalScore * 100);
              let scoreColor = 'var(--primary-deep)';
              if (simPercent < 50) scoreColor = 'var(--amber)';
              if (simPercent < 30) scoreColor = 'var(--text-muted)';

              const breakdown = res.score_breakdown || {};
              const semScore = breakdown.semantic_score ?? res.similarity_score ?? 0;
              const extScore = breakdown.existing_score ?? 0.5;
              const grScore = breakdown.graph_relevance ?? 0.4;

              return (
                <div key={idx} className="glass-card" style={{ padding: '1.25rem', borderLeft: `4px solid ${scoreColor}` }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: '0.5rem', marginBottom: '0.75rem' }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                      <span style={{
                        background: 'var(--surface-soft)',
                        width: '24px',
                        height: '24px',
                        borderRadius: '50%',
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'center',
                        fontSize: '0.8rem',
                        fontWeight: 700,
                        color: 'var(--primary-deep)'
                      }}>
                        {idx + 1}
                      </span>
                      <FileText size={16} style={{ color: 'var(--primary)' }} />
                      <span style={{ fontWeight: 600, color: 'var(--text-bright)', fontSize: '0.95rem' }}>
                        {res.file}
                      </span>
                      <span style={{ color: 'var(--text-muted)', fontSize: '0.85rem' }}>
                        ➔ <strong style={{ color: 'var(--primary-deep)' }}>{res.symbol || 'Global'}</strong>
                      </span>
                    </div>

                    <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
                      <span className="badge" style={{ background: 'rgba(71, 101, 125, 0.12)', color: 'var(--purple)', border: '1px solid rgba(71, 101, 125, 0.28)' }}>
                        {res.type || 'Chunk'}
                      </span>
                      <div style={{
                        display: 'flex',
                        alignItems: 'center',
                        gap: '0.35rem',
                        background: 'rgba(61, 139, 103, 0.12)',
                        color: scoreColor,
                        padding: '4px 10px',
                        borderRadius: '12px',
                        fontSize: '0.85rem',
                        fontWeight: 700,
                        border: '1px solid rgba(61, 139, 103, 0.3)'
                      }}>
                        <CheckCircle2 size={14} />
                        Final Score: {finalScore} ({simPercent}%)
                      </div>
                    </div>
                  </div>

                  {/* Weighted Formula Score Breakdown Bar */}
                  <div style={{ display: 'flex', gap: '0.5rem', flexWrap: 'wrap', marginBottom: '0.85rem' }}>
                    <span style={{ fontSize: '0.78rem', background: 'rgba(47, 125, 134, 0.11)', color: 'var(--cyan)', padding: '2px 8px', borderRadius: '10px', border: '1px solid rgba(47, 125, 134, 0.25)', fontWeight: 600 }}>
                      {breakdown.weights?.semantic ?? wSemantic} × Semantic: {semScore}
                    </span>
                    <span style={{ fontSize: '0.78rem', background: 'rgba(168, 104, 31, 0.11)', color: 'var(--amber)', padding: '2px 8px', borderRadius: '10px', border: '1px solid rgba(168, 104, 31, 0.25)', fontWeight: 600 }}>
                      {breakdown.weights?.existing ?? wExisting} × Existing AST: {extScore}
                    </span>
                    <span style={{ fontSize: '0.78rem', background: 'rgba(61, 139, 103, 0.12)', color: 'var(--primary-deep)', padding: '2px 8px', borderRadius: '10px', border: '1px solid rgba(61, 139, 103, 0.28)', fontWeight: 600 }}>
                      {breakdown.weights?.graph ?? wGraph} × Graph Rel: {grScore}
                    </span>
                  </div>

                  {/* Code Snippet Box */}
                  {res.code && (
                    <div style={{ position: 'relative' }}>
                      <pre style={{
                        background: 'var(--code-bg)',
                        padding: '1rem',
                        borderRadius: '10px',
                        border: '1px solid var(--border-strong)',
                        fontSize: '0.84rem',
                        fontFamily: 'var(--font-mono)',
                        color: 'var(--code-text)',
                        overflowX: 'auto',
                        whiteSpace: 'pre-wrap',
                        lineHeight: '1.55'
                      }}>
                        {res.code}
                      </pre>
                    </div>
                  )}

                  {/* Metadata line */}
                  <div style={{ marginTop: '0.75rem', display: 'flex', gap: '1rem', fontSize: '0.8rem', color: 'var(--text-muted)' }}>
                    <span>Language: <strong>{res.metadata?.language || 'Code'}</strong></span>
                    {res.metadata?.lines && <span>Lines: <strong>{res.metadata.lines}</strong></span>}
                  </div>

                  {/* Graph Relationships Tree Explanation Layer */}
                  <div style={{
                    marginTop: '0.85rem',
                    padding: '0.85rem 1rem',
                    background: 'rgba(61, 139, 103, 0.07)',
                    borderRadius: '8px',
                    border: '1px solid rgba(61, 139, 103, 0.22)',
                    fontFamily: 'var(--font-mono)',
                    fontSize: '0.82rem',
                    color: 'var(--text-muted)'
                  }}>
                    <div style={{ fontWeight: 700, color: 'var(--primary-deep)', marginBottom: '0.5rem', fontFamily: 'Inter, sans-serif', display: 'flex', alignItems: 'center', gap: '0.4rem' }}>
                      <Network size={14} /> Graph Relationships & Navigation Explanation:
                    </div>

                    <div style={{ display: 'flex', flexDirection: 'column', gap: '0.3rem', paddingLeft: '0.25rem' }}>
                      <div style={{ color: 'var(--text-bright)', fontWeight: 600 }}>
                        {res.file}
                      </div>

                      {res.graph_context?.imports && res.graph_context.imports.length > 0 && (
                        <div style={{ display: 'flex', gap: '0.5rem' }}>
                          <span style={{ color: 'var(--primary)' }}>│   ├── imports →</span>
                          <span style={{ color: 'var(--cyan)' }}>{res.graph_context.imports.join(', ')}</span>
                        </div>
                      )}

                      {res.graph_context?.calls && res.graph_context.calls.length > 0 && (
                        <div style={{ display: 'flex', gap: '0.5rem' }}>
                          <span style={{ color: 'var(--primary)' }}>│   ├── calls →</span>
                          <span style={{ color: 'var(--primary-deep)' }}>{res.graph_context.calls.join(', ')}</span>
                        </div>
                      )}

                      {res.graph_context?.depends_on && res.graph_context.depends_on.length > 0 && (
                        <div style={{ display: 'flex', gap: '0.5rem' }}>
                          <span style={{ color: 'var(--primary)' }}>│   └── depends_on →</span>
                          <span style={{ color: 'var(--amber)' }}>{res.graph_context.depends_on.join(', ')}</span>
                        </div>
                      )}

                      {(!res.graph_context?.imports?.length && !res.graph_context?.calls?.length && !res.graph_context?.depends_on?.length) && (
                        <div style={{ color: 'var(--text-muted)', fontStyle: 'italic', paddingLeft: '1rem' }}>
                          │   └── (No outgoing imports, calls, or dependencies registered in graph)
                        </div>
                      )}
                    </div>
                  </div>

                </div>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
}
