import { useEffect, useState } from 'react'
import { api } from '../services/api'
import { SplitMark } from '../components/SplitMark'
import { SkeletonSwap } from '../components/MotionPrimitives'

export default function SectionLedgerPage({ code, title, subtitle, stageNote }) {
  const [health, setHealth] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    let active = true
    api.health()
      .then((res) => {
        if (active) setHealth({ ok: true, status: res?.data?.status || 'ok' })
      })
      .catch((err) => {
        if (active) setHealth({ ok: false, error: err.message })
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => { active = false }
  }, [])

  return (
    <div className="mx-auto max-w-5xl px-4 py-10 md:px-8">
      <div className="border-b border-[var(--bb-border)] pb-6">
        <div className="bb-label-caps">Section {code} · Stage 8A Foundation</div>
        <h1 className="font-editorial text-4xl md:text-5xl font-semibold mt-2 text-[var(--bb-ink)]">
          {title}
        </h1>
        <p className="mt-3 text-base text-[var(--bb-ink-muted)] max-w-2xl">{subtitle}</p>
      </div>

      <div className="divide-y divide-[var(--bb-border)]">
        <div className="py-5 flex flex-wrap items-center justify-between gap-4">
          <span className="font-data text-xs text-[var(--bb-ink-subtle)]">01 · API CONNECTION</span>
          <SkeletonSwap
            loading={loading}
            skeleton={<div className="h-5 w-32 bg-[var(--bb-surface)] rounded-[4px]" />}
          >
            {health?.ok ? (
              <SplitMark state="verified" showLabel label={`Backend ${health.status}`} />
            ) : (
              <SplitMark state="unverified" showLabel label={health?.error || 'Backend unreachable'} />
            )}
          </SkeletonSwap>
        </div>
        <div className="py-5 flex flex-wrap items-center justify-between gap-4">
          <span className="font-data text-xs text-[var(--bb-ink-subtle)]">02 · STAGE STATUS</span>
          <span className="text-sm text-[var(--bb-ink-muted)]">{stageNote}</span>
        </div>
      </div>
    </div>
  )
}
