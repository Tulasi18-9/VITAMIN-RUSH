// Vitest fails when Windows reports the folder with a lowercase drive letter (c:\), so normalise it.
import { spawnSync } from 'node:child_process'
import path from 'node:path'
import { root } from './env.mjs'

const cwd = path.join(root, 'frontend').replace(/^[a-z]:/, (drive) => drive.toUpperCase())
const vitest = path.join(cwd, 'node_modules', 'vitest', 'vitest.mjs')
process.exit(spawnSync(process.execPath, [vitest, 'run', ...process.argv.slice(2)], { cwd, stdio: 'inherit' }).status ?? 1)
