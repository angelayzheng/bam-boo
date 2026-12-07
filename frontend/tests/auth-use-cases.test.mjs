import assert from 'node:assert/strict'
import test from 'node:test'
import {
  buildCredentials,
  passwordsMatch,
} from '../src/entities/authCredentials.ts'
import { AuthenticateUserInteractor } from '../src/auth/useCases/authenticateUser/authenticateUserInteractor.ts'
import { LoadSignupGroupsInteractor } from '../src/auth/useCases/loadSignupGroups/loadSignupGroupsInteractor.ts'
import { LogoutUserInteractor } from '../src/auth/useCases/logoutUser/logoutUserInteractor.ts'
import { RestoreSessionInteractor } from '../src/auth/useCases/restoreSession/restoreSessionInteractor.ts'

const user = {
  id: 7,
  username: 'ada',
  email: 'ada@example.com',
  avatar: 'summer',
}
const credentials = { username: 'ada', password: 'secret' }
const signal = () => new AbortController().signal
const recorder = () => {
  const outputs = []
  return { outputs, boundary: { present: (output) => outputs.push(output) } }
}

// prettier-ignore
test('credentials validate confirmation and normalize login and signup fields', () => {
  const values = { username: ' ada ', email: ' ada@example.com ', password: 'secret', confirmation: 'secret', groupId: '3' }
  assert.equal(passwordsMatch('a', 'a'), true)
  assert.equal(passwordsMatch('a', 'b'), false)
  assert.deepEqual(buildCredentials({ ...values, mode: 'login' }), { username: 'ada', password: 'secret' })
  assert.deepEqual(buildCredentials({ ...values, mode: 'signup' }), { username: 'ada', password: 'secret', email: 'ada@example.com', group_id: 3 })
})

// prettier-ignore
test('restoreSession presents accounts, anonymous sessions, and failures', async () => {
  const cases = [[user, { status: 'ready', user }], [null, { status: 'ready', user: null }], [new Error('session unavailable'), { status: 'error', message: 'session unavailable' }]]
  for (const [result, expected] of cases) {
    const { outputs, boundary } = recorder()
    const gateway = { async restoreSession() { if (result instanceof Error) throw result; return result } }
    await new RestoreSessionInteractor(gateway, boundary).execute({ signal: signal() })
    assert.deepEqual(outputs, [expected])
  }
})

// prettier-ignore
test('authenticateUser forwards input and reports failures', async () => {
  const success = recorder()
  const controller = new AbortController()
  const calls = []
  await new AuthenticateUserInteractor({ async authenticate(action, forwarded, requestSignal) { calls.push({ action, credentials: forwarded, signal: requestSignal }); return user } }, success.boundary).execute({ action: 'signup', credentials, signal: controller.signal })
  assert.deepEqual(calls, [{ action: 'signup', credentials, signal: controller.signal }])
  assert.deepEqual(success.outputs, [{ status: 'ready', user }])
  const failure = recorder()
  await new AuthenticateUserInteractor({ async authenticate() { throw new Error('Invalid username or password.') } }, failure.boundary).execute({ action: 'login', credentials, signal: signal() })
  assert.deepEqual(failure.outputs, [{ status: 'error', message: 'Invalid username or password.' }])
})

// prettier-ignore
test('auth interactors skip already-aborted requests', async () => {
  const controller = new AbortController(); controller.abort()
  const fail = () => assert.fail('gateway should not run')
  const cases = [[RestoreSessionInteractor, { restoreSession: fail }, { signal: controller.signal }], [AuthenticateUserInteractor, { authenticate: fail }, { action: 'login', credentials, signal: controller.signal }], [LogoutUserInteractor, { logout: fail }, { signal: controller.signal }], [LoadSignupGroupsInteractor, { loadGroups: fail }, { signal: controller.signal }]]
  for (const [Interactor, gateway, input] of cases) {
    const { outputs, boundary } = recorder()
    await new Interactor(gateway, boundary).execute(input)
    assert.equal(outputs.length, 0)
  }
})

// prettier-ignore
test('logoutUser reports success and failure', async () => {
  const cases = [[{ async logout() {} }, { status: 'ready' }], [{ async logout() { throw new Error('logout unavailable') } }, { status: 'error', message: 'logout unavailable' }]]
  for (const [gateway, expected] of cases) {
    const { outputs, boundary } = recorder()
    await new LogoutUserInteractor(gateway, boundary).execute({})
    assert.deepEqual(outputs, [expected])
  }
})

// prettier-ignore
test('loadSignupGroups presents groups and failures', async () => {
  const cases = [[[{ id: 3, name: 'Alpha team' }], { status: 'ready', groups: [{ id: 3, name: 'Alpha team' }] }], [new Error('groups unavailable'), { status: 'error', message: 'groups unavailable' }]]
  for (const [result, expected] of cases) {
    const { outputs, boundary } = recorder()
    const gateway = { async loadGroups() { if (result instanceof Error) throw result; return result } }
    await new LoadSignupGroupsInteractor(gateway, boundary).execute({ signal: signal() })
    assert.deepEqual(outputs, [expected])
  }
})
