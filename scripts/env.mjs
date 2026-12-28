import { existsSync, readFileSync } from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { parseEnv } from 'node:util'

export const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..')
export const backend = path.join(root, 'backend')
export const python = path.join(
  backend, '.venv', ...(process.platform === 'win32' ? ['Scripts', 'python.exe'] : ['bin', 'python']),
)

export function loadEnv() {
  const file = path.join(root, '.env')
  if (!existsSync(file)) {
    console.error('No .env file. Run "npm run setup" first.')
    process.exit(1)
  }
  return parseEnv(readFileSync(file, 'utf8'))
}
