import { useId, useState } from 'react'
import { blankMission, blankStation, mergeWithNext, move, split, type MissionDraft, type StationDraft } from '../lib/structure'
import { BasisBadge } from './BasisBadge'
import './components.css'

const label = (title: string, fallback: string) => (title.trim() ? title.trim() : fallback)

function MissionEditor({ mission: m, index, count, onChange, onSplit, onMerge, onMove, onRemove }: {
  mission: MissionDraft
  index: number
  count: number
  onChange: (patch: Partial<MissionDraft>) => void
  onSplit: () => void
  onMerge: () => void
  onMove: (delta: number) => void
  onRemove: () => void
}) {
  const name = label(m.title, `mission ${index + 1}`)
  const id = useId()
  // A new mission opens for typing, then stays however the learner leaves it.
  const [startOpen] = useState(!m.title)
  return (
    <details className="mission" open={startOpen}>
      <summary>
        <span className="mission__title">{name}</span>
        <span className="mission__meta">{m.est_minutes} min <BasisBadge basis={m.duration_basis ?? 'estimated'} />
          {m.optional && <span className="badge">optional</span>}</span>
      </summary>
      <label className="field">Mission
        <input value={m.title} maxLength={200} onChange={(e) => onChange({ title: e.target.value })} />
      </label>
      <label className="field">Minutes
        <input type="number" min={5} max={600} inputMode="numeric" value={m.est_minutes}
          onChange={(e) => onChange({ est_minutes: e.target.value === '' ? 0 : Number(e.target.value) })} />
      </label>
      <label className="field">10-minute version
        <textarea rows={2} maxLength={2000} value={m.ten_min_version} placeholder="A small real action, e.g. solve one exercise"
          onChange={(e) => onChange({ ten_min_version: e.target.value })} />
      </label>
      <label className="field">Full version
        <textarea rows={2} maxLength={2000} value={m.full_version} onChange={(e) => onChange({ full_version: e.target.value })} />
      </label>
      <label className="field">Done when
        <input value={m.finish_criteria} maxLength={2000} placeholder="Something built, run or answered"
          onChange={(e) => onChange({ finish_criteria: e.target.value })} />
      </label>
      <label className="radio" htmlFor={`${id}-opt`}>
        <input id={`${id}-opt`} type="checkbox" checked={m.optional} aria-label={`${name}: optional`}
          onChange={(e) => onChange({ optional: e.target.checked })} />
        Optional
      </label>
      <div className="row actions">
        <button type="button" className="link" aria-label={`Move ${name} up`} disabled={index === 0} onClick={() => onMove(-1)}>Up</button>
        <button type="button" className="link" aria-label={`Move ${name} down`} disabled={index === count - 1} onClick={() => onMove(1)}>Down</button>
        <button type="button" className="link" aria-label={`Split ${name}`} onClick={onSplit}>Split</button>
        {index < count - 1 && (
          <button type="button" className="link" aria-label={`Merge ${name} with the next`} onClick={onMerge}>Merge with next</button>
        )}
        <button type="button" className="link danger" aria-label={`Remove ${name}`} disabled={count === 1} onClick={onRemove}>Remove</button>
      </div>
    </details>
  )
}

/** The structure editor (US3-2): stations, each with missions; everything editable. */
export function StructureEditor({ stations, onChange }: {
  stations: StationDraft[]
  onChange: (stations: StationDraft[]) => void
}) {
  const setStation = (i: number, patch: Partial<StationDraft>) =>
    onChange(stations.map((s, j) => (j === i ? { ...s, ...patch } : s)))
  const setMissions = (i: number, f: (ms: MissionDraft[]) => MissionDraft[]) =>
    setStation(i, { missions: f(stations[i].missions) })

  return (
    <div className="structure">
      {stations.map((s, i) => (
        <section key={s.id ?? `new-${i}`} role="group" aria-labelledby={`station-${i}`} className="setup__group">
          <h2 id={`station-${i}`}>Station {i + 1}</h2>
          <label className="field">Station name
            <input value={s.title} maxLength={200} onChange={(e) => setStation(i, { title: e.target.value })} />
          </label>
          <label className="field">Project to show at the end
            <input value={s.project_title} maxLength={200} placeholder="e.g. a small demo app"
              onChange={(e) => setStation(i, { project_title: e.target.value })} />
          </label>
          <label className="field">Project description (optional)
            <textarea rows={2} maxLength={2000} value={s.project_description}
              onChange={(e) => setStation(i, { project_description: e.target.value })} />
          </label>
          {s.missions.map((m, k) => (
            <MissionEditor
              key={m.id ?? `new-${i}-${k}`}
              mission={m}
              index={k}
              count={s.missions.length}
              onChange={(patch) => setMissions(i, (ms) => ms.map((x, j) => (j === k ? { ...x, ...patch } : x)))}
              onSplit={() => setMissions(i, (ms) => split(ms, k))}
              onMerge={() => setMissions(i, (ms) => mergeWithNext(ms, k))}
              onMove={(d) => setMissions(i, (ms) => move(ms, k, k + d))}
              onRemove={() => setMissions(i, (ms) => ms.filter((_, j) => j !== k))}
            />
          ))}
          <div className="row actions">
            <button type="button" className="secondary" onClick={() => setMissions(i, (ms) => [...ms, blankMission()])}>Add a mission</button>
            <button type="button" className="link" aria-label={`Move station ${i + 1} up`} disabled={i === 0}
              onClick={() => onChange(move(stations, i, i - 1))}>Up</button>
            <button type="button" className="link" aria-label={`Move station ${i + 1} down`} disabled={i === stations.length - 1}
              onClick={() => onChange(move(stations, i, i + 1))}>Down</button>
            <button type="button" className="link danger" aria-label={`Remove station ${i + 1}`} disabled={stations.length === 1}
              onClick={() => onChange(stations.filter((_, j) => j !== i))}>Remove station</button>
          </div>
        </section>
      ))}
      <button type="button" className="secondary" onClick={() => onChange([...stations, blankStation()])}>Add a station</button>
    </div>
  )
}
