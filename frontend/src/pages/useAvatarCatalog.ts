import { useEffect, useMemo, useState } from 'react'
import { avatarCatalogApi } from '../avatar/dataAccessInterface/avatarCatalogApi.ts'
import type { AvatarCatalogViewModel } from '../viewModels/avatarViewModel.ts'
import { initialAvatarCatalogViewModel } from '../viewModels/avatarViewModel.ts'
import { LoadAvatarCatalogInteractor } from '../avatar/useCases/loadAvatarCatalog/loadAvatarCatalogInteractor.ts'
import { LoadAvatarCatalogPresenter } from '../avatar/useCases/loadAvatarCatalog/loadAvatarCatalogPresenter.ts'

export function useAvatarCatalog(): {
  viewModel: AvatarCatalogViewModel
  retry: () => void
} {
  const [viewModel, setViewModel] = useState(initialAvatarCatalogViewModel)
  const [attempt, setAttempt] = useState(0)

  const interactor = useMemo(
    () =>
      new LoadAvatarCatalogInteractor(
        avatarCatalogApi,
        new LoadAvatarCatalogPresenter(setViewModel),
      ),
    [],
  )

  useEffect(() => {
    const controller = new AbortController()
    void interactor.execute({ signal: controller.signal })
    return () => controller.abort()
  }, [interactor, attempt])

  return {
    viewModel,
    retry: () => {
      setViewModel(initialAvatarCatalogViewModel())
      setAttempt((value) => value + 1)
    },
  }
}
