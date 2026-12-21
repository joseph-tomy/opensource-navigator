import React, { useState } from 'react';
import { 
  FileCode, 
  FolderOpen, 
  Code2, 
  Boxes, 
  Import
} from 'lucide-react';

export default function FileExplorerView({ report }) {
  const files = report?.ir?.files || [];
  const [selectedFile, setSelectedFile] = useState(files[0] || null);

  if (!files || files.length === 0) {
    return (
      <div className="glass-card" style={{ textAlign: 'center', padding: '3rem 1.5rem' }}>
        <FileCode size={48} style={{ color: 'var(--text-dim)', marginBottom: '1rem' }} />
        <h3 style={{ fontSize: '1.1rem', fontWeight: 600 }}>No Parsed Files Available</h3>
        <p style={{ fontSize: '0.85rem', color: 'var(--text-muted)', marginTop: '0.5rem' }}>
          Run "Analyze Repository" in the Overview tab first to populate the File Explorer.
        </p>
      </div>
    );
  }

  const activeFile = selectedFile || files[0];

  // Helper for language badge class
  const getBadgeClass = (lang) => {
    switch ((lang || '').toLowerCase()) {
      case 'python': return 'badge-py';
      case 'javascript': return 'badge-js';
      case 'typescript': return 'badge-ts';
      case 'java': return 'badge-java';
      case 'go': return 'badge-go';
      case 'php': return 'badge-php';
      case 'ruby': return 'badge-rb';
      default: return 'badge-py';
    }
  };

  return (
    <div style={{ display: 'grid', gridTemplateColumns: '320px 1fr', gap: '1.5rem', alignItems: 'start' }}>
      {/* Left Column: Interactive File Tree */}
      <div className="glass-card" style={{ padding: '1.25rem', maxHeight: '720px', overflowY: 'auto' }}>
        <h3 style={{ fontSize: '1rem', fontWeight: 700, marginBottom: '1rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
          <FolderOpen size={18} style={{ color: 'var(--cyan)' }} /> Repository Tree ({files.length} Files)
        </h3>

        <div style={{ display: 'flex', flexDirection: 'column', gap: '0.35rem' }}>
          {files.map((file) => {
            const isSelected = activeFile && activeFile.id === file.id;
            return (
              <button
                key={file.id}
                onClick={() => setSelectedFile(file)}
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: '0.65rem',
                  padding: '0.65rem 0.85rem',
                  borderRadius: '8px',
                  border: isSelected ? '1px solid var(--primary)' : '1px solid transparent',
                  background: isSelected ? 'rgba(61, 139, 103, 0.14)' : 'transparent',
                  color: isSelected ? 'var(--primary-deep)' : 'var(--text-muted)',
                  fontWeight: isSelected ? 700 : 500,
                  cursor: 'pointer',
                  textAlign: 'left',
                  fontSize: '0.85rem',
                  fontFamily: 'var(--font-mono)',
                  transition: 'all 0.15s ease'
                }}
              >
                <FileCode size={16} style={{ color: isSelected ? 'var(--primary)' : 'var(--text-dim)', flexShrink: 0 }} />
                <span style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                  {file.relative_path}
                </span>
              </button>
            );
          })}
        </div>
      </div>

      {/* Right Column: File Inspector Panel */}
      {activeFile && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '1.25rem' }}>
          {/* Header Badge & Path */}
          <div className="glass-card" style={{ padding: '1.5rem' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.75rem' }}>
              <span className={`badge ${getBadgeClass(activeFile.language)}`}>
                {activeFile.language} ({activeFile.extension})
              </span>
              <span style={{ fontSize: '0.85rem', color: 'var(--text-muted)', fontFamily: 'var(--font-mono)' }}>
                {activeFile.metadata?.lines_of_code || 0} Lines of Code
              </span>
            </div>

            <h2 style={{ fontSize: '1.35rem', fontWeight: 800, color: 'var(--text-bright)', fontFamily: 'var(--font-mono)' }}>
              {activeFile.name}
            </h2>
            <p style={{ fontSize: '0.85rem', color: 'var(--text-muted)', fontFamily: 'var(--font-mono)', marginTop: '0.25rem' }}>
              {activeFile.relative_path}
            </p>
          </div>

          {/* Detailed Specifications Grid */}
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))', gap: '1.25rem' }}>
            {/* Classes & Interfaces */}
            <div className="glass-card">
              <h4 style={{ fontSize: '0.95rem', fontWeight: 700, marginBottom: '0.85rem', display: 'flex', alignItems: 'center', gap: '0.5rem', color: 'var(--cyan)' }}>
                <Boxes size={18} /> Declared Classes & Interfaces ({(activeFile.classes?.length || 0) + (activeFile.interfaces?.length || 0)})
              </h4>
              {(!activeFile.classes?.length && !activeFile.interfaces?.length) ? (
                <p style={{ fontSize: '0.85rem', color: 'var(--text-dim)' }}>No classes or interfaces declared in this file.</p>
              ) : (
                <div style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem' }}>
                  {(activeFile.classes || []).map((cls) => (
                    <div key={cls.id} style={{ padding: '0.75rem', background: 'var(--surface-elevated)', borderRadius: '8px', border: '1px solid var(--border-color)' }}>
                      <div style={{ fontWeight: 700, fontFamily: 'var(--font-mono)', fontSize: '0.9rem', color: 'var(--text-bright)' }}>
                        class {cls.name}
                      </div>
                      {cls.methods && cls.methods.length > 0 && (
                        <div style={{ marginTop: '0.5rem', display: 'flex', flexDirection: 'column', gap: '0.35rem', paddingLeft: '0.6rem', borderLeft: '2px solid var(--primary)' }}>
                          {cls.methods.map((m) => (
                            <div key={m.id} style={{ fontSize: '0.8rem', fontFamily: 'var(--font-mono)', color: 'var(--text-muted)' }}>
                              def {m.name}()
                            </div>
                          ))}
                        </div>
                      )}
                    </div>
                  ))}
                  {(activeFile.interfaces || []).map((iface) => (
                    <div key={iface.id} style={{ padding: '0.75rem', background: 'var(--surface-elevated)', borderRadius: '8px', border: '1px solid var(--border-color)' }}>
                      <div style={{ fontWeight: 700, fontFamily: 'var(--font-mono)', fontSize: '0.9rem', color: 'var(--cyan)' }}>
                        interface {iface.name}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>

            {/* Standalone Functions */}
            <div className="glass-card">
              <h4 style={{ fontSize: '0.95rem', fontWeight: 700, marginBottom: '0.85rem', display: 'flex', alignItems: 'center', gap: '0.5rem', color: 'var(--purple)' }}>
                <Code2 size={18} /> Standalone Functions ({activeFile.functions?.length || 0})
              </h4>
              {(!activeFile.functions || activeFile.functions.length === 0) ? (
                <p style={{ fontSize: '0.85rem', color: 'var(--text-dim)' }}>No standalone functions declared.</p>
              ) : (
                <div style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
                  {activeFile.functions.map((fn) => (
                    <div key={fn.id} style={{ padding: '0.65rem', background: 'var(--surface-elevated)', borderRadius: '8px', border: '1px solid var(--border-color)', fontFamily: 'var(--font-mono)', fontSize: '0.85rem', color: 'var(--text-main)' }}>
                      def <span style={{ fontWeight: 700, color: 'var(--purple)' }}>{fn.name}</span>()
                    </div>
                  ))}
                </div>
              )}
            </div>

            {/* Imports */}
            <div className="glass-card">
              <h4 style={{ fontSize: '0.95rem', fontWeight: 700, marginBottom: '0.85rem', display: 'flex', alignItems: 'center', gap: '0.5rem', color: 'var(--emerald)' }}>
                <Import size={18} /> Imports ({activeFile.imports?.length || 0})
              </h4>
              {(!activeFile.imports || activeFile.imports.length === 0) ? (
                <p style={{ fontSize: '0.85rem', color: 'var(--text-dim)' }}>No external or local imports.</p>
              ) : (
                <div style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
                  {activeFile.imports.map((imp, idx) => (
                    <div key={idx} style={{ padding: '0.5rem 0.75rem', background: 'rgba(61, 139, 103, 0.09)', borderRadius: '6px', border: '1px solid rgba(61, 139, 103, 0.25)', fontFamily: 'var(--font-mono)', fontSize: '0.8rem', color: 'var(--primary-deep)' }}>
                      import {imp.module}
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
