import './components.css'

/** Every duration says whether it is a guess or measured (IN-9). Until sessions measure it, it's estimated. */
export function BasisBadge({ basis = 'estimated' }: { basis?: 'estimated' | 'mixed' | 'measured' }) {
  return <span className={`badge badge--${basis}`}>{basis}</span>
}
