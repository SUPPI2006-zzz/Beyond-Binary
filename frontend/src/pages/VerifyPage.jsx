import { useEffect, useState } from 'react'
import { useParams } from 'react-router-dom'
import { motion } from 'motion/react'
import { api } from '../services/api'
import { SplitMark } from '../components/SplitMark'
import { ProgressButton } from '../components/MotionPrimitives'
import { useMotionMode } from '../context/MotionContext'
import { verifyEd25519InBrowser } from '../utils/ed25519Verify'
import { BlurLetterReveal } from '../components/arctic/ArcticTextMotions'
import { CinematicHeroLockup } from '../components/arctic/ArcticScrollStages'

export default function VerifyPage() {
  const { credentialId } = useParams()
  const { mode, config } = useMotionMode()
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(true)
  const [tamperJson, setTamperJson] = useState('')
  const [tamperResult, setTamperResult] = useState(null)
  const [browserSigStatus, setBrowserSigStatus] = useState(null)

  useEffect(() => {
    let active = true
    setLoading(true)
    api.verifyCredential(credentialId)
      .then((res) => {
        if (active) setResult(res.data)
      })
      .catch((err) => {
        if (active) setResult(err.payload?.data || { valid: false, status: 'not_registered', reason: err.message })
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => { active = false }
  }, [credentialId])

  const handleVerifySubmitted = async (e) => {
    e.preventDefault()
    try {
      const parsed = JSON.parse(tamperJson)
      const res = await api.verifySubmitted(parsed)
      setTamperResult(res.data)
    } catch (err) {
      setTamperResult({ valid: false, status: 'malformed_credential', reason: err.message })
    }
  }

  const handleBrowserVerify = async () => {
    if (!result?.canonical_payload || !result?.signature) return
    try {
      const keysRes = await api.listPublicKeys()
      const keyObj = (keysRes.data || []).find((k) => k.key_id === result.public_key_id) || keysRes.data?.[0]
      if (!keyObj?.public_key_pem) {
        setBrowserSigStatus({ supported: false, verified: false, reason: 'Issuer public key not found.' })
        return
      }
      const check = await verifyEd25519InBrowser({
        canonicalPayload: result.canonical_payload,
        signatureB64: result.signature,
        publicKeyPem: keyObj.public_key_pem,
      })
      setBrowserSigStatus(check)
    } catch (err) {
      setBrowserSigStatus({ supported: false, verified: false, reason: err.message })
    }
  }

  const isValid = result?.valid === true && result?.status === 'valid_and_active'
  const markState = isValid ? 'verified' : result?.status === 'revoked' ? 'revoked' : 'invalid'

  return (
    <div className="mx-auto max-w-4xl px-4 py-10 md:px-8 space-y-8">
      <div className="border-b border-[var(--bb-border)] pb-5">
        <CinematicHeroLockup
          eyebrow="Section 05B · Independent Public Verifier"
          title="Ed25519 Proof Verifier"
        />
        <h1 className="font-editorial text-3xl font-semibold mt-2">
          <BlurLetterReveal text="Credential Verification" />
        </h1>
        <div className="font-data text-xs text-[var(--bb-ink-subtle)] mt-1">ID: {credentialId}</div>
      </div>

      {loading ? (
        <div className="p-6 border border-[var(--bb-border)] bg-[var(--bb-surface)] font-data text-xs">
          Checking issuer registry and Ed25519 signature…
        </div>
      ) : (
        <motion.div
          key={result?.status}
          initial={mode === 'lite' || !isValid ? false : { opacity: 0, scale: 0.98 }}
          animate={{ opacity: 1, scale: 1 }}
          transition={{ duration: config.durationSlow }}
          className={`bb-dossier-card bb-double-rule p-6 space-y-4 ${
            isValid ? 'bg-[var(--bb-surface-elevated)]' : 'bg-[var(--bb-surface-attention)]'
          }`}
        >
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[var(--bb-border)] pb-4">
            <div className="flex items-center gap-3">
              {isValid && (
                <span className="bb-success-icon inline-flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-[var(--bb-lime)] text-[var(--bb-lime-on)]">
                  <svg width="20" height="20" viewBox="0 0 24 24" fill="none" aria-hidden="true">
                    <path d="M5 12.5L9.8 17L19 7.5" stroke="currentColor" strokeWidth="2.8" strokeLinecap="round" strokeLinejoin="round" className="bb-check-path" />
                  </svg>
                </span>
              )}
              <SplitMark
                state={markState}
                showLabel
                size={28}
                label={
                  isValid
                    ? 'Valid & Active Credential'
                    : (result?.status || 'invalid').replaceAll('_', ' ').toUpperCase()
                }
              />
            </div>
            <span className="font-data text-xs px-2.5 py-1 border border-[var(--bb-border-strong)] bg-[var(--bb-bg)]">
              Ed25519 · {result?.signature_valid ? 'SIG OK' : 'SIG INVALID'}
            </span>
          </div>

          {isValid ? (
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-sm">
              <div><div className="bb-label-caps">Skill</div><div className="font-editorial text-2xl font-semibold">{result.skill_name} ({result.skill_id})</div></div>
              <div><div className="bb-label-caps">Confirmed Proficiency</div><div className="font-data text-2xl font-semibold">Level {result.proficiency_level} / 4</div></div>
              <div><div className="bb-label-caps">Learner ID</div><div className="font-data">{result.learner_id}</div></div>
              <div><div className="bb-label-caps">Issuer</div><div className="font-data">{result.issuer_id} ({result.public_key_id})</div></div>
              <div><div className="bb-label-caps">Evidence Count</div><div className="font-data">{result.evidence_count} confirmed records</div></div>
              <div><div className="bb-label-caps">Issued (UTC)</div><div className="font-data">{result.issued_at}</div></div>
              {result.short_verification_code && (
                <div><div className="bb-label-caps">Short Verification Code</div><div className="font-data">{result.short_verification_code}</div></div>
              )}
            </div>
          ) : (
            <p className="text-sm text-[var(--bb-ink)]">
              {result?.reason || 'This credential could not be verified as valid and active.'}
            </p>
          )}
          {result?.canonical_payload && result?.signature && (
            <div className="border-t border-[var(--bb-border)] pt-3 flex flex-wrap items-center gap-3">
              <button type="button" onClick={handleBrowserVerify} className="bb-btn-titanium px-3 py-1.5 text-xs cursor-pointer">
                Verify Ed25519 in Browser (WebCrypto)
              </button>
              {browserSigStatus && (
                <span className="font-data text-xs text-[var(--bb-ink-muted)]">
                  {browserSigStatus.supported
                    ? (browserSigStatus.verified ? 'Browser WebCrypto Ed25519: VALID' : 'Browser WebCrypto Ed25519: INVALID')
                    : `Offline WebCrypto fallback: ${browserSigStatus.reason}`}
                </span>
              )}
              <span className="text-[11px] text-[var(--bb-ink-subtle)]">
                Offline verification checks cryptographic authenticity using the public key only; live revocation requires issuer registry access.
              </span>
            </div>
          )}
        </motion.div>
      )}

      {/* Tamper Detection Demo */}
      <section className="border-t border-[var(--bb-border)] pt-6 space-y-3">
        <h2 className="font-editorial text-2xl font-semibold">Tamper Detection Check (POST /api/verify)</h2>
        <p className="text-xs text-[var(--bb-ink-muted)]">
          Paste a downloaded signed credential JSON below, optionally change <span className="font-data">proficiency_level</span> or <span className="font-data">learner_id</span>, and run live Ed25519 verification.
        </p>
        <form onSubmit={handleVerifySubmitted} className="space-y-3">
          <textarea
            value={tamperJson}
            onChange={(e) => setTamperJson(e.target.value)}
            rows={5}
            placeholder='{"credential_id":"...","proficiency_level":4,"signature":"..."}'
            className="w-full rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] p-3 font-data text-xs"
          />
          <ProgressButton type="submit">Verify submitted JSON</ProgressButton>
        </form>
        {tamperResult && (
          <div className="rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface)] p-4 text-xs font-data space-y-1">
            <SplitMark state={tamperResult.valid ? 'verified' : 'invalid'} showLabel label={tamperResult.status} size={16} />
            <div>{tamperResult.reason}</div>
          </div>
        )}
      </section>
    </div>
  )
}
