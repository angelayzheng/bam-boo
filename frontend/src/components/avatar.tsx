import fallbackAvatar from '../assets/avatarFallback.svg'
import type { AvatarViewModel } from '../viewModels/avatarViewModel'

interface AvatarProps {
  avatar: AvatarViewModel
  className?: string
  decorative?: boolean
}

export default function Avatar({
  avatar,
  className = 'size-10',
  decorative = false,
}: AvatarProps) {
  return (
    <img
      src={avatar.assetUrl ?? fallbackAvatar}
      alt={decorative ? '' : `${avatar.label} avatar`}
      aria-hidden={decorative || undefined}
      draggable={false}
      width={64}
      height={64}
      className={`shrink-0 object-cover ${className}`}
    />
  )
}
