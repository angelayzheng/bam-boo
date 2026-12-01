import Avatar from '../../components/avatar'
import type { AvatarViewModel } from '../../viewModels/avatarViewModel'

interface AccountDetailsProps {
  username: string
  email: string
  avatar: AvatarViewModel
}

export default function AccountDetails({
  username,
  email,
  avatar,
}: AccountDetailsProps) {
  return (
    <section
      aria-label="Account details"
      className="shadow-card flex items-center gap-5 rounded-2xl bg-white/60 p-6"
    >
      <Avatar avatar={avatar} className="size-20 rounded-2xl" />
      <div className="min-w-0">
        <h2 className="text-2xl font-bold break-words">{username}</h2>
        <p className="mt-1 text-base break-words text-black/60">
          {email || 'No email provided'}
        </p>
      </div>
    </section>
  )
}
