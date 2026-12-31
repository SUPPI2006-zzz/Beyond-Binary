import { useEffect, useState } from 'react'
import { Download, Trash2, Accessibility, Shield } from 'lucide-react'
import { api } from '../services/api'
import { useLowBandwidth } from '../context/LowBandwidthContext'

export default function PrivacyPage() {
  const { dyslexiaMode, setDyslexiaMode, highContrast, setHighContrast, lowBandwidth, toggleLowBandwidth } = useLowBandwidth()
  const [learnerId, setLearnerId] = useState('L050')
  const [acc, setAcc] = useState({
    time_multiplier: 1.0,
    dyslexia_font: false,
    high_contrast: false,
    screen_reader_mode: false,
    text_first_no_audio: true,
    reduced_cognitive_load: false,
    preferred_language: 'en',
  })
  const [identity, setIdentity] = useState(null)
  const [privacyAudit, setPrivacyAudit] = useState(null)
  const [msg, setMsg] = useState(null)

  useEffect(() => {
    Promise.all([
      api.getAccessibility(learnerId),
      api.getIdentityCheck(learnerId),
      api.privacyAudit(learnerId).catch(() => ({ data: null })),
    ])
      .then(([aRes, iRes, pRes]) => {
        if (aRes.data) setAcc(aRes.data)
        setIdentity(iRes.data)
        if (pRes?.data && !Array.isArray(pRes.data)) setPrivacyAudit(pRes.data)
      })
      .catch(() => {})
  }, [learnerId])

  const handleSaveAccessibility = async () => {
    try {
      const res = await api.saveAccessibility(learnerId, acc)
      setAcc(res.data)
      setDyslexiaMode(Boolean(res.data.dyslexia_font))
      setHighContrast(Boolean(res.data.high_contrast))
      setMsg('Accessibility-first assessment accommodations saved (rubric rigor unchanged).')
    } catch (err) {
      setMsg(err.message)
    }
  }

  const handleExport = async () => {
    try {
      const res = await api.privacyExport(learnerId)
      const blob = new Blob([JSON.stringify(res.data, null, 2)], { type: 'application/json' })
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = `beyond-binary-export-${learnerId}.json`
      a.click()
      URL.revokeObjectURL(url)
      setMsg(`Exported complete personal dossier JSON for ${learnerId}.`)
    } catch (err) {
      setMsg(err.message)
    }
  }

  const handleDeleteOptional = async () => {
    try {
      const res = await api.privacyDeleteRequest({ learner_id: learnerId, confirm: true, scope: 'optional_artifacts_and_engagement' })
      setMsg(`Deletion request ${res.data.request_id} status: ${res.data.status}.`)
    } catch (err) {
      setMsg(err.message)
    }
  }

  const handleToggleIdentity = async () => {
    try {
      if (identity?.status === 'verified') {
        await api.revokeIdentityCheck(learnerId)
      } else {
        await api.saveIdentityCheck({ learner_id: learnerId, consent_granted: true, verification_method: 'opt_in_attestation' })
      }
      const next = await api.getIdentityCheck(learnerId)
      setIdentity(next.data)
    } catch (err) {
      setMsg(err.message)
    }
  }

  return (
    <div className="mx-auto max-w-5xl px-4 py-8 md:px-8 space-y-8">
      <div className="border-b border-[var(--bb-border)] pb-6 flex flex-wrap items-end justify-between gap-4">
        <div>
          <div className="bb-label-caps">Modules 4, 10, 11 & Accessibility Engine</div>
          <h1 className="font-editorial text-4xl md:text-5xl font-semibold mt-1">Privacy, Accessibility & Offline Controls</h1>
        </div>
        <select value={learnerId} onChange={(e) => setLearnerId(e.target.value)} className="rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] px-3 py-2 font-data text-xs">
          {['L050', 'L051', 'L030', 'L016', 'L001'].map((id) => <option key={id} value={id}>{id}</option>)}
        </select>
      </div>

      {msg && <div className="rounded-[4px] border border-[var(--bb-lime)] bg-[var(--bb-surface-attention)] p-3 text-sm">{msg}</div>}

      {/* Accessibility-First Assessment Engine */}
      <section className="bb-dossier-card p-6 space-y-4">
        <h2 className="font-editorial text-2xl font-semibold inline-flex items-center gap-2">
          <Accessibility className="h-5 w-5 text-[var(--bb-cobalt-text)]" aria-hidden="true" />
          Accessibility-First Assessment Engine
        </h2>
        <p className="text-xs text-[var(--bb-ink-muted)]">
          Accommodations adjust timing and presentation only; proficiency rubric standards remain identical.
        </p>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
          <label className="space-y-1">
            <span className="bb-label-caps">Time Multiplier</span>
            <select value={acc.time_multiplier} onChange={(e) => setAcc((p) => ({ ...p, time_multiplier: Number(e.target.value) }))} className="w-full rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] px-2.5 py-2 font-data">
              {[1.0, 1.25, 1.5, 2.0].map((m) => <option key={m} value={m}>{m}x Standard Time</option>)}
            </select>
          </label>
          <label className="flex items-center gap-2 pt-4">
            <input type="checkbox" checked={acc.dyslexia_font || dyslexiaMode} onChange={(e) => setAcc((p) => ({ ...p, dyslexia_font: e.target.checked }))} />
            Dyslexia-Friendly Spacing & Typography
          </label>
          <label className="flex items-center gap-2">
            <input type="checkbox" checked={acc.high_contrast || highContrast} onChange={(e) => setAcc((p) => ({ ...p, high_contrast: e.target.checked }))} />
            High Contrast Borders & Focus Rings
          </label>
          <label className="flex items-center gap-2">
            <input type="checkbox" checked={acc.screen_reader_mode} onChange={(e) => setAcc((p) => ({ ...p, screen_reader_mode: e.target.checked }))} />
            Screen-Reader Step-by-Step Chunks
          </label>
          <label className="flex items-center gap-2">
            <input type="checkbox" checked={acc.reduced_cognitive_load} onChange={(e) => setAcc((p) => ({ ...p, reduced_cognitive_load: e.target.checked }))} />
            Reduced Cognitive Load Mode
          </label>
          <label className="flex items-center gap-2">
            <input type="checkbox" checked={lowBandwidth} onChange={toggleLowBandwidth} />
            Low-Bandwidth Mode (Disable Heavy 3D & Animations)
          </label>
        </div>
        <button type="button" onClick={handleSaveAccessibility} className="bb-btn-cobalt px-4 py-2 text-xs font-medium cursor-pointer">
          Save Accommodations
        </button>
      </section>

      {/* Consent-Based Optional Identity Check & Data Export/Deletion */}
      <section className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div className="bb-dossier-card p-5 space-y-3">
          <h3 className="font-editorial text-xl font-semibold inline-flex items-center gap-2">
            <Shield className="h-4 w-4 text-[var(--bb-lime-ink)]" aria-hidden="true" />
            Optional Identity Attestation
          </h3>
          <p className="text-xs text-[var(--bb-ink-muted)]">
            Status: <strong>{identity?.status || 'not_enrolled'}</strong>. Strictly optional and revocable at any time.
          </p>
          <button type="button" onClick={handleToggleIdentity} className="bb-btn-titanium px-3 py-1.5 text-xs cursor-pointer">
            {identity?.status === 'verified' ? 'Revoke Consent' : 'Grant Opt-In Attestation'}
          </button>
        </div>

        <div className="bb-dossier-card p-5 space-y-3">
          <h3 className="font-editorial text-xl font-semibold">DPDP / GDPR Data Controls</h3>
          <div className="flex flex-wrap gap-2">
            <button type="button" onClick={handleExport} className="bb-btn-cobalt px-3 py-1.5 text-xs inline-flex items-center gap-1 cursor-pointer">
              <Download className="h-3.5 w-3.5" aria-hidden="true" /> Export My Data (JSON)
            </button>
            <button type="button" onClick={handleDeleteOptional} className="bb-btn-titanium px-3 py-1.5 text-xs inline-flex items-center gap-1 cursor-pointer text-[var(--bb-crimson)]">
              <Trash2 className="h-3.5 w-3.5" aria-hidden="true" /> Purge Optional Data
            </button>
          </div>
        </div>
      </section>

      {privacyAudit && (
        <section className="bb-dossier-card p-5 space-y-2 text-xs">
          <div className="bb-label-caps">Unified Privacy & Consent Audit</div>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 font-data">
            <div>Recruiter Discoverable: <strong>{String(privacyAudit.recruiter_discoverable)}</strong></div>
            <div>Blind Review: <strong>{String(privacyAudit.blind_review_preferred)}</strong></div>
            <div>Placement Consent: <strong>{String(privacyAudit.placement_consent_granted)}</strong></div>
            <div>Leaderboard Opt-In: <strong>{String(privacyAudit.leaderboard_opt_in)}</strong></div>
          </div>
          <div className="text-[11px] text-[var(--bb-ink-muted)]">{privacyAudit.data_retention_policy}</div>
        </section>
      )}
    </div>
  )
}
