import React, { useMemo, useState } from 'react';
import { 
  Network, 
  ZoomIn, 
  ZoomOut, 
  RotateCcw, 
  Filter, 
  GitCommit
} from 'lucide-react';

export default function RepositoryGraphView({ graphData, report }) {
  const [zoom, setZoom] = useState(1);
  const [selectedNode, setSelectedNode] = useState(null);
  const [edgeFilter, setEdgeFilter] = useState('ALL');

  const nodes = useMemo(() => graphData?.nodes || report?.graph?.nodes || [], [graphData, report]);
  const edges = useMemo(() => graphData?.edges || report?.graph?.edges || [], [graphData, report]);

  // Filter edges based on dropdown
  const filteredEdges = useMemo(() => edges.filter(e => {
    if (edgeFilter === 'ALL') return true;
    const rel = e.relationship_type || e.type || '';
    return rel.toUpperCase() === edgeFilter;
  }), [edges, edgeFilter]);

  const activeNode = selectedNode || nodes[0];

  // Memoize ID -> name lookup map
  const nodeMap = useMemo(
    () => new Map(nodes.map(n => [n.id, n.name || n.relative_path || n.id])),
    [nodes]
  );
  const getNodeName = (id) => nodeMap.get(id) || id;

  const outgoingConnections = useMemo(() => {
    if (!activeNode) return [];
    return filteredEdges.filter(e => e.source === activeNode.id);
  }, [filteredEdges, activeNode]);

  if (!nodes || nodes.length === 0) {
    return (
      <div className="glass-card" style={{ textAlign: 'center', padding: '3rem 1.5rem' }}>
        <Network size={48} style={{ color: 'var(--text-dim)', marginBottom: '1rem' }} />
        <h3 style={{ fontSize: '1.1rem', fontWeight: 600 }}>No Knowledge Graph Data</h3>
        <p style={{ fontSize: '0.85rem', color: 'var(--text-muted)', marginTop: '0.5rem' }}>
          Run "Analyze Repository" in the Overview tab to build the Repository Knowledge Graph.
        </p>
      </div>
    );
  }


  // Helper to color node by type
  const getNodeColor = (type) => {
    const t = (type || '').toLowerCase();
    if (t.includes('file')) return 'var(--primary)';
    if (t.includes('class')) return 'var(--cyan)';
    if (t.includes('function')) return 'var(--purple)';
    return 'var(--emerald)';
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '1.25rem' }}>
      {/* Control Bar */}
      <div className="glass-card" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '1rem 1.5rem' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '1rem' }}>
          <h3 style={{ fontSize: '1.1rem', fontWeight: 700, display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            <Network size={20} style={{ color: 'var(--primary)' }} /> Repository Knowledge Graph
          </h3>
          <span style={{ fontSize: '0.85rem', color: 'var(--text-muted)', fontFamily: 'var(--font-mono)' }}>
            {nodes.length} Nodes · {edges.length} Directed Edges
          </span>
        </div>

        {/* Zoom & Filter Buttons */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.35rem', background: 'rgba(15, 23, 42, 0.6)', padding: '0.35rem 0.75rem', borderRadius: '8px', border: '1px solid var(--border-color)', fontSize: '0.85rem' }}>
            <Filter size={16} style={{ color: 'var(--cyan)' }} />
            <select 
              value={edgeFilter} 
              onChange={e => setEdgeFilter(e.target.value)}
              style={{ background: 'transparent', border: 'none', color: 'var(--text-bright)', fontWeight: 600, outline: 'none', cursor: 'pointer' }}
            >
              <option value="ALL" style={{ background: '#0f1418', color: '#f4ede2' }}>All Edges</option>
              <option value="IMPORTS" style={{ background: '#0f1418', color: '#f4ede2' }}>IMPORTS Only</option>
              <option value="CALLS" style={{ background: '#0f1418', color: '#f4ede2' }}>CALLS Only</option>
              <option value="DEPENDS_ON" style={{ background: '#0f1418', color: '#f4ede2' }}>DEPENDS_ON Only</option>
              <option value="CONTAINS" style={{ background: '#0f1418', color: '#f4ede2' }}>CONTAINS Only</option>
              <option value="DEFINES" style={{ background: '#0f1418', color: '#f4ede2' }}>DEFINES Only</option>
            </select>

          </div>

          <button onClick={() => setZoom(z => Math.min(z + 0.15, 1.6))} className="btn-primary" style={{ padding: '0.45rem 0.75rem', fontSize: '0.85rem' }}>
            <ZoomIn size={16} /> Zoom In
          </button>
          <button onClick={() => setZoom(z => Math.max(z - 0.15, 0.6))} className="btn-primary" style={{ padding: '0.45rem 0.75rem', fontSize: '0.85rem', background: 'rgba(255, 255, 255, 0.08)', boxShadow: 'none' }}>
            <ZoomOut size={16} />
          </button>
          <button onClick={() => setZoom(1)} className="btn-primary" style={{ padding: '0.45rem 0.75rem', fontSize: '0.85rem', background: 'rgba(255, 255, 255, 0.08)', boxShadow: 'none' }}>
            <RotateCcw size={16} />
          </button>
        </div>
      </div>

      {/* Main Visualizer Area */}
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 340px', gap: '1.25rem', alignItems: 'start' }}>
        {/* Interactive Graph Display */}
        <div className="graph-canvas" style={{ transform: `scale(${zoom})`, transformOrigin: 'top left', transition: 'transform 0.2s ease', minHeight: '520px' }}>
          <div style={{ fontSize: '0.8rem', color: 'var(--text-dim)', marginBottom: '0.5rem' }}>
            Interactive Relationship Visualizer (Click a node to inspect incoming and outgoing edge connections)
          </div>

          <div style={{ display: 'flex', flexWrap: 'wrap', gap: '1rem', padding: '1rem' }}>
            {nodes.map((node) => {
              const isSelected = activeNode && activeNode.id === node.id;
              const nType = node.node_type || node.type || 'FILE';
              const color = getNodeColor(nType);

              return (
                <div
                  key={node.id}
                  onClick={() => setSelectedNode(node)}
                  className="node-chip"
                  style={{
                    borderColor: isSelected ? color : 'var(--border-color)',
                    background: isSelected ? 'rgba(99, 102, 241, 0.25)' : 'rgba(15, 23, 42, 0.7)',
                    boxShadow: isSelected ? `0 0 16px ${color}` : 'none',
                    cursor: 'pointer',
                    transition: 'all 0.2s ease'
                  }}
                >
                  <div style={{ width: '10px', height: '10px', borderRadius: '50%', backgroundColor: color }}></div>
                  <span style={{ fontWeight: 600, color: 'white' }}>{node.name}</span>
                  <span style={{ fontSize: '0.75rem', color: 'var(--text-dim)' }}>({nType})</span>
                </div>
              );
            })}
          </div>

          {/* Relationship Edge List Visualizer */}
          <div style={{ marginTop: 'auto', paddingTop: '1.5rem', borderTop: '1px solid var(--border-color)' }}>
            <h4 style={{ fontSize: '0.9rem', fontWeight: 600, color: 'var(--text-muted)', marginBottom: '0.75rem' }}>
              Active Edge Relationships ({filteredEdges.length})
            </h4>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem', maxHeight: '200px', overflowY: 'auto' }}>
              {filteredEdges.slice(0, 15).map((edge, idx) => (
                <div key={idx} style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', fontSize: '0.85rem', fontFamily: 'var(--font-mono)', padding: '0.4rem 0.75rem', background: 'rgba(15, 23, 42, 0.4)', borderRadius: '6px' }}>
                  <span style={{ color: 'var(--text-main)', fontWeight: 600 }}>{getNodeName(edge.source)}</span>
                  <span style={{ color: 'var(--cyan)', fontSize: '0.75rem', fontWeight: 700 }}>
                    ─── [{edge.relationship_type || edge.type} (w={edge.weight || 1.0})] ───►
                  </span>
                  <span style={{ color: 'var(--emerald)', fontWeight: 600 }}>{getNodeName(edge.target)}</span>
                </div>
              ))}
            </div>
          </div>
        </div>

        {/* Selected Node Details Inspector */}
        {activeNode && (
          <div className="glass-card" style={{ padding: '1.25rem' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '0.75rem' }}>
              <GitCommit size={20} style={{ color: getNodeColor(activeNode.node_type || activeNode.type) }} />
              <h3 style={{ fontSize: '1.1rem', fontWeight: 700, color: 'var(--text-bright)', fontFamily: 'var(--font-mono)' }}>
                {activeNode.name}
              </h3>
            </div>

            <div style={{ fontSize: '0.8rem', fontFamily: 'var(--font-mono)', color: 'var(--text-muted)', marginBottom: '1rem', wordBreak: 'break-all' }}>
              ID: {activeNode.id}
            </div>

            <div style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem' }}>
              <div style={{ padding: '0.65rem', background: 'rgba(15, 23, 42, 0.6)', borderRadius: '8px', border: '1px solid var(--border-color)' }}>
                <div style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>Node Type</div>
                <div style={{ fontWeight: 700, color: 'var(--cyan)', fontSize: '0.9rem' }}>{activeNode.node_type || activeNode.type || 'FILE'}</div>
              </div>

              <div style={{ padding: '0.65rem', background: 'rgba(15, 23, 42, 0.6)', borderRadius: '8px', border: '1px solid var(--border-color)' }}>
                <div style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>Relative Path</div>
                <div style={{ fontWeight: 600, fontFamily: 'var(--font-mono)', fontSize: '0.85rem' }}>{activeNode.relative_path || activeNode.name}</div>
              </div>

              {/* Outgoing Edges from this node */}
              <div style={{ marginTop: '0.5rem' }}>
                <div style={{ fontSize: '0.85rem', fontWeight: 700, color: 'var(--text-main)', marginBottom: '0.5rem' }}>
                  Outgoing Connections ({outgoingConnections.length})
                </div>
                <div style={{ display: 'flex', flexDirection: 'column', gap: '0.35rem', maxHeight: '180px', overflowY: 'auto' }}>
                  {outgoingConnections.map((e, idx) => (
                    <div key={idx} style={{ fontSize: '0.8rem', fontFamily: 'var(--font-mono)', color: 'var(--text-muted)', padding: '0.35rem 0.5rem', background: 'rgba(217, 107, 82, 0.12)', borderRadius: '4px' }}>
                      → {e.relationship_type || e.type}: <span style={{ color: 'var(--text-bright)', fontWeight: 600 }}>{getNodeName(e.target)}</span>
                    </div>
                  ))}
                </div>
              </div>

            </div>
          </div>
        )}
      </div>
    </div>
  );
}
