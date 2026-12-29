import { createContext, useCallback, useContext, useMemo, useRef, useState, type ReactNode } from 'react'
import './Toaster.css'

type Toast = { id: number; message: string }
type ToastApi = { error: (message: string) => void }

const ToastContext = createContext<ToastApi | null>(null)
const SHOW_MS = 6000

export function ToastProvider({ children }: { children: ReactNode }) {
  const [toasts, setToasts] = useState<Toast[]>([])
  const nextId = useRef(1)

  const dismiss = useCallback((id: number) => setToasts((all) => all.filter((t) => t.id !== id)), [])
  const error = useCallback(
    (message: string) => {
      const id = nextId.current++
      // the same message twice in a row is shown once
      setToasts((all) => (all.some((t) => t.message === message) ? all : [...all, { id, message }]))
      setTimeout(() => dismiss(id), SHOW_MS)
    },
    [dismiss],
  )
  const api = useMemo(() => ({ error }), [error])

  return (
    <ToastContext.Provider value={api}>
      {children}
      <div className="toasts">
        {toasts.map((t) => (
          <div key={t.id} role="alert" className="toast">
            <span>{t.message}</span>
            <button type="button" aria-label="Dismiss" onClick={() => dismiss(t.id)}>
              ×
            </button>
          </div>
        ))}
      </div>
    </ToastContext.Provider>
  )
}

export function useToast(): ToastApi {
  const api = useContext(ToastContext)
  if (!api) throw new Error('useToast must be used inside <ToastProvider>')
  return api
}
