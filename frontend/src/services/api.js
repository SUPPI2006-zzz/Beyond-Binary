const _rawApiBase = (import.meta.env.VITE_API_BASE_URL || '').trim().replace(/\/+$/, '')
const BASE = _rawApiBase
  ? (_rawApiBase.endsWith('/api') ? _rawApiBase : `${_rawApiBase}/api`)
  : '/api'
let _authToken = null

export function setAuthToken(token) {
  _authToken = token || null
}

export async function apiRequest(path, { method = 'GET', body, headers, isFormData = false } = {}) {
  const opts = {
    method,
    headers: {
      ...(!isFormData && body !== undefined ? { 'Content-Type': 'application/json' } : {}),
      ...(_authToken ? { Authorization: `Bearer ${_authToken}` } : {}),
      ...(headers || {}),
    },
    ...(body !== undefined ? { body: isFormData ? body : JSON.stringify(body) } : {}),
  }
  const resp = await fetch(`${BASE}${path}`, opts)
  const text = await resp.text()
  let parsed = null
  try {
    parsed = text ? JSON.parse(text) : null
  } catch {
    parsed = null
  }
  if (!resp.ok) {
    const errMsg = parsed?.error?.message || `Request failed (${resp.status})`
    const err = new Error(errMsg)
    err.status = resp.status
    err.payload = parsed
    throw err
  }
  return parsed
}

export const api = {
  health: () => apiRequest('/health'),
  roles: () => apiRequest('/roles?limit=25'),
  skills: () => apiRequest('/skills?limit=50'),
  learners: (limit = 60) => apiRequest(`/learners?limit=${limit}`),
  learnerSkills: (id) => apiRequest(`/learners/${id}/skills`),
  learnerProgress: (id) => apiRequest(`/learners/${id}/progress`),
  learnerResumes: (id) => apiRequest(`/learners/${id}/resumes`),
  learnerCredentials: (id) => apiRequest(`/learners/${id}/credentials`),
  learnerRoleMatches: (id, sortBy = 'confirmed_readiness') =>
    apiRequest(`/learners/${id}/role-matches?sort_by=${sortBy}`),
  learnerJobMatches: (id) => apiRequest(`/learners/${id}/job-matches`),
  learnerApplications: (id) => apiRequest(`/learners/${id}/applications`),
  learnerRoadmaps: (id) => apiRequest(`/learners/${id}/roadmaps`),
  updateSharing: (id, body) => apiRequest(`/learners/${id}/sharing-preferences`, { method: 'PATCH', body }),

  analyzeResumeText: (body) => apiRequest('/resumes/analyze-text', { method: 'POST', body }),
  analyzeResumeFile: (formData) => apiRequest('/resumes/analyze', { method: 'POST', body: formData, isFormData: true }),
  deleteResume: (id, learnerId) => apiRequest(`/resumes/${id}?learner_id=${learnerId}`, { method: 'DELETE' }),

  startAssessment: (body) => apiRequest('/assessments/start', { method: 'POST', body }),
  getAssessment: (sid, learnerId) => apiRequest(`/assessments/${sid}?learner_id=${learnerId}`),
  submitAssessment: (sid, body) => apiRequest(`/assessments/${sid}/submit`, { method: 'POST', body }),
  completeAssessment: (sid, body) => apiRequest(`/assessments/${sid}/complete`, { method: 'POST', body }),
  assessmentResults: (sid, learnerId) => apiRequest(`/assessments/${sid}/results?learner_id=${learnerId}`),

  skillGapAnalyze: (body) => apiRequest('/skill-gap/analyze', { method: 'POST', body }),
  roadmapGenerate: (body) => apiRequest('/roadmaps/generate', { method: 'POST', body }),
  roadmapGet: (id, learnerId) => apiRequest(`/roadmaps/${id}?learner_id=${learnerId}`),
  roadmapProgress: (id, body) => apiRequest(`/roadmaps/${id}/progress`, { method: 'PATCH', body }),
  roadmapRecalculate: (id, body) => apiRequest(`/roadmaps/${id}/recalculate`, { method: 'POST', body }),

  credentialEligibility: (learnerId) => apiRequest(`/credentials/eligibility/${learnerId}`),
  issueCredential: (body) => apiRequest('/credentials/issue', { method: 'POST', body }),
  verifyCredential: (id) => apiRequest(`/verify/${id}`),
  verifySubmitted: (payload) => apiRequest('/verify', { method: 'POST', body: payload }),

  jobs: (params = '') => apiRequest(`/jobs${params ? `?${params}` : ''}`),
  createJob: (body) => apiRequest('/jobs', { method: 'POST', body }),
  archiveJob: (id, recruiterId) => apiRequest(`/jobs/${id}?recruiter_id=${recruiterId}`, { method: 'DELETE' }),
  jobCandidates: (id, qs = '') => apiRequest(`/jobs/${id}/candidates${qs ? `?${qs}` : ''}`),
  applyJob: (id, body) => apiRequest(`/jobs/${id}/apply`, { method: 'POST', body }),
  updateApplication: (id, body) => apiRequest(`/applications/${id}`, { method: 'PATCH', body }),
  recruiterQuery: (body) => apiRequest('/recruiters/query', { method: 'POST', body }),
  recruiterShortlist: (rid) => apiRequest(`/recruiters/${rid}/shortlist`),
  addShortlist: (rid, body) => apiRequest(`/recruiters/${rid}/shortlist`, { method: 'POST', body }),
  removeShortlist: (rid, entryId) => apiRequest(`/recruiters/${rid}/shortlist/${entryId}`, { method: 'DELETE' }),
  skillDemand: () => apiRequest('/analytics/skill-demand'),

  chatStatus: () => apiRequest('/chat/status'),
  ragStatus: () => apiRequest('/rag/status'),
  listChatSessions: (learnerId) => apiRequest(`/chat/sessions?learner_id=${learnerId}`),
  createChatSession: (body) => apiRequest('/chat/sessions', { method: 'POST', body }),
  getChatSession: (sid, learnerId) => apiRequest(`/chat/sessions/${sid}?learner_id=${learnerId}`),
  sendChatMessage: (sid, body) => apiRequest(`/chat/sessions/${sid}/message`, { method: 'POST', body }),
  deleteChatSession: (sid, learnerId) => apiRequest(`/chat/sessions/${sid}?learner_id=${learnerId}`, { method: 'DELETE' }),
}
