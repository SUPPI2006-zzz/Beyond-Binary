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
  correctResume: (id, body) => apiRequest(`/resumes/${id}`, { method: 'PATCH', body }),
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

  // Beyond Binary 2.0: Claims, OCR, GitHub, Portfolio, Certificate & Project Defence
  ocrCapabilities: () => apiRequest('/resumes/ocr-capabilities'),
  analyzeResumeOcr: (formData) => apiRequest('/resumes/ocr', { method: 'POST', body: formData, isFormData: true }),
  classifiedClaims: (learnerId) => apiRequest(`/claims/classified/${learnerId}`),
  claimsDashboard: (learnerId, roleId = '') => apiRequest(`/claims/dashboard/${learnerId}${roleId ? `?role_id=${roleId}` : ''}`),
  verifyGithub: (body) => apiRequest('/claims/verify/github', { method: 'POST', body }),
  verifyPortfolio: (body) => apiRequest('/claims/verify/portfolio', { method: 'POST', body }),
  verifyCertificate: (body) => apiRequest('/claims/verify/certificate', { method: 'POST', body }),
  verifyCertificateUpload: (formData) => apiRequest('/claims/verify/certificate', { method: 'POST', body: formData, isFormData: true }),
  updateArtifact: (artifactId, body) => apiRequest(`/claims/artifacts/${artifactId}`, { method: 'PATCH', body }),
  reviewArtifact: (artifactId, body) => apiRequest(`/claims/artifacts/${artifactId}/review`, { method: 'PATCH', body }),
  projectDefenceHistory: (learnerId) => apiRequest(`/claims/project-defence/${learnerId}`),
  startProjectDefence: (body) => apiRequest('/claims/project-defence/start', { method: 'POST', body }),
  followUpProjectDefence: (defenceId, body) => apiRequest(`/claims/project-defence/${defenceId}/follow-up`, { method: 'POST', body }),
  submitProjectDefence: (defenceId, body) => apiRequest(`/claims/project-defence/${defenceId}/submit`, { method: 'POST', body }),

  // Assessment Extensions
  assessmentHistory: (learnerId) => apiRequest(`/learners/${learnerId}/assessments`),
  codingProblems: () => apiRequest('/assessments/coding-problems'),
  reassessStale: (body) => apiRequest('/assessments/reassess-stale', { method: 'POST', body }),
  staticCodingAnalysis: (body) => apiRequest('/assessments/coding-analysis', { method: 'POST', body }),
  schedulePreview: (body) => apiRequest('/assessments/schedule-preview', { method: 'POST', body }),

  // Multilingual AI Interviews
  startInterview: (body) => apiRequest('/interviews/start', { method: 'POST', body }),
  respondInterview: (sid, body) => apiRequest(`/interviews/${sid}/respond`, { method: 'POST', body }),
  pauseInterview: (sid, body) => apiRequest(`/interviews/${sid}/pause`, { method: 'POST', body }),
  resumeInterview: (sid, body) => apiRequest(`/interviews/${sid}/resume`, { method: 'POST', body }),
  deleteInterview: (sid, learnerId) => apiRequest(`/interviews/${sid}?learner_id=${learnerId}`, { method: 'DELETE' }),
  interviewHistory: (learnerId) => apiRequest(`/interviews/history/${learnerId}`),
  getInterview: (sid, learnerId) => apiRequest(`/interviews/${sid}?learner_id=${learnerId}`),

  // Integrity, Identity Checks & Appeals
  logIntegrityEvent: (body) => apiRequest('/integrity/events', { method: 'POST', body }),
  getIdentityCheck: (learnerId) => apiRequest(`/integrity/identity-check/${learnerId}`),
  saveIdentityCheck: (body) => apiRequest('/integrity/identity-check', { method: 'POST', body }),
  revokeIdentityCheck: (learnerId) => apiRequest(`/integrity/identity-check/${learnerId}`, { method: 'DELETE' }),
  listIntegrityFlags: (learnerId = '') => apiRequest(`/integrity/flags${learnerId ? `?learner_id=${learnerId}` : ''}`),
  listAppeals: (learnerId = '') => apiRequest(`/integrity/appeals${learnerId ? `?learner_id=${learnerId}` : ''}`),
  submitAppeal: (body) => apiRequest('/integrity/appeals', { method: 'POST', body }),
  resolveAppeal: (appealId, body) => apiRequest(`/integrity/appeals/${appealId}`, { method: 'PATCH', body }),

  // Unified Learner Journey, Educational Games & Strictly Isolated Engagement
  journeyGames: (learnerId = '') => apiRequest(`/journey/games${learnerId ? `?learner_id=${learnerId}` : ''}`),
  submitGame: (gameId, body) => apiRequest(`/journey/games/${gameId}/submit`, { method: 'POST', body }),
  journeyNextAction: (learnerId) => apiRequest(`/journey/${learnerId}/next-action`),
  journeyPlanner: (learnerId, weeklyHours = 6) => apiRequest(`/journey/${learnerId}/planner?weekly_hours=${weeklyHours}`),
  journeyModules: (params = '') => apiRequest(`/journey/modules${params ? `?${params}` : ''}`),
  journeyProgress: (learnerId) => apiRequest(`/journey/${learnerId}/progress`),
  completeModule: (moduleId, body) => apiRequest(`/journey/modules/${moduleId}/complete`, { method: 'POST', body }),
  engagementProfile: (learnerId) => apiRequest(`/engagement/${learnerId}`),
  updateEngagementPreferences: (learnerId, body) => apiRequest(`/engagement/${learnerId}/preferences`, { method: 'PUT', body }),
  engagementCheckin: (body) => apiRequest('/engagement/checkin', { method: 'POST', body }),
  engagementLeaderboard: () => apiRequest('/engagement/leaderboard'),
  communityPosts: () => apiRequest('/engagement/community'),
  createCommunityPost: (body) => apiRequest('/engagement/community', { method: 'POST', body }),
  cheerCommunityPost: (postId) => apiRequest(`/engagement/community/${postId}/cheer`, { method: 'POST' }),

  // Credential Sharing & History
  updateCredentialSharing: (credId, body) => apiRequest(`/credentials/${credId}/sharing`, { method: 'PATCH', body }),
  credentialHistory: (credId) => apiRequest(`/credentials/${credId}/history`),

  // Advanced Recruitment Pro
  recruiterDashboard: (recruiterId, blind = true) => apiRequest(`/recruiters/${recruiterId}/dashboard?blind_review=${blind}`),
  bulkPipeline: (recruiterId, body) => apiRequest(`/recruiters/${recruiterId}/pipeline/bulk`, { method: 'POST', body }),
  rankingOverride: (appId, body) => apiRequest(`/applications/${appId}/ranking-override`, { method: 'POST', body }),
  compareCandidates: (body) => apiRequest('/recruiters/compare', { method: 'POST', body }),
  listPools: (recruiterId) => apiRequest(`/recruiters/${recruiterId}/pools`),
  createPool: (recruiterId, body) => apiRequest(`/recruiters/${recruiterId}/pools`, { method: 'POST', body }),
  addPoolMember: (poolId, body) => apiRequest(`/recruiters/pools/${poolId}/members`, { method: 'POST', body }),
  listSavedSearches: (recruiterId) => apiRequest(`/recruiters/${recruiterId}/saved-searches`),
  createSavedSearch: (recruiterId, body) => apiRequest(`/recruiters/${recruiterId}/saved-searches`, { method: 'POST', body }),
  applicationDossier: (appId) => apiRequest(`/applications/${appId}/dossier`),
  exportApplicationDossier: (appId) => apiRequest(`/applications/${appId}/dossier/export`),
  updatePipeline: (appId, body) => apiRequest(`/applications/${appId}/pipeline`, { method: 'PATCH', body }),
  createScorecard: (appId, body) => apiRequest(`/applications/${appId}/scorecards`, { method: 'POST', body }),
  createSchedule: (appId, body) => apiRequest(`/applications/${appId}/schedules`, { method: 'POST', body }),
  updateSchedule: (schedId, body) => apiRequest(`/schedules/${schedId}`, { method: 'PATCH', body }),
  sendAppMessage: (appId, body) => apiRequest(`/applications/${appId}/messages`, { method: 'POST', body }),
  reportMessage: (msgId, body) => apiRequest(`/messages/${msgId}/report`, { method: 'POST', body }),
  extendOffer: (appId, body) => apiRequest(`/applications/${appId}/offer`, { method: 'POST', body }),
  respondOffer: (offerId, body) => apiRequest(`/offers/${offerId}`, { method: 'PATCH', body }),
  issueRejectionFeedback: (appId, body) => apiRequest(`/applications/${appId}/rejection-feedback`, { method: 'POST', body }),
  learnerRecruitmentInbox: (learnerId) => apiRequest(`/learners/${learnerId}/recruitment-inbox`),

  // Placement Officer Dashboard
  placementConsent: (learnerId) => apiRequest(`/placement/consent/${learnerId}`),
  updatePlacementConsent: (learnerId, body) => apiRequest(`/placement/consent/${learnerId}`, { method: 'PUT', body }),
  placementDashboard: (params = '') => apiRequest(`/placement/dashboard${params ? `?${params}` : ''}`),
  campusDrives: () => apiRequest('/placement/drives'),
  createCampusDrive: (body) => apiRequest('/placement/drives', { method: 'POST', body }),
  nominateStudent: (driveId, body) => apiRequest(`/placement/drives/${driveId}/nominate`, { method: 'POST', body }),
  updateNomination: (nomId, body) => apiRequest(`/placement/nominations/${nomId}`, { method: 'PATCH', body }),

  // 9 Original Innovations
  proofGraph: (learnerId, roleId = '') => apiRequest(`/innovations/proof-graph/${learnerId}${roleId ? `?role_id=${roleId}` : ''}`),
  evidenceReceipts: (learnerId) => apiRequest(`/innovations/evidence-receipts/${learnerId}`),
  compareReceipts: (learnerId, ids) => apiRequest(`/innovations/evidence-receipts/${learnerId}/compare?ids=${ids.join(',')}`),
  receiptFeedback: (receiptId, body) => apiRequest(`/innovations/evidence-receipts/${receiptId}/feedback`, { method: 'POST', body }),
  verifyReceipt: (receiptId) => apiRequest(`/innovations/evidence-receipts/verify/${receiptId}`),
  readinessSimulator: (body) => apiRequest('/innovations/readiness-simulator', { method: 'POST', body }),
  listRoleChallenges: (params = '') => apiRequest(`/innovations/role-challenge-studio${params ? `?${params}` : ''}`),
  createRoleChallenge: (body) => apiRequest('/innovations/role-challenge-studio', { method: 'POST', body }),
  updateRoleChallenge: (challengeId, body) => apiRequest(`/innovations/role-challenge-studio/${challengeId}`, { method: 'PATCH', body }),
  reviewRoleChallenge: (challengeId, body) => apiRequest(`/innovations/role-challenge-studio/${challengeId}/review`, { method: 'POST', body }),
  freshnessForecast: (learnerId) => apiRequest(`/innovations/freshness-forecast/${learnerId}`),
  resolveProofConflicts: (learnerId) => apiRequest(`/innovations/proof-graph/${learnerId}/resolve-conflict`, { method: 'POST' }),
  claimsIntegrityAudit: (learnerId) => apiRequest(`/claims/integrity-audit/${learnerId}`),
  privacyAudit: (learnerId) => apiRequest(`/privacy/audit/${learnerId}`),
  proofFreshness: (learnerId) => apiRequest(`/innovations/proof-freshness/${learnerId}`),
  reviewerCalibration: (params = '') => apiRequest(`/innovations/reviewer-calibration${params ? `?${params}` : ''}`),
  submitCalibration: (body) => apiRequest('/innovations/reviewer-calibration', { method: 'POST', body }),
  adjudicateCalibration: (body) => apiRequest('/innovations/reviewer-calibration/adjudicate', { method: 'POST', body }),
  portableBundle: (learnerId, format = 'json') => apiRequest(`/innovations/portable-bundle/${learnerId}?format=${format}`),
  customPortableBundle: (learnerId, body) => apiRequest(`/innovations/portable-bundle/${learnerId}`, { method: 'POST', body }),
  verifyPortableBundle: (bundle) => apiRequest('/innovations/portable-bundle/verify', { method: 'POST', body: bundle }),
  getAccessibility: (learnerId) => apiRequest(`/innovations/accessibility/${learnerId}`),
  saveAccessibility: (learnerId, body) => apiRequest(`/innovations/accessibility/${learnerId}`, { method: 'PUT', body }),

  // Phase 5.5B Games, Experiment Labs, Coverage & Innovations
  listExperimentLabs: () => apiRequest('/journey/experiments'),
  runExperimentLab: (labId, params) => apiRequest(`/journey/experiments/${labId}/run`, { method: 'POST', body: { params } }),
  saveExperimentLab: (labId, learnerId, params) => apiRequest(`/journey/experiments/${labId}/save`, { method: 'POST', body: { learner_id: learnerId, params } }),
  resetExperimentLab: (labId, learnerId) => apiRequest(`/journey/experiments/${labId}/reset?learner_id=${learnerId}`, { method: 'DELETE' }),
  gameHistory: (learnerId) => apiRequest(`/journey/games/history/${learnerId}`),
  resetGameHistory: (learnerId, gameId = '') => apiRequest(`/journey/games/history/${learnerId}${gameId ? `?game_id=${gameId}` : ''}`, { method: 'DELETE' }),
  learningCoverageMatrix: () => apiRequest('/journey/coverage-matrix'),
  reportBrokenResource: (resourceId, body) => apiRequest(`/journey/resources/${resourceId}/report-broken`, { method: 'POST', body }),
  interviewPersonas: () => apiRequest('/interviews/personas'),
  digitalTwin: (learnerId) => apiRequest(`/innovations/digital-twin/${learnerId}`),
  careerPathOptimizer: (body) => apiRequest('/innovations/career-path-optimizer', { method: 'POST', body }),
  skillTransferMap: (learnerId) => apiRequest(`/innovations/skill-transfer-map/${learnerId}`),
  mistakeLibrary: (learnerId) => apiRequest(`/innovations/mistake-library/${learnerId}`),
  confidenceProof: (learnerId) => apiRequest(`/innovations/confidence-proof/${learnerId}`),
  explainRanking: (learnerId, roleId = '') => apiRequest(`/innovations/explain-ranking/${learnerId}${roleId ? `?role_id=${roleId}` : ''}`),
  fairnessEvalLab: () => apiRequest('/innovations/fairness-eval-lab'),
  atsExport: (recruiterId) => apiRequest(`/recruiters/${recruiterId}/ats-export`),
  testWebhook: (recruiterId, eventType) => apiRequest(`/recruiters/${recruiterId}/webhooks/test`, { method: 'POST', body: { event_type: eventType } }),
  discloseIdentity: (appId, rationale) => apiRequest(`/applications/${appId}/disclose-identity`, { method: 'POST', body: { rationale } }),

  // Phase 6.5B AI Career Mentor & Placement Preparation
  mentorModes: () => apiRequest('/mentor/modes'),
  mentorCurriculumMatrix: () => apiRequest('/mentor/curriculum-matrix'),
  mentorDsaBank: (params = '') => apiRequest(`/mentor/dsa-bank${params ? `?${params}` : ''}`),
  getMentorProfile: (learnerId) => apiRequest(`/mentor/profile/${learnerId}`),
  saveMentorProfile: (learnerId, body) => apiRequest(`/mentor/profile/${learnerId}`, { method: 'PUT', body }),
  listMentorEvents: (learnerId) => apiRequest(`/mentor/events/${learnerId}`),
  addMentorEvent: (learnerId, body) => apiRequest(`/mentor/events/${learnerId}`, { method: 'POST', body }),
  deleteMentorEvent: (learnerId, eventId) => apiRequest(`/mentor/events/${learnerId}/${eventId}`, { method: 'DELETE' }),
  listMentorCourses: (learnerId) => apiRequest(`/mentor/courses/${learnerId}`),
  addMentorCourse: (learnerId, body) => apiRequest(`/mentor/courses/${learnerId}`, { method: 'POST', body }),
  getMentorPlan: (learnerId) => apiRequest(`/mentor/planner/${learnerId}`),
  generateMentorPlan: (body) => apiRequest('/mentor/planner/generate', { method: 'POST', body }),
  updateMentorTask: (planId, body) => apiRequest(`/mentor/planner/${planId}/task`, { method: 'PATCH', body }),
  rescheduleMentorPlan: (planId, body) => apiRequest(`/mentor/planner/${planId}/reschedule`, { method: 'POST', body }),
  listMentorCoding: (learnerId) => apiRequest(`/mentor/coding/${learnerId}`),
  logMentorCoding: (learnerId, body) => apiRequest(`/mentor/coding/${learnerId}`, { method: 'POST', body }),
  mentorRevisionQueue: (learnerId) => apiRequest(`/mentor/revision-queue/${learnerId}`),
  listMentorProjects: (learnerId) => apiRequest(`/mentor/projects/${learnerId}`),
  createMentorProject: (learnerId, body) => apiRequest(`/mentor/projects/${learnerId}`, { method: 'POST', body }),
  updateMentorProject: (learnerId, projectId, body) => apiRequest(`/mentor/projects/${learnerId}/${projectId}`, { method: 'PATCH', body }),
  mentorReviews: (learnerId) => apiRequest(`/mentor/reviews/${learnerId}`),
  mentorChat: (body) => apiRequest('/mentor/chat', { method: 'POST', body }),
  listMentorMemory: (learnerId) => apiRequest(`/mentor/memory/${learnerId}`),
  addMentorMemory: (learnerId, body) => apiRequest(`/mentor/memory/${learnerId}`, { method: 'POST', body }),
  deleteMentorMemory: (learnerId, noteId) => apiRequest(`/mentor/memory/${learnerId}/${noteId}`, { method: 'DELETE' }),

  // Notifications, Privacy & Monitoring
  notifications: (recipientId) => apiRequest(`/notifications?recipient_id=${recipientId}`),
  markNotificationRead: (id) => apiRequest(`/notifications/${id}/read`, { method: 'PATCH' }),
  privacyExport: (learnerId) => apiRequest(`/privacy/export/${learnerId}`),
  privacyDeleteRequest: (body) => apiRequest('/privacy/delete-request', { method: 'POST', body }),
  monitoringMetrics: () => apiRequest('/monitoring/metrics'),
}
