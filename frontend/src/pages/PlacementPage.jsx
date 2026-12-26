import { useCallback, useEffect, useState } from 'react'
import { GraduationCap, ShieldCheck } from 'lucide-react'
import { api } from '../services/api'

export default function PlacementPage() {
  const [dashboard, setDashboard] = useState(null)
  const [drives, setDrives] = useState([])
  const [studentId, setStudentId] = useState('L050')
  const [consent, setConsent] = useState(null)
  const [deptFilter, setDeptFilter] = useState('')
  const [minReadinessFilter, setMinReadinessFilter] = useState(0)

  const [driveTitle, setDriveTitle] = useState('')
  const [driveOrg, setDriveOrg] = useState('Hubballi Tech Cell (Demo)')
  const [driveRole, setDriveRole] = useState('J01')
  const [driveDate, setDriveDate] = useState('2027-03-15')
  const [msg, setMsg] = useState(null)

  const load = useCallback(async () => {
    try {
      const qs = new URLSearchParams()
      if (deptFilter.trim()) qs.set('department', deptFilter.trim())
      if (Number(minReadinessFilter) > 0) qs.set('min_readiness', String(minReadinessFilter))
      const [dRes, drRes, cRes] = await Promise.all([
        api.placementDashboard(qs.toString()),
        api.campusDrives(),
        api.placementConsent(studentId),
      ])
      setDashboard(dRes.data)
      setDrives(drRes.data || [])
      setConsent(cRes.data)
    } catch (err) {
      setMsg(err.message)
    }
  }, [studentId, deptFilter, minReadinessFilter])

  useEffect(() => {
    load()
  }, [load])

  const toggleConsent = async (granted) => {
    try {
      await api.updatePlacementConsent(studentId, { consent_granted: granted, share_readiness: granted, share_resumes: granted })
      setMsg(`Placement consent ${granted ? 'granted' : 'revoked'} for ${studentId}.`)
      await load()
    } catch (err) {
      setMsg(err.message)
    }
  }

  const handleCreateDrive = async (e) => {
    e.preventDefault()
    if (!driveTitle.trim()) return
    try {
      await api.createCampusDrive({ organization_name: driveOrg, role_id: driveRole, title: driveTitle, drive_date: driveDate, min_readiness: 40 })
      setDriveTitle('')
      setMsg('Campus drive created.')
      await load()
    } catch (err) {
      setMsg(err.message)
    }
  }

  const handleNominate = async (driveId) => {
    try {
      await api.nominateStudent(driveId, { learner_id: studentId })
      setMsg(`Nominated ${studentId} for ${driveId}.`)
      await load()
    } catch (err) {
      setMsg(err.message)
    }
  }

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 md:px-8 space-y-10">
      <div className="border-b border-[var(--bb-border)] pb-6 flex flex-wrap items-end justify-between gap-4">
        <div>
          <div className="bb-label-caps">Module 8 · Consent-Gated Placement Officer Dashboard</div>
          <h1 className="font-editorial text-4xl md:text-5xl font-semibold mt-1">Campus Readiness & Drives</h1>
          <p className="mt-2 text-sm text-[var(--bb-ink-muted)] max-w-2xl">
            Only students who explicitly opt in appear in cohort readiness analytics, skill heatmaps, and campus drive nominations.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <input value={deptFilter} onChange={(e) => setDeptFilter(e.target.value)} placeholder="Department filter..." className="rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] px-2.5 py-2 text-xs" />
          <input type="number" min={0} max={100} value={minReadinessFilter} onChange={(e) => setMinReadinessFilter(Number(e.target.value))} aria-label="Minimum readiness filter" className="w-20 rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] px-2 py-2 font-data text-xs" />
          <select value={studentId} onChange={(e) => setStudentId(e.target.value)} className="rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] px-2.5 py-2 font-data text-xs">
            {['L050', 'L051', 'L030', 'L016', 'L001'].map((id) => <option key={id} value={id}>{id}</option>)}
          </select>
          <button type="button" onClick={() => toggleConsent(!(consent?.consent_granted))} className="bb-btn-titanium px-3 py-2 text-xs cursor-pointer">
            {consent?.consent_granted ? `Revoke Consent (${studentId})` : `Grant Consent (${studentId})`}
          </button>
          <a href="/api/placement/export.csv" className="bb-btn-cobalt px-3 py-2 text-xs no-underline">
            Export Consent-Gated CSV
          </a>
        </div>
      </div>

      {msg && <div className="rounded-[4px] border border-[var(--bb-cobalt)] bg-[var(--bb-surface-attention)] p-3 text-sm">{msg}</div>}

      {dashboard && (
        <>
          <div className="grid grid-cols-1 sm:grid-cols-4 divide-y sm:divide-y-0 sm:divide-x divide-[var(--bb-border)] border-y border-[var(--bb-border)] py-4">
            <div className="px-3 py-2"><div className="bb-label-caps">Consenting Students</div><div className="font-data text-3xl font-semibold">{dashboard.cohort_analytics.consenting_students_count}</div></div>
            <div className="px-3 py-2"><div className="bb-label-caps">Non-Consenting Excluded</div><div className="font-data text-3xl font-semibold">{dashboard.cohort_analytics.non_consenting_excluded_count}</div></div>
            <div className="px-3 py-2"><div className="bb-label-caps">Avg Confirmed Readiness</div><div className="font-data text-3xl font-semibold text-[var(--bb-lime-ink)]">{dashboard.cohort_analytics.average_confirmed_readiness_pct}%</div></div>
            <div className="px-3 py-2"><div className="bb-label-caps">Verified Credentials</div><div className="font-data text-3xl font-semibold">{dashboard.cohort_analytics.verified_credentials_total ?? 0}</div></div>
          </div>

          {dashboard.department_analytics?.length > 0 && (
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs">
              {dashboard.department_analytics.map((da) => (
                <div key={da.department} className="bb-dossier-card p-3">
                  <div className="font-semibold">{da.department}</div>
                  <div className="font-data text-[var(--bb-ink-muted)]">{da.students_count} consenting · Avg {da.average_readiness_pct}%</div>
                </div>
              ))}
            </div>
          )}

          {dashboard.training_recommendations?.length > 0 && (
            <div className="bb-dossier-card p-3 text-xs space-y-1">
              <div className="bb-label-caps">Cohort Placement Training Recommendations</div>
              {dashboard.training_recommendations.map((tr, i) => <div key={i} className="text-[var(--bb-ink-muted)]">{tr}</div>)}
            </div>
          )}

          {/* Skill Heatmap */}
          <section className="space-y-3">
            <h2 className="font-editorial text-2xl font-semibold inline-flex items-center gap-2">
              <GraduationCap className="h-5 w-5 text-[var(--bb-cobalt-text)]" aria-hidden="true" />
              Cohort Skill Heatmap (Verified Levels)
            </h2>
            {dashboard.skill_heatmap.length === 0 ? (
              <p className="text-sm text-[var(--bb-ink-muted)]">No consenting students with verified assessments yet.</p>
            ) : (
              <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-6 gap-3">
                {dashboard.skill_heatmap.map((h) => (
                  <div key={h.skill_id} className="bb-dossier-card p-3 text-xs">
                    <div className="font-semibold">{h.name} ({h.skill_id})</div>
                    <div className="font-data mt-1 text-[var(--bb-ink-muted)]">L1: {h.l1} · L2: {h.l2} · L3+: {h.l3_plus}</div>
                  </div>
                ))}
              </div>
            )}
          </section>

          {/* Consenting Student Records */}
          <section className="space-y-3 border-t border-[var(--bb-border)] pt-6">
            <h2 className="font-editorial text-2xl font-semibold inline-flex items-center gap-2">
              <ShieldCheck className="h-5 w-5 text-[var(--bb-lime-ink)]" aria-hidden="true" />
              Consenting Student Records
            </h2>
            <div className="divide-y divide-[var(--bb-border)] border-y border-[var(--bb-border)] text-xs font-data">
              {dashboard.student_records.map((s) => (
                <div key={s.learner_id} className="py-2.5 flex flex-wrap justify-between gap-2">
                  <span>{s.learner_id} · {s.institution_name} · Target {s.target_role}</span>
                  <span>Readiness: <strong>{s.confirmed_readiness_pct}%</strong> · Verified Skills: {s.verified_skills_count}</span>
                </div>
              ))}
            </div>
          </section>
        </>
      )}

      {/* Campus Drives & Nominations */}
      <section className="space-y-4 border-t border-[var(--bb-border)] pt-6">
        <h2 className="font-editorial text-2xl font-semibold">Campus Drives & Student Nominations</h2>
        <form onSubmit={handleCreateDrive} className="flex flex-wrap gap-2">
          <input value={driveOrg} onChange={(e) => setDriveOrg(e.target.value)} placeholder="Organization" className="rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] px-2.5 py-1.5 text-xs" />
          <input value={driveTitle} onChange={(e) => setDriveTitle(e.target.value)} placeholder="Drive title..." className="rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] px-2.5 py-1.5 text-xs min-w-[220px]" />
          <input value={driveRole} onChange={(e) => setDriveRole(e.target.value)} placeholder="J01" className="w-20 rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] px-2.5 py-1.5 font-data text-xs" />
          <input type="date" value={driveDate} onChange={(e) => setDriveDate(e.target.value)} className="rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] px-2.5 py-1.5 font-data text-xs" />
          <button type="submit" className="bb-btn-cobalt px-3 py-1.5 text-xs cursor-pointer">Create Campus Drive</button>
        </form>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {drives.map((d) => (
            <div key={d.drive_id} className="bb-dossier-card p-4 space-y-2">
              <div className="flex justify-between items-start gap-2">
                <div>
                  <div className="font-data text-[11px] text-[var(--bb-ink-subtle)]">{d.organization_name} · {d.role_id} · {d.drive_date}</div>
                  <h3 className="font-editorial text-lg font-semibold">{d.title}</h3>
                </div>
                <button type="button" onClick={() => handleNominate(d.drive_id)} className="bb-btn-titanium px-2.5 py-1 text-xs cursor-pointer">
                  Nominate {studentId}
                </button>
              </div>
              {(d.nominations || []).length > 0 && (
                <div className="text-xs font-data text-[var(--bb-ink-muted)] pt-1 border-t border-[var(--bb-border)]">
                  Nominations: {d.nominations.map((n) => `${n.learner_id} (${n.readiness_score}%)`).join(', ')}
                </div>
              )}
            </div>
          ))}
        </div>
      </section>
    </div>
  )
}
