export const challenge = {
  name: 'Forgot Password x3',
  slug: 'forgot-password-x3',
  challenge_date: '2026-10-15',
  difficulty: 1,
  category: 'account',
}

export const turn = (id, type, text = id) => ({
  id,
  type,
  transcriptUrl: `/media/${id}.txt`,
  audioUrl: `/media/${id}.mp3`,
  text,
})

export const choice = (id, choiceId) => ({
  ...turn(id, 'response'),
  choiceId,
})

export const opening = turn('c1', 'question', 'Customer opening')

export const snapshot = (overrides = {}) => ({
  attemptId: 'attempt-1',
  stage: 'tone',
  challenge,
  opening,
  conversation: [],
  choices: [],
  toneCorrect: null,
  toneTime: null,
  toneSpeedCorrect: null,
  toneSimilarity: null,
  actionCorrect: null,
  score: null,
  requiredAction: null,
  completedAt: null,
  ...overrides,
})

export const conversationSnapshot = (overrides = {}) =>
  snapshot({
    stage: 'conversation',
    conversation: [turn('c1', 'question')],
    choices: [choice('a1', '0')],
    toneCorrect: true,
    toneTime: 4,
    toneSpeedCorrect: true,
    toneSimilarity: 0.8,
    ...overrides,
  })

export const actionSnapshot = (overrides = {}) =>
  snapshot({
    stage: 'action',
    conversation: [turn('c1', 'question'), turn('a1', 'response')],
    choices: [],
    toneCorrect: true,
    toneTime: 6,
    toneSpeedCorrect: true,
    toneSimilarity: 0.8,
    ...overrides,
  })

export const completedSnapshot = (overrides = {}) =>
  actionSnapshot({
    stage: 'completed',
    actionCorrect: true,
    score: 3,
    requiredAction: 'reset password',
    completedAt: '2026-11-11T12:00:00+00:00',
    ...overrides,
  })

export const result = (overrides = {}) => ({
  attemptId: 'attempt-1',
  challenge,
  completedAt: '2026-10-29T01:23:45+00:00',
  toneCorrect: true,
  toneTime: 8,
  toneSpeedCorrect: true,
  toneSimilarity: 0.8,
  actionCorrect: true,
  score: 3,
  requiredAction: 'reset password',
  userId: 7,
  saved: true,
  ...overrides,
})

export const claimableResult = (overrides = {}) =>
  result({ userId: null, saved: false, ...overrides })

export const user = {
  id: 7,
  username: 'ada',
  email: 'ada@example.com',
  avatar: 'summer',
}
