type ConnectionNoticeProps = {
  summariesError?: string | null
  authError: string
  connecting: boolean
  onRetry: () => void
}

function noticeMessage(
  summariesError: string | null | undefined,
  authError: string,
): string {
  if (summariesError && authError) {
    return 'Make sure the Django backend is running to load recordings and account details.'
  }
  if (summariesError) return summariesError
  if (authError) {
    return 'Account services are unavailable. Make sure the Django backend is running.'
  }
  return 'Connecting to recordings and account services…'
}

export default function ConnectionNotice({
  summariesError,
  authError,
  connecting,
  onRetry,
}: ConnectionNoticeProps) {
  const failed = Boolean(summariesError || authError)
  return (
    <div
      role="status"
      className="mb-6 flex flex-wrap items-center justify-between gap-2 rounded-xl bg-slate-100 px-4 py-3 text-xs leading-relaxed text-slate-600"
    >
      <p>{noticeMessage(summariesError, authError)}</p>
      {failed && (
        <button
          type="button"
          disabled={connecting}
          onClick={onRetry}
          className="shrink-0 font-semibold text-[#176d59] underline underline-offset-4 disabled:opacity-50"
        >
          {connecting ? 'Connecting…' : 'Retry connection'}
        </button>
      )}
    </div>
  )
}
