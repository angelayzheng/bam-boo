import { expect, test } from '@playwright/test'
import { existsSync, readdirSync, readFileSync } from 'node:fs'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

interface UseCaseMap {
  backend: Record<string, string[]>
  frontend: Record<string, string[]>
  excluded: {
    backend: Record<string, string>
    frontend: Record<string, string>
  }
}

const here = dirname(fileURLToPath(import.meta.url))
const e2eDir = resolve(here, '..')
const repoRoot = resolve(e2eDir, '../..')
const map = JSON.parse(
  readFileSync(join(e2eDir, 'use-case-map.json'), 'utf8'),
) as UseCaseMap

function directories(path: string): string[] {
  if (!existsSync(path)) return []
  return readdirSync(path, { withFileTypes: true })
    .filter((entry) => entry.isDirectory() && entry.name !== '__pycache__')
    .map((entry) => entry.name)
}

function backendUseCases(): string[] {
  const root = join(repoRoot, 'backend')
  return directories(root)
    .filter((app) => existsSync(join(root, app, 'useCases')))
    .flatMap((app) =>
      directories(join(root, app, 'useCases')).map(
        (useCase) => `${app}/${useCase}`,
      ),
    )
}

function frontendUseCases(): string[] {
  const root = join(repoRoot, 'frontend', 'src')
  return directories(root)
    .filter((feature) => existsSync(join(root, feature, 'useCases')))
    .flatMap((feature) =>
      directories(join(root, feature, 'useCases')).map(
        (useCase) => `${feature}/${useCase}`,
      ),
    )
}

function expectCovered(
  area: 'backend' | 'frontend',
  discovered: string[],
): void {
  const mapped = Object.keys(map[area])
  const excluded = Object.keys(map.excluded[area])
  const documented = new Set([...mapped, ...excluded])

  const missing = discovered.filter((key) => !documented.has(key))
  const stale = [...documented].filter((key) => !discovered.includes(key))

  expect(missing, `Unmapped ${area} use cases`).toEqual([])
  expect(stale, `Stale ${area} use-case mappings`).toEqual([])
}

test('every backend use case has an E2E mapping or a documented exclusion', () => {
  expectCovered('backend', backendUseCases())
})

test('every frontend use case has an E2E mapping or a documented exclusion', () => {
  expectCovered('frontend', frontendUseCases())
})

test('every mapped spec file exists', () => {
  const specs = [
    ...Object.values(map.backend).flat(),
    ...Object.values(map.frontend).flat(),
  ]
  const missing = specs.filter((spec) => !existsSync(join(e2eDir, spec)))
  expect(missing).toEqual([])
})
