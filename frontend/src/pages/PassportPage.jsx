import { useEffect, useState } from 'react'
import { api } from '../services/api'
import { SkillPassportCard } from '../components/SkillPassportCard'
import { SplitMark } from '../components/SplitMark'
import { ProgressButton } from '../components/MotionPrimitives'
import { PrintedArtifactStage } from '../components/arctic/ArcticArtifacts'
import { ArcticCircularGallery } from '../components/arctic/ArcticWebGLBackdrops'
import { MorphingCheckmark, TiltGlowCard } from '../components/arctic/ArcticMicrointeractions'

export default function PassportPage() {
  const [learnerId, setLearnerId] = useState('L050')
  const [passport, setPassport] = useState(null)
  const [eligibility, setEligibility] = useState(null)
  const [issueState, setIssueState] = useState('idle')
  const [error, setError] = useState(null)
  const [bundleVerifyRes, setBundleVerifyRes] = useState(null)
  const [bundlePreview, setBundlePreview] = useState(null)
  const [receipts, setReceipts] = useState([])
  const [selectedCreds, setSelectedCreds] = useState([])
  const [selectedReceipts, setSelectedReceipts] = useState([])
  const [historyByCred, setHistoryByCred] = useState({})

  const load = async (lid) => {
    setError(null)
    try {
      const [pRes, eRes, rRes] = await Promise.all([
        api.learnerCredentials(lid),
        api.credentialEligibility(lid),
        api.evidenceReceipts(lid).catch(() => ({ data: [] })),
      ])
      setPassport(pRes.data)
      setEligibility(eRes.data)
      const creds = pRes.data?.verified_credentials || []
      const rcps = rRes?.data || []
      setReceipts(rcps)
      setSelectedCreds(creds.map((c) => c.credential_id))
      setSelectedReceipts(rcps.slice(0, 5).map((r) => r.receipt_id))
    } catch (err) {
      setError(err.message)
    }
  }

  useEffect(() => {
    load(learnerId)
  }, [learnerId])

  const handleIssue = async (skillId) => {
    setIssueState('loading')
    setError(null)
    try {
      await api.issueCredential({ learner_id: learnerId, skill_id: skillId })
      await load(learnerId)
      setIssueState('idle')
    } catch (err) {
      setError(err.message)
      setIssueState('error')
    }
  }

  const handleToggleShare = async (credId, nextVal) => {
    try {
      await api.updateCredentialSharing(credId, { learner_id: learnerId, public_share_enabled: nextVal })
      await load(learnerId)
    } catch (err) {
      setError(err.message)
    }
  }

  const handleLoadHistory = async (credId) => {
    try {
      const res = await api.credentialHistory(credId)
      setHistoryByCred((prev) => ({ ...prev, [credId]: res.data.events || [] }))
    } catch (err) {
      setError(err.message)
    }
  }

  const handlePreviewBundle = async () => {
    try {
      const res = await api.customPortableBundle(learnerId, {
        selected_credential_ids: selectedCreds,
        selected_receipt_ids: selectedReceipts,
      })
      setBundlePreview(res.data)
      const ver = await api.verifyPortableBundle(res.data)
      setBundleVerifyRes(ver.data)
    } catch (err) {
      setError(err.message)
    }
  }

  const handleDownloadPortableBundle = async () => {
    try {
      const res = await api.customPortableBundle(learnerId, {
        selected_credential_ids: selectedCreds,
        selected_receipt_ids: selectedReceipts,
      })
      setBundlePreview(res.data)
      const blob = new Blob([JSON.stringify(res.data, null, 2)], { type: 'application/json' })
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = `portable-proof-bundle-${learnerId}.json`
      a.click()
      URL.revokeObjectURL(url)
      const ver = await api.verifyPortableBundle(res.data)
      setBundleVerifyRes(ver.data)
    } catch (err) {
      setError(err.message)
    }
  }

  const handleDownloadHtmlBundle = async () => {
    try {
      const htmlText = await fetch('/api/innovations/portable-bundle/' + learnerId, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          selected_credential_ids: selectedCreds,
          selected_receipt_ids: selectedReceipts,
          format: 'html',
        }),
      }).then((r) => r.text())
      const blob = new Blob([htmlText], { type: 'text/html' })
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = `portable-proof-dossier-${learnerId}.html`
      a.click()
      URL.revokeObjectURL(url)
    } catch (err) {
      setError(err.message)
    }
  }

  return (
    <div className="mx-auto max-w-6xl px-4 py-8 md:px-8 space-y-10">
      <div className="border-b border-[var(--bb-border)] pb-6 flex flex-wrap items-end justify-between gap-4">
        <div>
          <div className="bb-label-caps">Section 05 · Ed25519 Signed Credentials</div>
          <h1 className="font-editorial text-4xl md:text-5xl font-semibold mt-1">Digital Skill Passport</h1>
          <p className="mt-2 text-sm text-[var(--bb-ink-muted)] max-w-2xl">
            Verified credentials require confirmed assessment evidence (never resume claims, completed courses, or fallback scores). Tilt is enabled on desktop Immersive Mode only.
          </p>
        </div>
        <label className="flex flex-col gap-1 text-xs">
          <span className="bb-label-caps">Learner</span>
          <select value={learnerId} onChange={(e) => setLearnerId(e.target.value)} className="rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] px-3 py-2 font-data text-xs">
            {['L050', 'L051', 'L030', 'L016', 'L001'].map((id) => <option key={id} value={id}>{id}</option>)}
          </select>
        </label>
      </div>

      {error && <div role="alert" className="rounded-[4px] border border-[var(--bb-coral)] bg-[var(--bb-surface-attention)] p-3 text-sm">{error}</div>}

      {/* Verified Credentials */}
      <section className="space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="font-editorial text-2xl font-semibold">Verified Credentials & Portable Proof Bundle</h2>
          <div className="flex flex-wrap gap-2">
            <button type="button" onClick={handlePreviewBundle} className="bb-btn-titanium px-3 py-1.5 text-xs font-medium cursor-pointer">
              Preview Selective Bundle
            </button>
            <button type="button" onClick={handleDownloadPortableBundle} className="bb-btn-cobalt px-3 py-1.5 text-xs font-medium cursor-pointer">
              Export & Verify JSON Bundle
            </button>
            <button type="button" onClick={handleDownloadHtmlBundle} className="bb-btn-titanium px-3 py-1.5 text-xs font-medium cursor-pointer">
              Download Printable HTML Dossier
            </button>
          </div>
        </div>
        {(receipts.length > 0 || (passport?.verified_credentials || []).length > 0) && (
          <div className="bb-dossier-card p-3 text-xs space-y-2">
            <div className="bb-label-caps">Selective Inclusion Controls (Excludes Private Interviews & Keys by Default)</div>
            <div className="flex flex-wrap gap-3">
              {(passport?.verified_credentials || []).map((c) => (
                <label key={c.credential_id} className="inline-flex items-center gap-1.5 font-data">
                  <input
                    type="checkbox"
                    checked={selectedCreds.includes(c.credential_id)}
                    onChange={(e) => setSelectedCreds((prev) => e.target.checked ? [...prev, c.credential_id] : prev.filter((x) => x !== c.credential_id))}
                  />
                  {c.credential_id} ({c.skill_id})
                </label>
              ))}
              {receipts.slice(0, 6).map((r) => (
                <label key={r.receipt_id} className="inline-flex items-center gap-1.5 font-data">
                  <input
                    type="checkbox"
                    checked={selectedReceipts.includes(r.receipt_id)}
                    onChange={(e) => setSelectedReceipts((prev) => e.target.checked ? [...prev, r.receipt_id] : prev.filter((x) => x !== r.receipt_id))}
                  />
                  {r.receipt_id} ({r.skill_id || r.source_type})
                </label>
              ))}
            </div>
            {bundlePreview && (
              <div className="rounded border border-[var(--bb-border)] bg-[var(--bb-surface-elevated)] p-2.5 font-data text-[11px] space-y-1">
                <div>Manifest Root SHA-256: <code>{bundlePreview.manifest_root_hash?.slice(0, 32)}…</code> · Credentials: {bundlePreview.credentials?.length || 0} · Receipts: {bundlePreview.evidence_receipts?.length || 0}</div>
                <div className="text-[var(--bb-ink-muted)]">{bundlePreview.issuer_info?.offline_limitation}</div>
              </div>
            )}
          </div>
        )}
        {bundleVerifyRes && (
          <div className="rounded-[4px] border border-[var(--bb-lime)] bg-[var(--bb-surface-attention)] p-3 font-data text-xs">
            Portable Proof Bundle Verified: {bundleVerifyRes.valid ? 'VALID' : 'INVALID'} · Manifest SHA-256: {bundleVerifyRes.manifest_integrity_valid ? 'OK' : 'FAIL'} · Credentials: {bundleVerifyRes.credentials_checked} · Receipts: {bundleVerifyRes.receipts_count}
          </div>
        )}
        {(passport?.verified_credentials || []).length > 0 ? (
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {passport.verified_credentials.map((cred) => (
              <div key={cred.credential_id} className="space-y-2">
                <SkillPassportCard credential={cred} />
                <div className="flex flex-wrap gap-2 text-xs">
                  <button
                    type="button"
                    onClick={() => handleToggleShare(cred.credential_id, !cred.public_share_enabled)}
                    className="bb-btn-titanium px-2.5 py-1 text-xs cursor-pointer"
                  >
                    {cred.public_share_enabled ? 'Disable Public Share' : 'Enable Public Share'}
                  </button>
                  <button
                    type="button"
                    onClick={() => handleLoadHistory(cred.credential_id)}
                    className="bb-btn-titanium px-2.5 py-1 text-xs cursor-pointer"
                  >
                    Signed History
                  </button>
                </div>
                {historyByCred[cred.credential_id] && (
                  <div className="rounded border border-[var(--bb-border)] p-2 font-data text-[11px] space-y-1">
                    {historyByCred[cred.credential_id].map((ev, i) => (
                      <div key={i}>{ev.event} · {ev.timestamp} — {ev.details}</div>
                    ))}
                  </div>
                )}
              </div>
            ))}
          </div>
        ) : (
          <div className="border border-dashed border-[var(--bb-border-strong)] rounded-[4px] p-6 text-sm text-[var(--bb-ink-muted)]">
            No issued credentials yet for {learnerId}.
          </div>
        )}
      </section>

      {/* Eligibility ledger */}
      <section className="space-y-3 border-t border-[var(--bb-border)] pt-6">
        <h2 className="font-editorial text-2xl font-semibold">Credential Eligibility Ledger</h2>
        <div className="divide-y divide-[var(--bb-border)] border-y border-[var(--bb-border)]">
          {(eligibility?.skills || []).map((sk) => (
            <div key={sk.skill_id} className="py-3 flex flex-wrap items-center justify-between gap-3">
              <div>
                <div className="text-sm font-medium">{sk.skill_name} <span className="font-data text-xs text-[var(--bb-ink-subtle)]">({sk.skill_id})</span></div>
                <div className="mt-1">
                  <SplitMark
                    state={sk.eligible ? 'confirmed' : sk.status === 'provisional_only' ? 'provisional' : 'unverified'}
                    showLabel
                    label={sk.status.replaceAll('_', ' ')}
                    size={14}
                  />
                </div>
                {sk.missing_requirements?.length > 0 && (
                  <div className="text-xs text-[var(--bb-ink-muted)] mt-1">{sk.missing_requirements[0]}</div>
                )}
              </div>
              {sk.eligible && (
                <ProgressButton state={issueState} onClick={() => handleIssue(sk.skill_id)}>
                  Issue credential
                </ProgressButton>
              )}
            </div>
          ))}
        </div>
      </section>

      <TiltGlowCard className="rounded-[18px]">
        <div className="flex items-center gap-2 px-1 pb-2 text-xs font-data text-[var(--bb-emerald-ink)]">
          <MorphingCheckmark active={(passport?.verified_credentials?.length || 0) > 0} />
          <span>Holographic Credential Surface · Verified Signatures Only</span>
        </div>
        <PrintedArtifactStage
          lotId={passport?.verified_credentials?.[0]?.credential_id || 'RCP-2026-8841'}
          credentialName={passport?.verified_credentials?.[0]?.skill_name || 'Verified Backend Systems'}
          resultText="Ed25519 Signed · Active"
        />
      </TiltGlowCard>

      <ArcticCircularGallery
        items={(passport?.verified_credentials?.length ? passport.verified_credentials : [
          { credential_id: 'CRED-SQL', skill_name: 'Relational SQL & Indexing', issuer_id: 'Beyond Binary Authority', status: 'active' },
          { credential_id: 'CRED-PY', skill_name: 'Python Systems & APIs', issuer_id: 'Beyond Binary Authority', status: 'active' },
          { credential_id: 'CRED-DSA', skill_name: 'Graphs & Topological Sort', issuer_id: 'Beyond Binary Authority', status: 'active' },
        ]).map((c) => ({
          id: c.credential_id,
          tag: c.credential_id,
          title: c.skill_name,
          subtitle: `${c.issuer_id || 'Beyond Binary'} · ${c.status || 'active'}`,
        }))}
      />
    </div>
  )
}
