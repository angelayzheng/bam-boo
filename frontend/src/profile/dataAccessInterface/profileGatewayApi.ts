import type {
  AvatarGateway,
  AvatarUpdateResult,
  ProfileGateway,
  UserProfileData,
} from '../boundaries/dataAccessInterfaces'
import { AvatarUpdateError } from '../boundaries/dataAccessInterfaces.ts'
import { ApiError, postJson } from '../../dataAccessInterface/httpClient.ts'

const avatarSaveFallback = 'Could not save your avatar.'

function isScoreRecord(value: unknown): value is Record<string, number> {
  if (typeof value !== 'object' || value === null || Array.isArray(value)) {
    return false
  }
  return Object.values(value).every(
    (score) => typeof score === 'number' && Number.isFinite(score),
  )
}

function parseProfile(value: unknown): UserProfileData {
  if (typeof value !== 'object' || value === null) {
    throw new Error('Your profile returned an unexpected format.')
  }
  const record = value as {
    user_id?: unknown
    username?: unknown
    avatar?: unknown
    total_score?: unknown
    completed_challenges?: unknown
    scores?: unknown
  }
  if (
    typeof record.user_id !== 'number' ||
    typeof record.username !== 'string' ||
    typeof record.avatar !== 'string' ||
    typeof record.total_score !== 'number' ||
    !Number.isFinite(record.total_score) ||
    typeof record.completed_challenges !== 'number' ||
    !isScoreRecord(record.scores)
  ) {
    throw new Error('Your profile returned an unexpected format.')
  }
  return {
    userId: record.user_id,
    username: record.username,
    avatar: record.avatar,
    totalScore: record.total_score,
    completedChallenges: record.completed_challenges,
    scores: record.scores,
  }
}

async function loadProfile(
  userId: number,
  signal: AbortSignal,
): Promise<UserProfileData> {
  const response = await fetch(`/api/users/${userId}/profile/`, {
    credentials: 'same-origin',
    cache: 'no-store',
    signal,
  })
  if (
    !response.ok ||
    !response.headers.get('content-type')?.includes('application/json')
  ) {
    throw new Error(
      'Could not load your profile. Check that the Django backend is running.',
    )
  }
  return parseProfile(await response.json())
}

export const profileGateway: ProfileGateway = {
  loadProfile,
}

function parseUpdatedAvatar(value: unknown): AvatarUpdateResult {
  if (typeof value !== 'object' || value === null) {
    throw new AvatarUpdateError(
      'Your profile returned an unexpected format.',
      'failed',
    )
  }
  const record = value as { avatar?: unknown }
  if (typeof record.avatar !== 'string' || !record.avatar) {
    throw new AvatarUpdateError(
      'Your profile returned an unexpected format.',
      'failed',
    )
  }
  return { avatar: record.avatar }
}

async function updateAvatar(
  username: string,
  avatarId: string,
  signal: AbortSignal,
): Promise<AvatarUpdateResult> {
  try {
    const data = await postJson<unknown>(
      `/api/users/${encodeURIComponent(username)}/`,
      { avatar: avatarId },
      signal,
      avatarSaveFallback,
    )
    return parseUpdatedAvatar(data)
  } catch (error) {
    if (error instanceof AvatarUpdateError) throw error
    if (error instanceof ApiError) {
      const reason =
        error.status === 401
          ? 'unauthorized'
          : error.status === 403
            ? 'forbidden'
            : error.status === 400
              ? 'invalid'
              : 'failed'
      throw new AvatarUpdateError(error.message, reason)
    }
    throw new AvatarUpdateError(
      error instanceof Error ? error.message : avatarSaveFallback,
      'failed',
    )
  }
}

export const avatarGateway: AvatarGateway = {
  updateAvatar,
}
