import { spawnSync } from 'node:child_process'
import { backend, python } from './env.mjs'

const result = spawnSync(python, process.argv.slice(2), { cwd: backend, stdio: 'inherit' })
if (result.error) console.error(`${result.error.message}\nRun "npm run setup" first.`)
process.exit(result.status ?? 1)
