import React from 'react';
import { X, AlertTriangle, CheckCircle2, FileText } from 'lucide-react';
import { getDocumentSourceUrl } from '../api';

export default function InvoiceInspector({ document, onClose }) {
  if (!document) return null;

  const data = document.extracted_data || {};
  const issues = document.validation_issues || [];
  const sourceUrl = getDocumentSourceUrl(document.document_id);
  const isPdf = (document.original_filename || '').toLowerCase().endsWith('.pdf');

  const fields = [
    ['Document Type', data.document_type],
    ['Invoice Number', data.invoice_number],
    ['Vendor Name', data.vendor_name],
    ['Customer Name', data.customer_name],
    ['Invoice Date', data.invoice_date],
    ['Due Date', data.due_date],
    ['Currency', data.currency],
    ['Subtotal', data.subtotal],
    ['Tax Amount', data.tax_amount],
    ['Total Amount', data.total_amount],
    ['PO Number', data.purchase_order_number],
    ['Payment Terms', data.payment_terms],
  ];

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal-panel" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <div>
            <h2 className="card-title">
              <FileText size={18} />
              {document.original_filename}
            </h2>
            <p className="card-subtitle mono">
              ID: {document.document_id} · Method: {document.extraction_method || 'N/A'}
            </p>
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
            <span className={`status-badge status-${document.status}`}>
              {(document.status || '').replaceAll('_', ' ')}
            </span>
            <button className="btn btn-secondary btn-sm" onClick={onClose}>
              <X size={16} />
            </button>
          </div>
        </div>

        <div className="modal-body">
          <div className="preview-pane">
            {isPdf ? (
              <iframe src={sourceUrl} title={document.original_filename} />
            ) : (
              <img src={sourceUrl} alt={document.original_filename} />
            )}
          </div>

          <div className="details-pane">
            <h3 style={{ fontSize: '0.92rem', marginBottom: 12 }}>Extracted Fields</h3>
            <div className="field-grid">
              {fields.map(([label, value]) => (
                <div key={label} className="field-box">
                  <label>{label}</label>
                  <span>{value ?? '—'}</span>
                </div>
              ))}
            </div>

            {data.notes && (
              <div className="field-box" style={{ marginBottom: 18 }}>
                <label>Agent Notes</label>
                <span>{data.notes}</span>
              </div>
            )}

            <h3 style={{ fontSize: '0.92rem', marginBottom: 10 }}>Validation Checks</h3>
            {issues.length === 0 ? (
              <div
                className="issue-item"
                style={{
                  background: 'rgba(16, 185, 129, 0.1)',
                  borderColor: 'rgba(16, 185, 129, 0.3)',
                  color: '#6ee7b7',
                  display: 'flex',
                  alignItems: 'center',
                  gap: 8,
                }}
              >
                <CheckCircle2 size={16} /> All validation checks passed.
              </div>
            ) : (
              <div className="issues-list">
                {issues.map((issue, idx) => (
                  <div key={idx} className="issue-item">
                    <AlertTriangle size={14} style={{ marginRight: 6, verticalAlign: 'middle' }} />
                    <strong>{issue.field}:</strong> {issue.message}
                  </div>
                ))}
              </div>
            )}

            <h3 style={{ fontSize: '0.92rem', marginBottom: 8 }}>Raw OCR Text</h3>
            <pre className="raw-text-box mono">
              {document.raw_text || 'No raw text available.'}
            </pre>
          </div>
        </div>
      </div>
    </div>
  );
}
