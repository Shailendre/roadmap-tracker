import type { components } from '../api/schema'
import { formatDate, formatMinutes } from '../lib/dates'
import { BasisBadge } from './BasisBadge'
import './components.css'

export type EstimateData = components['schemas']['Estimate']
export type Fix = EstimateData['fixes'][number]

/** The finish date, the load it asks for, the target verdict, fixes and the first two weeks (US5, RA-3, RM-7). */
export function EstimatePanel({ estimate: e, onFix, busy }: {
  estimate: EstimateData
  onFix: (fix: Fix) => void
  busy: boolean
}) {
  return (
    <section className="setup__group estimate" aria-live="polite">
      <h2>
        Finish around {formatDate(e.finish_date, { year: true })}
        <BasisBadge basis={e.basis} />
      </h2>
      <p className="estimate__facts">
        About {formatMinutes(e.weekly_load_min)} a week · {e.session_count} study days · {formatMinutes(e.total_minutes)} in all
      </p>
      <p className="setup__hint">
        Starts {formatDate(e.start_date)}. Mission lengths are estimates until your sessions measure them.
      </p>
      {e.target_date && e.achievable && <p>You'll make your target date, {formatDate(e.target_date)}.</p>}
      {e.target_date && e.achievable === false && (
        <>
          <p>That's after your target date, {formatDate(e.target_date)}.</p>
          {e.fixes.length > 0 && (
            <fieldset className="fixes" aria-label="Ways to finish sooner">
              {e.fixes.map((f) => (
                <button key={f.kind + f.label} type="button" className="secondary" disabled={busy} onClick={() => onFix(f)}>
                  {f.label} → finish {formatDate(f.finish_date)}
                </button>
              ))}
            </fieldset>
          )}
        </>
      )}
      <h3 id="first-two-weeks">Your first two weeks</h3>
      <ul className="preview" aria-labelledby="first-two-weeks">
        {e.first_days.map((d) => (
          <li key={d.date} className={d.minutes ? '' : 'is-rest'}>
            <span>{formatDate(d.date)}</span>
            <span>{d.minutes ? `${d.missions.join(', ')} · ${d.minutes} min` : 'rest'}</span>
          </li>
        ))}
      </ul>
    </section>
  )
}
