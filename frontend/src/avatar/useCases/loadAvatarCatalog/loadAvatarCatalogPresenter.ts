import type { AvatarCatalogViewModel } from '../../../viewModels/avatarViewModel.ts'
import {
  errorAvatarCatalogViewModel,
  toAvatarCatalogViewModel,
} from '../../../viewModels/avatarViewModel.ts'
import type {
  LoadAvatarCatalogOutputBoundary,
  LoadAvatarCatalogOutputData,
} from './loadAvatarCatalogBoundaries.ts'

export class LoadAvatarCatalogPresenter implements LoadAvatarCatalogOutputBoundary {
  private readonly onChange: (viewModel: AvatarCatalogViewModel) => void

  constructor(onChange: (viewModel: AvatarCatalogViewModel) => void) {
    this.onChange = onChange
  }

  present(output: LoadAvatarCatalogOutputData): void {
    this.onChange(
      output.status === 'error'
        ? errorAvatarCatalogViewModel(output.message)
        : toAvatarCatalogViewModel(output.catalog),
    )
  }
}
