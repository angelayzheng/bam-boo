export function mockSessionStorage(t, { fail = false } = {}) {
  const values = new Map()
  const originalWindow = globalThis.window
  globalThis.window = {
    sessionStorage: {
      getItem: (key) => {
        if (fail) throw new Error('unavailable')
        return values.get(key) ?? null
      },
      setItem: (key, value) => {
        if (fail) throw new Error('unavailable')
        values.set(key, value)
      },
      removeItem: (key) => {
        if (fail) throw new Error('unavailable')
        values.delete(key)
      },
    },
  }
  t.after(() => {
    globalThis.window = originalWindow
  })
  return values
}
