import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { authApi } from '../auth/dataAccessInterface/authGatewayApi'
import { initialLogoutViewModel } from '../auth/viewModels/authViewModel'
import { LogoutUserInteractor } from '../auth/useCases/logoutUser/logoutUserInteractor'
import { LogoutUserPresenter } from '../auth/useCases/logoutUser/logoutUserPresenter'
import type { AuthUser } from '../entities/types'
import type { ChallengeSummary } from '../entities/types'
import {
  avatarGateway,
  profileGateway,
} from '../profile/dataAccessInterface/profileGatewayApi'
import type { AvatarPickerViewModel } from '../profile/viewModels/avatarPickerViewModel'
import { toAvatarPickerViewModel } from '../profile/viewModels/avatarPickerViewModel'
import type { ProfileViewModel } from '../profile/viewModels/profileViewModel'
import { initialProfileViewModel } from '../profile/viewModels/profileViewModel'
import { LoadUserProfileInteractor } from '../profile/useCases/loadUserProfile/loadUserProfileInteractor'
import { LoadUserProfilePresenter } from '../profile/useCases/loadUserProfile/loadUserProfilePresenter'
import { UpdateAvatarInteractor } from '../profile/useCases/updateAvatar/updateAvatarInteractor'
import { UpdateAvatarPresenter } from '../profile/useCases/updateAvatar/updateAvatarPresenter'
import type { AvatarCatalogViewModel } from '../viewModels/avatarViewModel'
import { toAvatarViewModel } from '../viewModels/avatarViewModel'

interface UseProfileFlowArgs {
  user: AuthUser
  summaries: ChallengeSummary[]
  progressVersion: number
  avatarCatalog: AvatarCatalogViewModel
  onLoggedOut: () => void
  onAvatarUpdated: (avatar: string) => void
  onUnauthorized: () => void
}

interface AvatarSaveState {
  status: 'idle' | 'saving' | 'error'
  message: string
}

export function useProfileFlow({
  user,
  summaries,
  progressVersion,
  avatarCatalog,
  onLoggedOut,
  onAvatarUpdated,
  onUnauthorized,
}: UseProfileFlowArgs): {
  viewModel: ProfileViewModel
  avatarPicker: AvatarPickerViewModel
  selectAvatar: (avatarId: string) => void
  retry: () => void
  logout: () => void
  loggingOut: boolean
  logoutError: string
} {
  const [account] = useState(user)
  const [viewModel, setViewModel] = useState(() =>
    initialProfileViewModel(account),
  )
  const applyProfileViewModel = useCallback((next: ProfileViewModel) => {
    setViewModel((current) =>
      next.status === 'error'
        ? { ...next, avatarId: current.avatarId, avatar: current.avatar }
        : next,
    )
  }, [])
  const [attempt, setAttempt] = useState(0)
  const [logoutViewModel, setLogoutViewModel] = useState(initialLogoutViewModel)
  const [avatarSave, setAvatarSave] = useState<AvatarSaveState>({
    status: 'idle',
    message: '',
  })
  const avatarRequest = useRef<AbortController | null>(null)

  const viewModelWithAvatar = useMemo(
    () => ({
      ...viewModel,
      avatar: toAvatarViewModel(viewModel.avatarId, avatarCatalog),
    }),
    [viewModel, avatarCatalog],
  )

  const avatarPicker = useMemo(
    () =>
      toAvatarPickerViewModel({
        catalog: avatarCatalog,
        selectedAvatarId: viewModelWithAvatar.avatarId,
        saveStatus: avatarSave.status,
        saveMessage: avatarSave.message,
      }),
    [avatarCatalog, viewModelWithAvatar.avatarId, avatarSave],
  )

  const interactor = useMemo(
    () =>
      new LoadUserProfileInteractor(
        profileGateway,
        new LoadUserProfilePresenter(applyProfileViewModel, account),
      ),
    [account, applyProfileViewModel],
  )

  const updateAvatarUseCase = useMemo(
    () =>
      new UpdateAvatarInteractor(
        avatarGateway,
        new UpdateAvatarPresenter((result) => {
          if (result.status === 'ready' && result.avatarId) {
            const avatarId = result.avatarId
            setViewModel((current) => ({
              ...current,
              avatarId,
              avatar: toAvatarViewModel(avatarId, avatarCatalog),
            }))
            setAvatarSave({ status: 'idle', message: '' })
            onAvatarUpdated(avatarId)
            return
          }
          setAvatarSave({ status: 'error', message: result.message })
          if (result.reason === 'unauthorized') onUnauthorized()
        }),
      ),
    [avatarCatalog, onAvatarUpdated, onUnauthorized],
  )

  const logoutUseCase = useMemo(
    () =>
      new LogoutUserInteractor(
        authApi,
        new LogoutUserPresenter((nextViewModel) => {
          setLogoutViewModel(nextViewModel)
          if (nextViewModel.status === 'ready') onLoggedOut()
        }),
      ),
    [onLoggedOut],
  )

  useEffect(() => {
    const controller = new AbortController()
    void interactor.execute({
      userId: account.id,
      summaries,
      signal: controller.signal,
    })
    return () => controller.abort()
  }, [interactor, account.id, summaries, progressVersion, attempt])

  useEffect(() => () => avatarRequest.current?.abort(), [])

  const selectAvatar = (avatarId: string) => {
    if (avatarCatalog.status !== 'ready' || avatarSave.status === 'saving') {
      return
    }
    if (
      avatarId === viewModelWithAvatar.avatarId &&
      avatarSave.status !== 'error'
    ) {
      return
    }
    avatarRequest.current?.abort()
    const controller = new AbortController()
    avatarRequest.current = controller
    setAvatarSave({ status: 'saving', message: '' })
    void updateAvatarUseCase.execute({
      username: account.username,
      avatarId,
      signal: controller.signal,
    })
  }

  return {
    viewModel: viewModelWithAvatar,
    avatarPicker,
    selectAvatar,
    retry: () => setAttempt((value) => value + 1),
    logout: () => {
      setLogoutViewModel({ status: 'pending', message: '' })
      void logoutUseCase.execute({})
    },
    loggingOut: logoutViewModel.status === 'pending',
    logoutError:
      logoutViewModel.status === 'error' ? logoutViewModel.message : '',
  }
}
