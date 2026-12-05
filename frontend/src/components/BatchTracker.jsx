import React from 'react';
import { Layers, Loader2, CheckCircle2, Eye } from 'lucide-react';

export default function BatchTracker({ batchStatus, onInspect }) {
  if (!batchStatus) return null;

  const { batch_id, status, total = 0, summary = {}, documents = [] } = batchStatus;
  const doneCount =
    (summary.ready_for_approval || 0) +
    (summary.needs_review || 0) +
    (summary.failed || 0);
  const progress = total > 0 ? Math.round((doneCount / total) * 100) : 0;

  return (
    <section className="card">
      <div className="card-header">
        <div>
          <h2 className="card-title">
            <Layers size={18} />
            Live Celery Batch Tracker
          </h2>
          <p className="card-subtitle mono">Batch ID: {batch_id}</p>
        </div>
        <span className={`status-badge status-${status}`}>
          {status === 'processing' ? (
            <Loader2 size={13} className="spin" />
          ) : (
            <CheckCircle2 size={13} />
          )}
          {status} ({doneCount}/{total})
        </span>
      </div>

      <div className="progress-track">
        <div className="progress-fill" style={{ width: `${progress}%` }} />
      </div>

      <div className="summary-badges">
        {Object.entries(summary).map(([key, count]) => (
          <span key={key} className={`status-badge status-${key}`}>
            {key.replaceAll('_', ' ')}: {count}
          </span>
        ))}
      </div>

      <div className="batch-doc-grid">
        {documents.map((doc) => {
          const canInspect =
            doc.status === 'ready_for_approval' || doc.status === 'needs_review';
          return (
            <div key={doc.document_id} className="batch-doc-item" title={doc.message}>
              <span className="batch-doc-name">{doc.filename}</span>
              <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                <span className={`status-badge status-${doc.status}`}>
                  {doc.status.replaceAll('_', ' ')}
                </span>
                {canInspect && (
                  <button
                    className="btn btn-secondary btn-sm"
                    onClick={() => onInspect(doc.document_id)}
                    title="Inspect extracted data"
                  >
                    <Eye size={13} />
                  </button>
                )}
              </div>
            </div>
          );
        })}
      </div>
    </section>
  );
}
