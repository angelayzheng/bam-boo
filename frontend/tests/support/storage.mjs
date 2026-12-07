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

export function memoryAttemptStorage(initial = {}) {
  const values = new Map(Object.entries(initial))
  const cleared = []
  return {
    cleared,
    load: (slug) => values.get(slug) ?? null,
    save: (slug, attemptId) => values.set(slug, attemptId),
    clear: (slug) => {
      cleared.push(slug)
      values.delete(slug)
    },
  }
}

export function memoryResultStorage(initial = null) {
  const storage = { value: initial, saves: [], clears: 0 }
  storage.load = () => storage.value
  storage.save = (next) => {
    storage.value = next
    storage.saves.push(next)
  }
  storage.clear = () => {
    storage.value = null
    storage.clears += 1
  }
  return storage
}
