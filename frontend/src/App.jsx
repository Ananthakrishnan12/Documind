import React, { useEffect, useRef, useState } from 'react';
import {
  Bot,
  UploadCloud,
  FileText,
  X,
  RefreshCw,
  AlertTriangle,
  Loader2,
} from 'lucide-react';
import {
  fetchHealth,
  fetchDocumentById,
  fetchBatchStatus,
  processSingleDocument,
  processBatchDocuments,
} from './api';
import BatchTracker from './components/BatchTracker';
import InvoiceInspector from './components/InvoiceInspector';

const MAX_BATCH_SIZE = 50;

export default function App() {
  const [health, setHealth] = useState({ status: 'checking', redis: 'unknown' });
  const [selectedFiles, setSelectedFiles] = useState([]);
  const [dragging, setDragging] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState('');

  const [activeBatchId, setActiveBatchId] = useState(null);
  const [batchStatus, setBatchStatus] = useState(null);
  const [checkingHealth, setCheckingHealth] = useState(false);
  const [inspectedDoc, setInspectedDoc] = useState(null);

  const fileInputRef = useRef(null);

  const loadHealth = async () => {
    setCheckingHealth(true);
    try {
      const h = await fetchHealth();
      setHealth(h);
    } catch {
      setHealth({ status: 'offline', redis: 'disconnected' });
    } finally {
      setCheckingHealth(false);
    }
  };

  useEffect(() => {
    loadHealth();
  }, []);

  // Poll Redis batch status every 2 seconds while Celery processes tasks
  useEffect(() => {
    if (!activeBatchId) return;

    let cancelled = false;
    const poll = async () => {
      try {
        const data = await fetchBatchStatus(activeBatchId);
        if (cancelled) return;
        setBatchStatus(data);

        if (data.status === 'completed') {
          clearInterval(timer);
        }
      } catch (err) {
        if (!cancelled) setError(err.message);
      }
    };

    poll();
    const timer = setInterval(poll, 2000);
    return () => {
      cancelled = true;
      clearInterval(timer);
    };
  }, [activeBatchId]);

  const handleFilesAdded = (fileList) => {
    setError('');
    const incoming = Array.from(fileList || []);
    const combined = [...selectedFiles, ...incoming].slice(0, MAX_BATCH_SIZE);
    if (selectedFiles.length + incoming.length > MAX_BATCH_SIZE) {
      setError(`Maximum ${MAX_BATCH_SIZE} files allowed per batch.`);
    }
    setSelectedFiles(combined);
  };

  const removeFile = (index) => {
    setSelectedFiles((prev) => prev.filter((_, idx) => idx !== index));
  };

  const handleUpload = async (mode) => {
    if (selectedFiles.length === 0) return;
    setError('');
    setUploading(true);

    try {
      if (mode === 'single' && selectedFiles.length === 1) {
        const result = await processSingleDocument(selectedFiles[0]);
        setSelectedFiles([]);
        setInspectedDoc(result);
      } else {
        const batchRes = await processBatchDocuments(selectedFiles);
        setSelectedFiles([]);
        setActiveBatchId(batchRes.batch_id);
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setUploading(false);
    }
  };

  const handleInspect = async (documentId) => {
    setError('');
    try {
      const fullDoc = await fetchDocumentById(documentId);
      setInspectedDoc(fullDoc);
    } catch (err) {
      setError(err.message);
    }
  };

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="brand">
          <div className="brand-icon">
            <Bot size={24} />
          </div>
          <div>
            <h1>DocuMind AI</h1>
            <p>LangGraph OCR &amp; Invoice Extraction · FastAPI + Celery + Redis + MongoDB</p>
          </div>
        </div>

        <div className="health-group">
          <span className={`pill ${health.status === 'ok' ? 'ok' : 'bad'}`}>
            <span className="dot" /> API: {health.status}
          </span>
          <span className={`pill ${health.redis === 'connected' ? 'ok' : 'bad'}`}>
            <span className="dot" /> Redis: {health.redis}
          </span>
          <button className="btn btn-secondary btn-sm" onClick={loadHealth}>
            <RefreshCw size={14} className={checkingHealth ? 'spin' : ''} /> Refresh
          </button>
        </div>
      </header>

      <main className="main-grid">
        <section className="card">
          <div className="card-header">
            <div>
              <h2 className="card-title">
                <UploadCloud size={18} />
                Upload Invoices (Single or 50-File Celery Batch)
              </h2>
              <p className="card-subtitle">
                Supports PDF, PNG, and JPEG · Rate limited via Redis (30/min single, 5/min batch)
              </p>
            </div>
            <span className="pill">{selectedFiles.length} / {MAX_BATCH_SIZE} selected</span>
          </div>

          <div
            className={`dropzone ${dragging ? 'dragging' : ''}`}
            onClick={() => fileInputRef.current?.click()}
            onDragOver={(e) => {
              e.preventDefault();
              setDragging(true);
            }}
            onDragLeave={() => setDragging(false)}
            onDrop={(e) => {
              e.preventDefault();
              setDragging(false);
              handleFilesAdded(e.dataTransfer.files);
            }}
          >
            <UploadCloud size={34} className="dropzone-icon" />
            <h3>Drag &amp; drop up to 50 invoices here, or click to browse</h3>
            <p>PyMuPDF + Tesseract OCR &rarr; LangGraph Extraction &amp; Validation &rarr; MongoDB + Redis</p>
            <input
              ref={fileInputRef}
              type="file"
              multiple
              accept=".pdf,.png,.jpg,.jpeg"
              style={{ display: 'none' }}
              onChange={(e) => {
                handleFilesAdded(e.target.files);
                e.target.value = '';
              }}
            />
          </div>

          {selectedFiles.length > 0 && (
            <>
              <div className="file-list">
                {selectedFiles.map((file, idx) => (
                  <span key={`${file.name}-${idx}`} className="file-chip">
                    <FileText size={13} />
                    {file.name}
                    <button onClick={() => removeFile(idx)} title="Remove">
                      <X size={13} />
                    </button>
                  </span>
                ))}
              </div>

              <div className="upload-actions">
                <button
                  className="btn btn-secondary btn-sm"
                  onClick={() => setSelectedFiles([])}
                  disabled={uploading}
                >
                  Clear All
                </button>
                <div className="btn-row">
                  {selectedFiles.length === 1 && (
                    <button
                      className="btn btn-secondary"
                      onClick={() => handleUpload('single')}
                      disabled={uploading}
                    >
                      {uploading ? <Loader2 size={16} className="spin" /> : null}
                      Process Immediately (Sync)
                    </button>
                  )}
                  <button
                    className="btn btn-primary"
                    onClick={() => handleUpload('batch')}
                    disabled={uploading}
                  >
                    {uploading ? <Loader2 size={16} className="spin" /> : null}
                    Queue {selectedFiles.length} {selectedFiles.length === 1 ? 'Invoice' : 'Invoices'} via Celery
                  </button>
                </div>
              </div>
            </>
          )}

          {error && (
            <div className="alert error">
              <AlertTriangle size={16} />
              {error}
            </div>
          )}
        </section>

        <BatchTracker batchStatus={batchStatus} onInspect={handleInspect} />
      </main>

      <InvoiceInspector document={inspectedDoc} onClose={() => setInspectedDoc(null)} />
    </div>
  );
}
