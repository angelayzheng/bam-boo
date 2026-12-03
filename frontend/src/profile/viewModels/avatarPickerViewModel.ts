import type { AvatarUpdateFailureReason } from '../boundaries/dataAccessInterfaces.ts'
import type { UpdateAvatarOutputData } from '../useCases/updateAvatar/updateAvatarBoundaries.ts'
import type {
  AvatarCatalogViewModel,
  AvatarViewModel,
} from '../../viewModels/avatarViewModel.ts'
import { toAvatarOptionsViewModel } from '../../viewModels/avatarViewModel.ts'

export interface AvatarPickerViewModel {
  status: 'loading' | 'idle' | 'saving' | 'error'
  selectedAvatarId: string
  options: AvatarViewModel[]
  message: string
  canRetryCatalog: boolean
}

export interface AvatarUpdateViewModel {
  status: 'ready' | 'error'
  avatarId: string | null
  reason: AvatarUpdateFailureReason | null
  message: string
}

export function toAvatarUpdateViewModel(
  output: UpdateAvatarOutputData,
): AvatarUpdateViewModel {
  return output.status === 'ready'
    ? {
        status: 'ready',
        avatarId: output.avatar,
        reason: null,
        message: '',
      }
    : {
        status: 'error',
        avatarId: null,
        reason: output.reason,
        message: output.message,
      }
}

export function toAvatarPickerViewModel({
  catalog,
  selectedAvatarId,
  saveStatus,
  saveMessage,
}: {
  catalog: AvatarCatalogViewModel
  selectedAvatarId: string
  saveStatus: 'idle' | 'saving' | 'error'
  saveMessage: string
}): AvatarPickerViewModel {
  const options = toAvatarOptionsViewModel(catalog)
  if (saveStatus === 'saving') {
    return {
      status: 'saving',
      selectedAvatarId,
      options,
      message: '',
      canRetryCatalog: false,
    }
  }
  if (saveStatus === 'error') {
    return {
      status: 'error',
      selectedAvatarId,
      options,
      message: saveMessage,
      canRetryCatalog: false,
    }
  }
  if (catalog.status === 'loading') {
    return {
      status: 'loading',
      selectedAvatarId,
      options: [],
      message: '',
      canRetryCatalog: false,
    }
  }
  if (catalog.status === 'error') {
    return {
      status: 'error',
      selectedAvatarId,
      options: [],
      message: catalog.message,
      canRetryCatalog: true,
    }
  }
  return {
    status: 'idle',
    selectedAvatarId,
    options,
    message: '',
    canRetryCatalog: false,
  }
}
