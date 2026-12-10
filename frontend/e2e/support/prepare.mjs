import { execFileSync } from 'node:child_process'
import { existsSync, mkdirSync, readFileSync, rmSync } from 'node:fs'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const supportDir = dirname(fileURLToPath(import.meta.url))
const repoRoot = resolve(supportDir, '../../..')
const backendDir = join(repoRoot, 'backend')
const e2eRoot = join(backendDir, '.e2e')
const e2eDate = JSON.parse(
  readFileSync(new URL('./e2e-date.json', import.meta.url), 'utf8'),
)

function resolvePython() {
  if (process.env.BAMBOO_PYTHON) return process.env.BAMBOO_PYTHON
  const venvPython = join(backendDir, '.venv', 'bin', 'python')
  if (existsSync(venvPython)) return venvPython
  return process.platform === 'win32' ? 'python' : 'python3'
}

const python = resolvePython()
const env = {
  ...process.env,
  DJANGO_SETTINGS_MODULE: 'config.e2e',
  BAMBOO_E2E_ROOT: e2eRoot,
  BAMBOO_E2E_DB: join(e2eRoot, 'db.sqlite3'),
  BAMBOO_E2E_MEDIA_ROOT: join(e2eRoot, 'media'),
  BAMBOO_E2E_TODAY: e2eDate.today,
  PYTHONPATH: backendDir,
}

function run(args) {
  console.log(`\n$ ${python} ${args.join(' ')}`)
  execFileSync(python, args, { cwd: backendDir, env, stdio: 'inherit' })
}

rmSync(e2eRoot, { recursive: true, force: true })
mkdirSync(e2eRoot, { recursive: true })

run(['manage.py', 'migrate', '--settings=config.e2e', '--noinput'])
run([
  'manage.py',
  'load_vectors',
  '--file',
  join(
    repoRoot,
    'frontend',
    'e2e',
    'fixtures',
    'tone',
    'numberbatch-e2e.txt.gz',
  ),
  '--settings=config.e2e',
])
run(['manage.py', 'import_challenges', '--settings=config.e2e'])
run([join(repoRoot, 'frontend', 'e2e', 'support', 'seed.py')])

console.log(`\nE2E database ready at ${e2eRoot}`)
