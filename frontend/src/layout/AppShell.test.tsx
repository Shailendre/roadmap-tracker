import { render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { describe, expect, it } from 'vitest'
import { AppShell } from './AppShell'

describe('AppShell (T002)', () => {
  it('shows the app name and the primary navigation', () => {
    render(
      <MemoryRouter>
        <AppShell>
          <p>content</p>
        </AppShell>
      </MemoryRouter>,
    )
    expect(screen.getByRole('banner')).toHaveTextContent('Learning Tracker')
    const nav = screen.getByRole('navigation', { name: /primary/i })
    for (const label of ['Today', 'Journal', 'Roadmaps', 'Settings']) {
      expect(nav).toHaveTextContent(label)
    }
    expect(screen.getByRole('main')).toHaveTextContent('content')
  })
})
