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
  const label = avatar.label === 'Avatar' ? 'Default' : avatar.label
  return (
    <img
      src={avatar.assetUrl ?? fallbackAvatar}
      alt={decorative ? '' : `${label} avatar`}
      aria-hidden={decorative || undefined}
      draggable={false}
      className={`shrink-0 object-cover ${className}`}
    />
  )
}
