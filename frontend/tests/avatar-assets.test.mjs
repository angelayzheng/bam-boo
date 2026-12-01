import assert from 'node:assert/strict'
import test from 'node:test'
import { existsSync, readdirSync } from 'node:fs'
import { fileURLToPath } from 'node:url'

const assets = fileURLToPath(new URL('../src/assets/', import.meta.url))
const avatarFeature = fileURLToPath(new URL('../src/avatar/', import.meta.url))

test('the local fallback avatar asset exists', () => {
  assert.equal(existsSync(`${assets}avatarFallback.svg`), true)
})

test('the frontend avatar slice contains no bundled avatar catalog assets', () => {
  const files = readdirSync(avatarFeature, { recursive: true })
  assert.equal(
    files.some((value) => String(value).endsWith('.svg')),
    false,
  )
})
