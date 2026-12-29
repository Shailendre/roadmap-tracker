import { act, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'
import { ToastProvider, useToast } from './Toaster'

function Trigger() {
  const toast = useToast()
  return <button onClick={() => toast.error('Could not save')}>go</button>
}

describe('error toasts (T027)', () => {
  it('shows an error as an alert, dismissable', async () => {
    render(
      <ToastProvider>
        <Trigger />
      </ToastProvider>,
    )
    await userEvent.click(screen.getByRole('button', { name: 'go' }))
    expect(screen.getByRole('alert')).toHaveTextContent('Could not save')
    await userEvent.click(screen.getByRole('button', { name: /dismiss/i }))
    expect(screen.queryByRole('alert')).toBeNull()
  })

  it('disappears on its own', () => {
    vi.useFakeTimers()
    try {
      render(
        <ToastProvider>
          <Trigger />
        </ToastProvider>,
      )
      act(() => screen.getByRole('button', { name: 'go' }).click())
      expect(screen.getByRole('alert')).toBeVisible()
      act(() => vi.advanceTimersByTime(8000))
      expect(screen.queryByRole('alert')).toBeNull()
    } finally {
      vi.useRealTimers()
    }
  })
})
