// First-time setup: .env, Python virtual environment and all packages. Safe to run again.
import { spawnSync } from 'node:child_process'
import { randomBytes } from 'node:crypto'
import { appendFileSync, existsSync, readFileSync, writeFileSync } from 'node:fs'
import path from 'node:path'
import { backend, python, root } from './env.mjs'

function run(command, cwd) {
  console.log(`> ${command}`)
  const result = spawnSync(command, { cwd, stdio: 'inherit', shell: true, env: { UV_LINK_MODE: 'copy', ...process.env } })
  if (result.status !== 0) process.exit(result.status ?? 1)
}

const envFile = path.join(root, '.env')
if (!existsSync(envFile)) {
  const example = readFileSync(path.join(root, '.env.example'), 'utf8')
  writeFileSync(envFile, example.replace('change-me@', `${randomBytes(18).toString('hex')}@`).replace('JWT_SECRET=change-me-too', `JWT_SECRET=${randomBytes(32).toString('hex')}`))
  console.log('Created .env with random local secrets.')
} else if (!/^JWT_SECRET=/m.test(readFileSync(envFile, 'utf8'))) {
  appendFileSync(envFile, `\nJWT_SECRET=${randomBytes(32).toString('hex')}\n`)
  console.log('Added a random JWT_SECRET to .env.')
}

run('npm install --no-audit --no-fund', root)
run('npm install --no-audit --no-fund', path.join(root, 'frontend'))

const hasUv = spawnSync('uv --version', { shell: true }).status === 0
if (!existsSync(python)) run(hasUv ? 'uv venv --python 3.13 .venv' : 'python -m venv .venv', backend)
run(hasUv
  ? `uv pip install --python "${python}" -r requirements-dev.txt`
  : `"${python}" -m pip install -r requirements-dev.txt`, backend)
console.log('\nSetup complete. Start everything with: npm run dev')
