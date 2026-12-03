import Avatar from '../../components/avatar'
import type { AvatarPickerViewModel } from '../viewModels/avatarPickerViewModel'

interface AvatarPickerProps {
  viewModel: AvatarPickerViewModel
  onSelect: (avatarId: string) => void
  onRetryCatalog?: () => void
}

export default function AvatarPicker({
  viewModel,
  onSelect,
  onRetryCatalog,
}: AvatarPickerProps) {
  const busy = viewModel.status === 'saving'
  return (
    <section
      aria-labelledby="avatar-picker-heading"
      aria-busy={busy}
      className="shadow-card mt-6 rounded-2xl bg-white/60 p-6"
    >
      <h2 id="avatar-picker-heading" className="text-2xl font-bold">
        Choose your avatar
      </h2>

      {viewModel.options.length > 0 && (
        <div className="mt-5 grid grid-cols-3 gap-3 sm:grid-cols-6">
          {viewModel.options.map((option) => {
            const selected = option.id === viewModel.selectedAvatarId
            return (
              <button
                key={option.id}
                type="button"
                aria-label={`${option.label} avatar`}
                aria-pressed={selected}
                disabled={busy}
                onClick={() => option.id && onSelect(option.id)}
                className={`focus-visible:outline-green-dark flex flex-col items-center gap-2 rounded-xl p-3 transition focus-visible:outline-2 focus-visible:outline-offset-2 disabled:cursor-wait disabled:opacity-60 ${
                  selected
                    ? 'shadow-card bg-green-pale/70'
                    : 'bg-green-pale/30 hover:bg-green-pale/50'
                }`}
              >
                <Avatar
                  avatar={option}
                  className="size-14 rounded-xl"
                  decorative
                />
                <span className="text-sm font-semibold">{option.label}</span>
              </button>
            )
          })}
        </div>
      )}

      <div className="mt-3 min-h-6 text-base text-black/60" aria-live="polite">
        {viewModel.status === 'loading' && (
          <p role="status">Loading avatars…</p>
        )}
        {viewModel.status === 'saving' && (
          <p role="status">Saving your avatar…</p>
        )}
      </div>

      {viewModel.status === 'error' && (
        <div
          role="alert"
          className="mt-3 rounded-xl bg-red-50 p-3 text-base text-red-800"
        >
          <p>{viewModel.message}</p>
          {viewModel.canRetryCatalog && onRetryCatalog && (
            <button
              type="button"
              onClick={onRetryCatalog}
              className="text-green-dark mt-2 font-semibold underline underline-offset-4 transition hover:text-black"
            >
              Retry avatars
            </button>
          )}
        </div>
      )}
    </section>
  )
}
