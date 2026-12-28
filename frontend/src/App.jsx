
import { useCallback, useEffect, useState } from 'react'
import {
  getDocuments,
  getHealth,
  uploadDocuments,
  processDocument,
  getDocumentResult,
  retryDocument,
  correctInvoice,
  searchInvoices,
  semanticSearchInvoices,
  saveReviewDecision,
  getReviewHistory,
} from './services/api'

function App() {
  const [documents, setDocuments] = useState([])
  const [dashboardStats, setDashboardStats] = useState({
    processing: {},
    validation: {},
  })
  const [backendStatus, setBackendStatus] = useState('checking')
  const [loading, setLoading] = useState(true)
  const [uploading, setUploading] = useState(false)
  const [uploadMessage, setUploadMessage] = useState('')
  const [uploadError, setUploadError] = useState('')
  const [error, setError] = useState('')
  const [selectedFiles, setSelectedFiles] = useState([])

  const [processingIds, setProcessingIds] = useState([])
  const [actionMessage, setActionMessage] = useState('')
  const [actionError, setActionError] = useState('')
  const [selectedResult, setSelectedResult] = useState(null)
  const [resultLoading, setResultLoading] = useState(false)
  const [editingInvoice, setEditingInvoice] = useState(false)
  const [savingCorrection, setSavingCorrection] = useState(false)
  const [correctionMessage, setCorrectionMessage] = useState('')
  const [correctionError, setCorrectionError] = useState('')
  const [correctionForm, setCorrectionForm] = useState({})
  const [activePage, setActivePage] = useState('dashboard')
  const [searchQuery, setSearchQuery] = useState('')
  const [searchResults, setSearchResults] = useState([])
  const [searchLoading, setSearchLoading] = useState(false)
  const [searchError, setSearchError] = useState('')
  const [searchPerformed, setSearchPerformed] = useState(false)
  const [searchMode, setSearchMode] = useState('keyword')
    // Manual invoice review states.
    const [reviewHistory, setReviewHistory] = useState([])
    const [reviewLoading, setReviewLoading] = useState(false)
    const [savingReview, setSavingReview] = useState(false)
    const [reviewError, setReviewError] = useState('')
    const [reviewMessage, setReviewMessage] = useState('')
  // Load dashboard data.
  const loadDashboard = useCallback(async () => {
    try {
      setError('')

      const [health, documentData] = await Promise.all([
        getHealth(),
        getDocuments(),
      ])

      setBackendStatus(health.status)
      setDocuments(documentData.documents || [])
      setDashboardStats({
        processing: documentData.processing_stats || {},
        validation: documentData.validation_stats || {},
      })
    } catch (err) {
      console.error('Dashboard loading error:', err)
      setBackendStatus('offline')
      setError(err.message || 'Unable to load dashboard data.')
    }
  }, [])

  // Initial dashboard loading.
  useEffect(() => {
    let cancelled = false

    async function initializeDashboard() {
      try {
        const [health, documentData] = await Promise.all([
          getHealth(),
          getDocuments(),
        ])

        if (!cancelled) {
          setBackendStatus(health.status)
          setDocuments(documentData.documents || [])
          setDashboardStats({
            processing: documentData.processing_stats || {},
            validation: documentData.validation_stats || {},
          })
        }
      } catch (err) {
        if (!cancelled) {
          console.error('Dashboard loading error:', err)
          setBackendStatus('offline')
          setError(err.message || 'Unable to load dashboard data.')
        }
      } finally {
        if (!cancelled) {
          setLoading(false)
        }
      }
    }

    initializeDashboard()

    return () => {
      cancelled = true
    }
  }, [])

  // Automatically refresh while background processing is active.
  useEffect(() => {
    const hasProcessingDocuments = documents.some(
      (doc) => doc.status === 'processing'
    )

    if (!hasProcessingDocuments) {
      return undefined
    }

    const intervalId = setInterval(() => {
      loadDashboard()
    }, 3000)

    return () => clearInterval(intervalId)
  }, [documents, loadDashboard])

  // Dashboard statistics supplied by the backend.
  const totalDocuments =
    dashboardStats.processing.total ?? documents.length

  const processedDocuments =
    dashboardStats.processing.processed ?? 0

  // Both review-required and validation-failed invoices need attention.
  const reviewDocuments =
    (dashboardStats.validation.review_required ?? 0) +
    (dashboardStats.validation.failed ?? 0)

  // This counts document-processing failures only.
  const failedDocuments =
    dashboardStats.processing.processing_failed ?? 0

  // Format upload date.
  function formatDate(date) {
    if (!date) return '—'

    const parsedDate = new Date(date)

    if (Number.isNaN(parsedDate.getTime())) return date

    return parsedDate.toLocaleDateString('en-GB', {
      day: '2-digit',
      month: 'short',
      year: 'numeric',
    })
  }

  // Handle file selection.
  function handleFileSelection(event) {
    const files = Array.from(event.target.files || [])

    setSelectedFiles(files)
    setUploadMessage('')
    setUploadError('')
  }

  // Upload documents.
  async function handleUpload() {
    if (selectedFiles.length === 0) {
      setUploadError('Please select at least one document.')
      return
    }

    try {
      setUploading(true)
      setUploadMessage('')
      setUploadError('')

      const result = await uploadDocuments(selectedFiles)

      setUploadMessage(
        `${result.total_uploaded} document(s) uploaded successfully.`
      )

      setSelectedFiles([])

      const fileInput = document.getElementById('document-file-input')

      if (fileInput) {
        fileInput.value = ''
      }

      await loadDashboard()
    } catch (err) {
      console.error('Upload error:', err)
      setUploadError(err.message || 'Document upload failed.')
    } finally {
      setUploading(false)
    }
  }

  // Process a new document or retry a failed document.
  async function handleProcess(documentId, isRetry = false) {
    try {
      setProcessingIds((previous) => [...previous, documentId])
      setActionMessage('')
      setActionError('')
      setSelectedResult(null)

      const result = isRetry
        ? await retryDocument(documentId)
        : await processDocument(documentId)

      setActionMessage(
        result.message || 'Document processing started successfully.'
      )

      await loadDashboard()
    } catch (err) {
      console.error('Processing error:', err)
      setActionError(err.message || 'Document processing failed.')
    } finally {
      setProcessingIds((previous) =>
        previous.filter((id) => id !== documentId)
      )
    }
  }

  // Retrieve saved invoice result.
  async function handleViewResult(documentId) {
    try {
      setResultLoading(true)
      setActionError('')
      setActionMessage('')
      setSelectedResult(null)

      const result = await getDocumentResult(documentId)

      setSelectedResult(result)
      setEditingInvoice(false)
      setCorrectionMessage('')
      setCorrectionError('')
    } catch (err) {
      console.error('Result retrieval error:', err)
      setActionError(
        err.message || 'Unable to retrieve document result.'
      )
    } finally {
      setResultLoading(false)
    }
  }

  function closeResult() {
    setSelectedResult(null)
    setEditingInvoice(false)
    setCorrectionForm({})
    setCorrectionMessage('')
    setCorrectionError('')
  }

  function startInvoiceCorrection() {
    if (!selectedResult?.invoice) return

    const currentInvoice = selectedResult.invoice
    setCorrectionForm({
      invoice_number: currentInvoice.invoice_number || '',
      invoice_date: currentInvoice.invoice_date || '',
      supplier: currentInvoice.supplier || '',
      customer: currentInvoice.customer || '',
      subtotal: currentInvoice.subtotal ?? '',
      tax: currentInvoice.tax ?? '',
      total: currentInvoice.total ?? '',
      currency: currentInvoice.currency || '',
      line_items: (currentInvoice.line_items || []).map((item) => ({
        description: item.description || '',
        quantity: item.quantity ?? '',
        unit_price: item.unit_price ?? '',
      })),
    })
    setCorrectionError('')
    setCorrectionMessage('')
    setEditingInvoice(true)
  }

  function updateCorrectionField(field, value) {
    setCorrectionForm((previous) => ({ ...previous, [field]: value }))
  }

  function updateLineItem(index, field, value) {
    setCorrectionForm((previous) => ({
      ...previous,
      line_items: previous.line_items.map((item, itemIndex) =>
        itemIndex === index ? { ...item, [field]: value } : item
      ),
    }))
  }

  function addLineItem() {
    setCorrectionForm((previous) => ({
      ...previous,
      line_items: [
        ...(previous.line_items || []),
        { description: '', quantity: '', unit_price: '' },
      ],
    }))
  }

  function removeLineItem(index) {
    setCorrectionForm((previous) => ({
      ...previous,
      line_items: previous.line_items.filter((_, itemIndex) => itemIndex !== index),
    }))
  }

  async function handleSaveCorrection() {
    if (!selectedResult?.document?.document_id) return

    const numericFields = ['subtotal', 'tax', 'total']
    const payload = { ...correctionForm }

    for (const field of numericFields) {
      payload[field] = payload[field] === '' ? null : Number(payload[field])
      if (payload[field] !== null && (!Number.isFinite(payload[field]) || payload[field] < 0)) {
        setCorrectionError(`${field} must be a valid non-negative number.`)
        return
      }
    }

    payload.line_items = (payload.line_items || []).map((item) => ({
      description: item.description || null,
      quantity: item.quantity === '' ? null : Number(item.quantity),
      unit_price: item.unit_price === '' ? null : Number(item.unit_price),
    }))

    for (const [index, item] of payload.line_items.entries()) {
      if ((item.quantity !== null && (!Number.isFinite(item.quantity) || item.quantity < 0)) ||
          (item.unit_price !== null && (!Number.isFinite(item.unit_price) || item.unit_price < 0))) {
        setCorrectionError(`Line item ${index + 1} must have valid non-negative quantity and unit price.`)
        return
      }
    }

    try {
      setSavingCorrection(true)
      setCorrectionError('')
      setCorrectionMessage('')

      await correctInvoice(selectedResult.document.document_id, payload)
      const refreshedResult = await getDocumentResult(selectedResult.document.document_id)
      setSelectedResult(refreshedResult)
      setEditingInvoice(false)
      setCorrectionMessage('Invoice corrections saved and validation completed.')
      await loadDashboard()
    } catch (err) {
      console.error('Invoice correction error:', err)
      setCorrectionError(err.message || 'Unable to save invoice corrections.')
    } finally {
      setSavingCorrection(false)
    }
  }
  
  async function handleReviewDecision(documentId, decision) {
    try {
      setSavingReview(true)
      setReviewError('')
      setReviewMessage('')

      const notes =
        decision === 'confirmed_duplicate'
          ? 'Manually reviewed and confirmed as a duplicate.'
          : 'Manually reviewed and determined not to be a duplicate.'

      const result = await saveReviewDecision(
        documentId,
        decision,
        'Administrator',
        notes
      )

      setReviewMessage(result.message || 'Review decision saved successfully.')

      // Refresh documents so the reviewed invoice leaves the queue.
      await loadDashboard()

      // Refresh the permanent review history.
      const history = await getReviewHistory()
      setReviewHistory(history.reviews || [])

      // Close the invoice result panel if it is the reviewed invoice.
      if (selectedResult?.document?.document_id === documentId) {
        closeResult()
      }
    } catch (err) {
      console.error('Review decision error:', err)
      setReviewError(err.message || 'Unable to save review decision.')
    } finally {
      setSavingReview(false)
    }
  }

  async function handleInvoiceSearch(event) {
    event.preventDefault()
    const query = searchQuery.trim()

    if (!query) {
      setSearchError('Enter an invoice number, supplier, or customer to search.')
      setSearchResults([])
      setSearchPerformed(false)
      return
    }

    try {
      setSearchLoading(true)
      setSearchError('')
      setSearchPerformed(true)
      const result = searchMode === 'semantic'
        ? await semanticSearchInvoices(query, 20)
        : await searchInvoices(query, 20)
      setSearchResults(result.results || [])
    } catch (err) {
      console.error('Invoice search error:', err)
      setSearchError(err.message || 'Invoice search failed.')
      setSearchResults([])
    } finally {
      setSearchLoading(false)
    }
  }

  function openSearchPage() {
    setActivePage('search')
    setSelectedResult(null)
    setSearchError('')
    setSearchResults([])
    setSearchPerformed(false)
  }
  async function loadReviewHistory() {
    try {
      setReviewLoading(true)
      setReviewError('')
  
      const history = await getReviewHistory()
      setReviewHistory(history.reviews || [])
    } catch (err) {
      console.error('Review history error:', err)
      setReviewError(err.message || 'Unable to load review history.')
    } finally {
      setReviewLoading(false)
    }
  }
  function openReviewPage() {
    setActivePage('review')
    setSelectedResult(null)
    setActionError('')
    setActionMessage('')
    setReviewError('')
    setReviewMessage('')
    loadReviewHistory()
  }

  function openDashboardPage() {
    setActivePage('dashboard')
    setSelectedResult(null)
  }

  const invoice = selectedResult?.invoice
  const validation = invoice?.validation
  const duplicateCheck = invoice?.duplicate_check

  return (
    <div className="app-layout">

      {/* Sidebar */}
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-icon">D</div>

          <div>
            <h2>
              DocuMind<span>AI</span>
            </h2>
            <p>Intelligent Documents</p>
          </div>
        </div>

        <div className="sidebar-section">
          <p className="sidebar-label">WORKSPACE</p>

          <a className={`nav-item ${activePage === 'dashboard' ? 'active' : ''}`} href="#dashboard" onClick={(event) => { event.preventDefault(); openDashboardPage() }}>
            <span>▦</span> Dashboard
          </a>

          <a className="nav-item" href="#documents">
            <span>▤</span> All Documents
          </a>

          <a className="nav-item" href="#upload">
            <span>⇧</span> Upload Documents
          </a>

          <a className={`nav-item ${activePage === 'review' ? 'active' : ''}`} href="#review" onClick={(event) => { event.preventDefault(); openReviewPage() }}>
            <span>✓</span> Review & Verify
          </a>

          <a className={`nav-item ${activePage === 'search' ? 'active' : ''}`} href="#search" onClick={(event) => { event.preventDefault(); openSearchPage() }}>
            <span>⌕</span> Search Invoices
          </a>
        </div>

        <div className="sidebar-section">
          <p className="sidebar-label">MANAGEMENT</p>

          <a className="nav-item" href="#reports">
            <span>▥</span> Reports
          </a>

          <a className="nav-item" href="#settings">
            <span>⚙</span> Settings
          </a>
        </div>

        <div className="sidebar-bottom">
          <div className="help-card">
            <div className="help-icon">?</div>

            <strong>Need assistance?</strong>

            <p>Get help with document processing.</p>

            <a href="mailto:support@example.com">
              Contact support →
            </a>
          </div>

          <div className="profile">
            <div className="avatar">PR</div>

            <div>
              <strong>Administrator</strong>
              <p>Workspace Admin</p>
            </div>

            <span className="profile-menu">•••</span>
          </div>
        </div>
      </aside>

      {/* Main Dashboard */}
      <main className="main-content" id="dashboard">

        {/* Header */}
        <header className="topbar">
          <div>
            <p className="breadcrumb">Workspace / {activePage === 'search' ? 'Search Invoices' : activePage === 'review' ? 'Review & Verify' : 'Dashboard'}</p>
            <h1>{activePage === 'search' ? 'Search Invoices' : activePage === 'review' ? 'Review & Verify' : 'Dashboard Overview'}</h1>
          </div>

          <div className="topbar-actions">
            <span className={`backend-indicator ${backendStatus}`}>
              <span className="status-dot" />
              Backend {backendStatus}
            </span>

            <div className="header-avatar">PR</div>
          </div>
        </header>

        {/* Welcome */}
        <section className="welcome-section" style={{ display: activePage !== 'dashboard' ? 'none' : undefined }}>
          <div>
            <h2>Welcome back, Administrator 👋</h2>
            <p>
              Here's what's happening with your documents today.
            </p>
          </div>

          <a className="primary-button" href="#upload">
            ＋ Upload Documents
          </a>
        </section>

        {activePage === 'search' && (
          <section className="content-card" id="search">
            <div className="section-heading">
              <div>
                <h2>Find an Invoice</h2>
                <p>Search by exact invoice details or semantic similarity using your local embedding model.</p>
              </div>
            </div>

            <div className="search-mode-controls" style={{ display: 'flex', gap: 8, marginBottom: 12 }}>
              <button type="button" className={searchMode === 'keyword' ? 'primary-button' : 'secondary-button'} onClick={() => setSearchMode('keyword')}>Keyword Search</button>
              <button type="button" className={searchMode === 'semantic' ? 'primary-button' : 'secondary-button'} onClick={() => setSearchMode('semantic')}>Local Semantic Search</button>
            </div>
            <form onSubmit={handleInvoiceSearch} className="invoice-search-form">
              <input
                type="text"
                value={searchQuery}
                onChange={(event) => setSearchQuery(event.target.value)}
                placeholder="e.g. INV-TEST-001 or Test Supplier"
                aria-label="Search invoice number, supplier, or customer"
              />
              <button className="primary-button" type="submit" disabled={searchLoading}>
                {searchLoading ? 'Searching...' : searchMode === 'semantic' ? 'Search Semantically' : 'Search Invoices'}
              </button>
            </form>

            {searchError && <div className="upload-error">{searchError}</div>}

            {searchPerformed && !searchLoading && !searchError && (
              <p className="search-summary">
                {searchResults.length} result(s) found for “{searchQuery.trim()}”.
              </p>
            )}

            {searchPerformed && !searchLoading && !searchError && searchResults.length === 0 && (
              <p>No matching invoices found. Try another invoice number, supplier, or customer.</p>
            )}

            {searchResults.length > 0 && (
              <div className="table-container">
                <table>
                  <thead>
                    <tr>
                      <th>INVOICE NUMBER</th>
                      <th>INVOICE DATE</th>
                      <th>SUPPLIER</th>
                      <th>CUSTOMER</th>
                      <th>TOTAL</th>
                      <th>VALIDATION</th>
                      <th>ACTION</th>
                    </tr>
                  </thead>
                  <tbody>
                    {searchResults.map((result) => (
                      <tr key={result.document_id}>
                        <td><strong>{result.invoice_number || '—'}</strong></td>
                        <td>{result.invoice_date || '—'}</td>
                        <td>{result.supplier || '—'}</td>
                        <td>{result.customer || '—'}</td>
                        <td>{result.total ?? '—'} {result.currency || ''}</td>
                        <td>
                          <span className={`status-badge ${
                            result.validation_status === 'passed'
                              ? 'processed'
                              : result.validation_status === 'failed'
                                ? 'failed'
                                : 'review_required'
                          }`}>
                            <span className="status-dot" />
                            {result.validation_status || 'pending'}
                          </span>
                          {result.is_duplicate && <span> · Duplicate</span>}
                        </td>
                        <td>
                          <button
                            className="secondary-button action-button"
                            onClick={() => handleViewResult(result.document_id)}
                            disabled={resultLoading}
                          >
                            View Result
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>
        )}

        {activePage === 'review' && (
          <section className="content-card" id="review">
            <div className="section-heading">
              <div>
                <h2>Invoices Requiring Attention</h2>
                <p>Review validation issues and potential duplicate invoices before verification.</p>
              </div>
              <button className="secondary-button" onClick={loadDashboard} disabled={loading}>
                {loading ? 'Refreshing...' : 'Refresh'}
              </button>
            </div>

            {reviewMessage && (
              <div className="upload-success">{reviewMessage}</div>
            )}

            {reviewError && (
              <div className="upload-error">{reviewError}</div>
            )}

            {reviewLoading && (
              <p>Loading review history...</p>
            )}

            {(() => {
              const reviewedDuplicateIds = new Set(
                reviewHistory.map((item) => item.document_id)
              )

              const reviewQueue = documents.filter((doc) =>
                doc.status === 'processed' &&
                (
                  doc.validation_status === 'review_required' ||
                  doc.validation_status === 'failed' ||
                  (
                    doc.is_duplicate === true &&
                    !reviewedDuplicateIds.has(doc.document_id)
                  )
                )
              )

              const reviewRequiredCount = reviewQueue.filter(
                (doc) => doc.validation_status === 'review_required'
              ).length
              const failedCount = reviewQueue.filter(
                (doc) => doc.validation_status === 'failed'
              ).length
              const duplicateCount = reviewQueue.filter(
                (doc) => doc.is_duplicate === true
              ).length

              return (
                <>
                  <div className="stats-grid review-stats">
                    <div className="stat-card">
                      <div className="stat-top"><span>Total to Review</span><div className="stat-icon orange">!</div></div>
                      <h2>{reviewQueue.length}</h2>
                      <p className="stat-description">Invoices requiring attention</p>
                    </div>
                    <div className="stat-card">
                      <div className="stat-top"><span>Review Required</span><div className="stat-icon orange">!</div></div>
                      <h2>{reviewRequiredCount}</h2>
                      <p className="stat-description">Warnings or uncertain fields</p>
                    </div>
                    <div className="stat-card">
                      <div className="stat-top"><span>Validation Failed</span><div className="stat-icon red">×</div></div>
                      <h2>{failedCount}</h2>
                      <p className="stat-description">Financial checks did not pass</p>
                    </div>
                    <div className="stat-card">
                      <div className="stat-top"><span>Potential Duplicates</span><div className="stat-icon blue">▤</div></div>
                      <h2>{duplicateCount}</h2>
                      <p className="stat-description">Flagged for duplicate review</p>
                    </div>
                  </div>

                  {loading ? (
                    <p>Loading review queue...</p>
                  ) : reviewQueue.length === 0 ? (
                    <p>No invoices currently require review. All processed invoices are clear.</p>
                  ) : (
                    <div className="table-container">
                      <table>
                        <thead>
                          <tr>
                            <th>DOCUMENT</th>
                            <th>INVOICE NUMBER</th>
                            <th>SUPPLIER</th>
                            <th>TOTAL</th>
                            <th>ISSUE</th>
                            <th>ACTION</th>
                          </tr>
                        </thead>
                        <tbody>
                          {reviewQueue.map((doc) => (
                            <tr key={doc.document_id}>
                              <td>
                                <div className="document-cell">
                                  <div className="file-icon">{(doc.file_type || 'FILE').toUpperCase()}</div>
                                  <div>
                                    <strong>{doc.filename}</strong>
                                    <p>{doc.document_id}</p>
                                  </div>
                                </div>
                              </td>
                              <td>{doc.invoice_number || 'Not extracted'}</td>
                              <td>{doc.supplier || 'Not extracted'}</td>
                              <td>{doc.total ?? '—'} {doc.currency || ''}</td>
                              <td>
                                <span className={`status-badge ${
                                  doc.validation_status === 'failed' ? 'failed' : 'review_required'
                                }`}>
                                  <span className="status-dot" />
                                  {doc.is_duplicate ? 'Potential duplicate' : doc.validation_status === 'failed' ? 'Validation failed' : 'Review required'}
                                </span>
                              </td>
                              <td>
                                <button
                                  className="secondary-button action-button"
                                  onClick={() => handleViewResult(doc.document_id)}
                                  disabled={resultLoading}
                                >
                                  {resultLoading ? 'Loading...' : 'Review Invoice'}
                                </button>
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  )}

                  <div className="result-validation" style={{ marginTop: '24px' }}>
                    <h3>Review History</h3>
                    <p>Previously reviewed duplicate candidates and their recorded decisions.</p>

                    {reviewLoading ? (
                      <p>Loading review history...</p>
                    ) : reviewHistory.length === 0 ? (
                      <p>No review decisions have been recorded yet.</p>
                    ) : (
                      <div className="table-container">
                        <table>
                          <thead>
                            <tr>
                              <th>DOCUMENT ID</th>
                              <th>DECISION</th>
                              <th>REVIEWER</th>
                              <th>REVIEWED AT</th>
                              <th>NOTES</th>
                            </tr>
                          </thead>
                          <tbody>
                            {reviewHistory.map((item) => (
                              <tr key={item.document_id}>
                                <td>{item.document_id}</td>
                                <td>
                                  <span className={`status-badge ${
                                    item.decision === 'confirmed_duplicate'
                                      ? 'failed'
                                      : 'processed'
                                  }`}>
                                    {item.decision === 'confirmed_duplicate'
                                      ? 'Confirmed Duplicate'
                                      : 'Not a Duplicate'}
                                  </span>
                                </td>
                                <td>{item.reviewer || '—'}</td>
                                <td>
                                  {item.reviewed_at
                                    ? new Date(item.reviewed_at).toLocaleString()
                                    : '—'}
                                </td>
                                <td>{item.notes || '—'}</td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                    )}
                  </div>
                </>
              )
            })()}
          </section>
        )}

        {/* Error message */}
        {error && (
          <div className="error-message">
            Could not load dashboard data: {error}
          </div>
        )}

        {actionMessage && (
          <div className="upload-success">
            {actionMessage}
          </div>
        )}

        {actionError && (
          <div className="upload-error">
            {actionError}
          </div>
        )}

        {/* Dashboard Statistics */}
        <section className="stats-grid" style={{ display: activePage !== 'dashboard' ? 'none' : undefined }}>

          <div className="stat-card">
            <div className="stat-top">
              <span>Total Documents</span>
              <div className="stat-icon blue">▤</div>
            </div>

            <h2>{loading ? '...' : totalDocuments}</h2>

            <p className="stat-description">
              Documents in workspace
            </p>
          </div>

          <div className="stat-card">
            <div className="stat-top">
              <span>Successfully Processed</span>
              <div className="stat-icon green">✓</div>
            </div>

            <h2>{loading ? '...' : processedDocuments}</h2>

            <p className="stat-description">
              Processed documents
            </p>
          </div>

          <div className="stat-card">
            <div className="stat-top">
              <span>Needs Review</span>
              <div className="stat-icon orange">!</div>
            </div>

            <h2>{loading ? '...' : reviewDocuments}</h2>

            <p className="stat-description">
              Validation issues and manual review
            </p>
          </div>

          <div className="stat-card">
            <div className="stat-top">
              <span>Processing Failed</span>
              <div className="stat-icon red">×</div>
            </div>

            <h2>{loading ? '...' : failedDocuments}</h2>

            <p className="stat-description">
              Failed processing documents
            </p>
          </div>

        </section>

        {/* Recent Documents */}
        <section className="content-card" id="documents" style={{ display: activePage !== 'dashboard' ? 'none' : undefined }}>

          <div className="section-heading">
            <div>
              <h2>Recent Documents</h2>
              <p>
                Actual documents retrieved from the database.
              </p>
            </div>
          </div>

          <div className="table-container">
            <table>
              <thead>
                <tr>
                  <th>DOCUMENT</th>
                  <th>DOCUMENT ID</th>
                  <th>UPLOAD DATE</th>
                  <th>FILE TYPE</th>
                  <th>STATUS</th>
                  <th>ACTIONS</th>
                </tr>
              </thead>

              <tbody>
                {loading ? (
                  <tr>
                    <td colSpan="6">Loading documents...</td>
                  </tr>
                ) : documents.length === 0 ? (
                  <tr>
                    <td colSpan="6">No documents found.</td>
                  </tr>
                ) : (
                  documents.map((doc) => {
                    const status = doc.status || 'unknown'
                    const validationStatus = doc.validation_status || 'pending'

                    const displayStatus =
                      status === 'processed' && validationStatus === 'failed'
                        ? 'validation failed'
                        : status === 'processed' && validationStatus === 'review_required'
                          ? 'review required'
                          : status === 'processed' && validationStatus === 'passed'
                            ? 'passed'
                            : status.replaceAll('_', ' ')

                    const badgeStatus =
                      status === 'processed' && validationStatus === 'failed'
                        ? 'failed'
                        : status === 'processed' && validationStatus === 'review_required'
                          ? 'review_required'
                          : status === 'processed' && validationStatus === 'passed'
                            ? 'processed'
                            : status

                    const isProcessing = processingIds.includes(
                      doc.document_id
                    )

                    return (
                      <tr key={doc.document_id}>
                        <td>
                          <div className="document-cell">
                            <div className="file-icon">
                              {(doc.file_type || 'FILE').toUpperCase()}
                            </div>

                            <div>
                              <strong>{doc.filename}</strong>
                              <p>{doc.document_id}</p>
                            </div>
                          </div>
                        </td>

                        <td>{doc.document_id}</td>

                        <td>{formatDate(doc.uploaded_at)}</td>

                        <td>
                          {(doc.file_type || '—').toUpperCase()}
                        </td>

                        <td>
                          <span className={`status-badge ${badgeStatus}`}>
                            <span className="status-dot" />
                            {displayStatus}
                          </span>
                        </td>

                        <td>
                          <div className="document-actions">

                            {status === 'uploaded' || status === 'failed' ? (
                              <button
                                className="secondary-button action-button"
                                onClick={() =>
                                  handleProcess(
                                    doc.document_id,
                                    status === 'failed'
                                  )
                                }
                                disabled={isProcessing}
                              >
                                {isProcessing
                                  ? 'Processing...'
                                  : status === 'failed'
                                    ? 'Retry'
                                    : 'Process'}
                              </button>
                            ) : status === 'processed' ? (
                              <button
                                className="secondary-button action-button"
                                onClick={() =>
                                  handleViewResult(doc.document_id)
                                }
                                disabled={resultLoading}
                              >
                                View Result
                              </button>
                            ) : status === 'processing' ? (
                              <span>Processing...</span>
                            ) : (
                              <span>—</span>
                            )}

                          </div>
                        </td>
                      </tr>
                    )
                  })
                )}
              </tbody>
            </table>
          </div>

        </section>

        {/* Invoice Result Panel */}
        {selectedResult && (
          <section className="content-card result-panel" id="review" style={{ display: activePage === 'search' ? 'none' : undefined }}>

            <div className="section-heading">
              <div>
                <h2>Extracted Invoice Result</h2>
                <p>
                  Document: {selectedResult.document?.filename || 'Invoice'}
                </p>
              </div>

              <div className="document-actions">
                {invoice && !editingInvoice && (
                  <button
                    className="secondary-button"
                    onClick={startInvoiceCorrection}
                  >
                    Correct Invoice
                  </button>
                )}
                <button
                  className="secondary-button"
                  onClick={closeResult}
                >
                  Close
                </button>
              </div>
            </div>

            {invoice ? (
              <>
                <div className="result-grid">

                  <div>
                    <span>Invoice Number</span>
                    <strong>
                      {invoice.invoice_number || 'Not available'}
                    </strong>
                  </div>

                  <div>
                    <span>Invoice Date</span>
                    <strong>
                      {invoice.invoice_date || 'Not available'}
                    </strong>
                  </div>

                  <div>
                    <span>Supplier</span>
                    <strong>
                      {invoice.supplier || 'Not available'}
                    </strong>
                  </div>

                  <div>
                    <span>Customer</span>
                    <strong>
                      {invoice.customer || 'Not available'}
                    </strong>
                  </div>

                  <div>
                    <span>Subtotal</span>
                    <strong>
                      {invoice.subtotal ?? 'Not available'}
                    </strong>
                  </div>

                  <div>
                    <span>Tax</span>
                    <strong>
                      {invoice.tax ?? 'Not available'}
                    </strong>
                  </div>

                  <div>
                    <span>Total</span>
                    <strong>
                      {invoice.total ?? 'Not available'} {invoice.currency || ''}
                    </strong>
                  </div>

                </div>

                {correctionMessage && (
                  <div className="upload-success">{correctionMessage}</div>
                )}
                {correctionError && (
                  <div className="upload-error">{correctionError}</div>
                )}

                {editingInvoice && (
                  <div className="result-validation">
                    <h3>Correct Invoice Information</h3>
                    <div className="result-grid">
                      {[
                        ['invoice_number', 'Invoice Number', 'text'],
                        ['invoice_date', 'Invoice Date', 'text'],
                        ['supplier', 'Supplier', 'text'],
                        ['customer', 'Customer', 'text'],
                        ['subtotal', 'Subtotal', 'number'],
                        ['tax', 'Tax', 'number'],
                        ['total', 'Total', 'number'],
                        ['currency', 'Currency', 'text'],
                      ].map(([field, label, type]) => (
                        <label key={field} className="correction-field">
                          <span>{label}</span>
                          <input
                            type={type}
                            min={type === 'number' ? '0' : undefined}
                            step={type === 'number' ? '0.01' : undefined}
                            value={correctionForm[field] ?? ''}
                            onChange={(event) => updateCorrectionField(field, event.target.value)}
                          />
                        </label>
                      ))}
                    </div>

                    <h3>Correct Line Items</h3>
                    {(correctionForm.line_items || []).map((item, index) => (
                      <div className="correction-line-item" key={index}>
                        <label className="correction-field">
                          <span>Description</span>
                          <input
                            type="text"
                            value={item.description}
                            onChange={(event) => updateLineItem(index, 'description', event.target.value)}
                          />
                        </label>
                        <label className="correction-field">
                          <span>Quantity</span>
                          <input
                            type="number"
                            min="0"
                            step="any"
                            value={item.quantity}
                            onChange={(event) => updateLineItem(index, 'quantity', event.target.value)}
                          />
                        </label>
                        <label className="correction-field">
                          <span>Unit Price</span>
                          <input
                            type="number"
                            min="0"
                            step="0.01"
                            value={item.unit_price}
                            onChange={(event) => updateLineItem(index, 'unit_price', event.target.value)}
                          />
                        </label>
                        <button
                          type="button"
                          className="secondary-button"
                          onClick={() => removeLineItem(index)}
                        >
                          Remove
                        </button>
                      </div>
                    ))}

                    <div className="document-actions">
                      <button type="button" className="secondary-button" onClick={addLineItem}>
                        Add Line Item
                      </button>
                      <button
                        type="button"
                        className="secondary-button"
                        onClick={() => setEditingInvoice(false)}
                        disabled={savingCorrection}
                      >
                        Cancel
                      </button>
                      <button
                        type="button"
                        className="primary-button"
                        onClick={handleSaveCorrection}
                        disabled={savingCorrection}
                      >
                        {savingCorrection ? 'Saving...' : 'Save Corrections & Revalidate'}
                      </button>
                    </div>
                  </div>
                )}

                <h3>Line Items</h3>

                {invoice.line_items?.length > 0 ? (
                  <div className="table-container">
                    <table>
                      <thead>
                        <tr>
                          <th>Description</th>
                          <th>Quantity</th>
                          <th>Unit Price</th>
                        </tr>
                      </thead>

                      <tbody>
                        {invoice.line_items.map((item, index) => (
                          <tr key={index}>
                            <td>{item.description || '—'}</td>
                            <td>{item.quantity ?? '—'}</td>
                            <td>{item.unit_price ?? '—'}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                ) : (
                  <p>No line items available.</p>
                )}

                {/* Validation */}
                <div className="result-validation">
                  <h3>Validation</h3>

                  <p>
                    Status:{' '}
                    <strong>
                      {validation?.status || 'Not available'}
                    </strong>
                  </p>

                  {validation?.errors?.length > 0 && (
                    <>
                      <strong>Errors</strong>
                      <ul>
                        {validation.errors.map((item, index) => (
                          <li key={index}>{String(item)}</li>
                        ))}
                      </ul>
                    </>
                  )}

                  {validation?.warnings?.length > 0 && (
                    <>
                      <strong>Warnings</strong>
                      <ul>
                        {validation.warnings.map((item, index) => (
                          <li key={index}>{String(item)}</li>
                        ))}
                      </ul>
                    </>
                  )}

                  {!validation?.errors?.length &&
                    !validation?.warnings?.length && (
                      <p>No validation errors or warnings returned.</p>
                    )}
                </div>

                {/* Duplicate Check */}
                <div className="result-validation">
                  <h3>Duplicate Check</h3>

                  {duplicateCheck?.is_duplicate ? (
                    <>
                      <p>
                        <strong>Potential duplicate detected.</strong>
                        {' '}Manual review is recommended before verification.
                      </p>

                      {duplicateCheck.original_invoice ? (
                        <>
                          <h3>Original Invoice Comparison</h3>

                          <div className="result-grid">
                            <div>
                              <span>Current Document</span>
                              <strong>
                                {selectedResult.document?.filename || '—'}
                              </strong>
                            </div>

                            <div>
                              <span>Original Document</span>
                              <strong>
                                {duplicateCheck.original_invoice.filename || '—'}
                              </strong>
                            </div>

                            <div>
                              <span>Current Invoice Number</span>
                              <strong>{invoice.invoice_number || '—'}</strong>
                            </div>

                            <div>
                              <span>Original Invoice Number</span>
                              <strong>
                                {duplicateCheck.original_invoice.invoice_number || '—'}
                              </strong>
                            </div>

                            <div>
                              <span>Current Supplier</span>
                              <strong>{invoice.supplier || '—'}</strong>
                            </div>

                            <div>
                              <span>Original Supplier</span>
                              <strong>
                                {duplicateCheck.original_invoice.supplier || '—'}
                              </strong>
                            </div>

                            <div>
                              <span>Current Total</span>
                              <strong>
                                {invoice.total ?? '—'} {invoice.currency || ''}
                              </strong>
                            </div>

                            <div>
                              <span>Original Total</span>
                              <strong>
                                {duplicateCheck.original_invoice.total ?? '—'}{' '}
                                {duplicateCheck.original_invoice.currency || ''}
                              </strong>
                            </div>
                          </div>

                          <p>
                            <strong>Original Document ID:</strong>{' '}
                            {duplicateCheck.original_invoice.document_id}
                          </p>

                          <p>
                            The current invoice matches an existing invoice
                            based on its invoice number and supplier.
                          </p>
                        </>
                      ) : (
                        <p>
                          Original invoice details are currently unavailable.
                          Original document ID: {duplicateCheck.duplicate_of || '—'}
                        </p>
                      )}
                    </>
                  ) : (
                    <p>No duplicate detected.</p>
                  )}

                  {activePage === 'review' && duplicateCheck?.is_duplicate && (
                    <div style={{ marginTop: '18px' }}>
                      <h3>Manual Review Decision</h3>
                      <p>
                        Confirm whether this invoice is a duplicate. Your decision
                        will be saved with the reviewer and timestamp.
                      </p>

                      {reviewMessage && (
                        <div className="upload-success">{reviewMessage}</div>
                      )}

                      {reviewError && (
                        <div className="upload-error">{reviewError}</div>
                      )}

                      <div className="document-actions">
                        <button
                          type="button"
                          className="primary-button"
                          onClick={() =>
                            handleReviewDecision(
                              selectedResult.document.document_id,
                              'confirmed_duplicate'
                            )
                          }
                          disabled={savingReview}
                        >
                          {savingReview ? 'Saving...' : 'Confirm Duplicate'}
                        </button>

                        <button
                          type="button"
                          className="secondary-button"
                          onClick={() =>
                            handleReviewDecision(
                              selectedResult.document.document_id,
                              'not_duplicate'
                            )
                          }
                          disabled={savingReview}
                        >
                          {savingReview ? 'Saving...' : 'Not a Duplicate'}
                        </button>
                      </div>
                    </div>
                  )}
                </div>

              </>
            ) : (
              <p>No invoice information was returned for this document.</p>
            )}

          </section>
        )}

        {resultLoading && (
          <div className="content-card">
            Loading invoice result...
          </div>
        )}

        {/* Upload and System Overview */}
        <section className="bottom-grid" style={{ display: activePage !== 'dashboard' ? 'none' : undefined }}>

          <div className="content-card upload-card" id="upload">

            <div className="section-heading">
              <div>
                <h2>Quick Upload</h2>
                <p>
                  Start processing your financial documents.
                </p>
              </div>

              <div className="stat-icon blue">⇧</div>
            </div>

            <div className="upload-area">

              <div className="upload-symbol">⇧</div>

              <h3>Upload your documents</h3>

              <p>
                PDF, PNG, JPG, TIFF, XLSX and CSV
              </p>

              <span>Maximum file size: 20 MB per file</span>

              <input
                id="document-file-input"
                type="file"
                multiple
                accept=".pdf,.jpg,.jpeg,.png,.tif,.tiff,.xlsx,.xls,.csv"
                onChange={handleFileSelection}
              />

              {selectedFiles.length > 0 && (
                <p className="selected-files">
                  {selectedFiles.length} file(s) selected
                </p>
              )}

              <button
                className="secondary-button"
                onClick={handleUpload}
                disabled={uploading || selectedFiles.length === 0}
              >
                {uploading
                  ? 'Uploading...'
                  : 'Upload Selected Documents'}
              </button>

              {uploadMessage && (
                <p className="upload-success">
                  {uploadMessage}
                </p>
              )}

              {uploadError && (
                <p className="upload-error">
                  {uploadError}
                </p>
              )}

            </div>
          </div>

          {/* System Overview */}
          <div className="content-card system-card">

            <div className="section-heading">
              <div>
                <h2>System Overview</h2>
                <p>Application components</p>
              </div>
            </div>

            <div className="system-row">
              <span>Backend API</span>

              <span
                className={`system-status ${
                  backendStatus === 'healthy' ? '' : 'offline'
                }`}
              >
                {backendStatus}
              </span>
            </div>

            <div className="system-row">
              <span>Document Database</span>
              <span className="system-status">
                Connected via API
              </span>
            </div>

            <div className="system-row">
              <span>OCR Engine</span>
              <span className="system-status">
                Backend configured
              </span>
            </div>

            <div className="system-row">
              <span>Frontend</span>
              <span className="system-status">
                Running
              </span>
            </div>

          </div>
        </section>

        {/* Footer */}
        <footer className="footer" style={{ display: activePage !== 'dashboard' ? 'none' : undefined }}>
          <span>© 2026 DocuMind AI</span>

          <span>
            Intelligent Document Processing & Financial Verification
          </span>
        </footer>

      </main>
    </div>
  )
}

export default App
