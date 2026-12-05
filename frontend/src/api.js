const API_BASE = import.meta.env.VITE_API_BASE_URL || '';

async function handleResponse(res) {
  if (res.status === 429) {
    throw new Error('Rate limit exceeded. Please wait a moment and try again.');
  }
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(data.detail || `Request failed (${res.status})`);
  }
  return data;
}

export async function fetchHealth() {
  const res = await fetch(`${API_BASE}/health`);
  return handleResponse(res);
}

export async function processSingleDocument(file) {
  const formData = new FormData();
  formData.append('file', file);
  const res = await fetch(`${API_BASE}/api/documents/process`, {
    method: 'POST',
    body: formData,
  });
  return handleResponse(res);
}

export async function processBatchDocuments(files) {
  const formData = new FormData();
  files.forEach((file) => formData.append('files', file));
  const res = await fetch(`${API_BASE}/api/documents/batch`, {
    method: 'POST',
    body: formData,
  });
  return handleResponse(res);
}

export async function fetchBatchStatus(batchId) {
  const res = await fetch(`${API_BASE}/api/documents/batch/${batchId}/status`);
  return handleResponse(res);
}

export async function fetchDocuments() {
  const res = await fetch(`${API_BASE}/api/documents`);
  return handleResponse(res);
}

export async function fetchDocumentById(documentId) {
  const res = await fetch(`${API_BASE}/api/documents/${documentId}`);
  return handleResponse(res);
}

export function getDocumentSourceUrl(documentId) {
  return `${API_BASE}/api/documents/${documentId}/source`;
}
