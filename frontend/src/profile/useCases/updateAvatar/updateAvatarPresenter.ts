import type { AvatarUpdateViewModel } from '../../viewModels/avatarPickerViewModel.ts'
import { toAvatarUpdateViewModel } from '../../viewModels/avatarPickerViewModel.ts'
import type {
  UpdateAvatarOutputBoundary,
  UpdateAvatarOutputData,
} from './updateAvatarBoundaries.ts'

export class UpdateAvatarPresenter implements UpdateAvatarOutputBoundary {
  private readonly onChange: (viewModel: AvatarUpdateViewModel) => void

  constructor(onChange: (viewModel: AvatarUpdateViewModel) => void) {
    this.onChange = onChange
  }

  present(output: UpdateAvatarOutputData): void {
    this.onChange(toAvatarUpdateViewModel(output))
  }
}
