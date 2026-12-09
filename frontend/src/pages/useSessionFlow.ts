import { useCallback, useEffect, useMemo, useState } from 'react'
import type { Dispatch, SetStateAction } from 'react'
import { authApi } from '../auth/dataAccessInterface/authGatewayApi'
import { RestoreSessionInteractor } from '../auth/useCases/restoreSession/restoreSessionInteractor'
import { RestoreSessionPresenter } from '../auth/useCases/restoreSession/restoreSessionPresenter'
import type { AuthUser } from '../entities/types'

export interface SessionFlow {
  user: AuthUser | null
  setUser: Dispatch<SetStateAction<AuthUser | null>>
  loading: boolean
  error: string
  clearError: () => void
  retry: () => void
}

export function useSessionFlow(): SessionFlow {
  const [user, setUser] = useState<AuthUser | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [attempt, setAttempt] = useState(0)

  const restoreSession = useMemo(
    () =>
      new RestoreSessionInteractor(
        authApi,
        new RestoreSessionPresenter((viewModel) => {
          if (viewModel.status === 'error') {
            setError(viewModel.message)
            setLoading(false)
            return
          }
          setUser(viewModel.user)
          setError('')
          setLoading(false)
        }),
      ),
    [],
  )

  useEffect(() => {
    const controller = new AbortController()
    void restoreSession.execute({ signal: controller.signal })
    return () => controller.abort()
  }, [restoreSession, attempt])

  const clearError = useCallback(() => setError(''), [])
  const retry = useCallback(() => {
    setError('')
    setLoading(true)
    setAttempt((value) => value + 1)
  }, [])

  return { user, setUser, loading, error, clearError, retry }
}
