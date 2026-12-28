
const API_BASE_URL = 'http://127.0.0.1:8001'

export async function getDocuments() {
  const response = await fetch(`${API_BASE_URL}/documents`)
  if (!response.ok) throw new Error(`Failed to fetch documents: ${response.status}`)
  return response.json()
}

export async function getHealth() {
  const response = await fetch(`${API_BASE_URL}/health`)
  if (!response.ok) throw new Error(`Backend health check failed: ${response.status}`)
  return response.json()
}

export async function uploadDocuments(files) {
  const formData = new FormData()
  files.forEach((file) => formData.append('files', file))

  const response = await fetch(`${API_BASE_URL}/documents/upload`, {
    method: 'POST',
    body: formData,
  })

  const result = await response.json()
  if (!response.ok) throw new Error(result.detail || 'Document upload failed.')
  return result
}

export async function processDocument(documentId) {
  const response = await fetch(`${API_BASE_URL}/documents/${documentId}/process`, {
    method: 'POST',
  })

  const result = await response.json()
  if (!response.ok) throw new Error(result.detail || 'Document processing failed.')
  return result
}

export async function getDocumentResult(documentId) {
  const response = await fetch(`${API_BASE_URL}/documents/${documentId}/result`)
  const result = await response.json()

  if (!response.ok) {
    throw new Error(result.detail || 'Unable to retrieve document result.')
  }

  return result
}

export async function retryDocument(documentId) {
  const response = await fetch(`${API_BASE_URL}/documents/${documentId}/retry`, {
    method: 'POST',
  })

  const result = await response.json()
  if (!response.ok) throw new Error(result.detail || 'Document retry failed.')
  return result
}

export async function correctInvoice(documentId, correction) {
  const response = await fetch(`${API_BASE_URL}/invoices/${documentId}/correct`, {
    method: 'PATCH',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(correction),
  })

  const result = await response.json()

  if (!response.ok) {
    throw new Error(result.detail || 'Invoice correction failed.')
  }

  return result
}

export async function searchInvoices(query, limit = 20) {
  const params = new URLSearchParams({
    query: query.trim(),
    limit: String(limit),
  })

  const response = await fetch(
    `${API_BASE_URL}/invoices/search?${params.toString()}`
  )

  const result = await response.json()

  if (!response.ok) {
    throw new Error(result.detail || 'Invoice search failed.')
  }

  return result
}

export async function saveReviewDecision(documentId, decision, reviewer = 'Administrator', notes = '') {
  const response = await fetch(
    `${API_BASE_URL}/invoices/${documentId}/review`,
    {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        decision,
        reviewer,
        notes,
      }),
    }
  )

  const result = await response.json()

  if (!response.ok) {
    throw new Error(result.detail || 'Unable to save review decision.')
  }

  return result
}

export async function getReviewHistory() {
  const response = await fetch(`${API_BASE_URL}/invoice-reviews`)
  const result = await response.json()

  if (!response.ok) {
    throw new Error(result.detail || 'Unable to retrieve review history.')
  }

  return result
}

export async function semanticSearchInvoices(query, limit = 10) {
  const params = new URLSearchParams({ query: query.trim(), limit: String(limit) })
  const response = await fetch(`${API_BASE_URL}/invoices/search/semantic?${params.toString()}`)
  const result = await response.json()
  if (!response.ok) throw new Error(result.detail || 'Semantic search is unavailable. Start the local Ollama embedding model.')
  return result
}
