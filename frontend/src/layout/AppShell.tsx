import type { ReactNode } from 'react'
import { NavLink } from 'react-router-dom'
import './AppShell.css'

const NAV = [
  { to: '/', label: 'Today' },
  { to: '/journal', label: 'Journal' },
  { to: '/roadmaps', label: 'Roadmaps' },
  { to: '/settings', label: 'Settings' },
] as const

/** Mobile-first shell: header on top, content, and a bottom tab bar (top bar on wide screens). */
export function AppShell({ children }: { children: ReactNode }) {
  return (
    <div className="shell">
      <header className="shell__header">
        <span className="shell__brand">Learning Tracker</span>
      </header>
      <main className="shell__main">{children}</main>
      <nav className="shell__nav" aria-label="Primary">
        {NAV.map((item) => (
          <NavLink
            key={item.to}
            to={item.to}
            end={item.to === '/'}
            className={({ isActive }) => (isActive ? 'shell__link is-active' : 'shell__link')}
          >
            {item.label}
          </NavLink>
        ))}
      </nav>
    </div>
  )
}
