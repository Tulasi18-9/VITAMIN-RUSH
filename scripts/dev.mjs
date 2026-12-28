// Starts local PostgreSQL (when DATABASE_URL points at this machine), migrates, then runs API + web.
import { spawn, spawnSync } from 'node:child_process'
import { existsSync } from 'node:fs'
import net from 'node:net'
import path from 'node:path'
import { backend, loadEnv, python, root } from './env.mjs'

const dbOnly = process.argv.includes('--db-only')
const url = new URL(loadEnv().DATABASE_URL.replace('+psycopg', ''))
const isLocal = ['localhost', '127.0.0.1'].includes(url.hostname)
const port = Number(url.port || 5432)
const children = []
let pg
let stopping = false

const isOpen = (p) => new Promise((resolve) => {
  const socket = net.connect(p, '127.0.0.1')
  socket.once('connect', () => { socket.destroy(); resolve(true) })
  socket.once('error', () => resolve(false))
})

async function stop(code = 0) {
  if (stopping) return
  stopping = true
  for (const child of children) {
    if (process.platform === 'win32') spawnSync('taskkill', ['/pid', String(child.pid), '/T', '/F'], { stdio: 'ignore' })
    else child.kill()
  }
  if (pg) await pg.stop().catch(() => {})
  process.exit(code)
}
process.on('SIGINT', () => stop())
process.on('SIGTERM', () => stop())

async function startDatabase() {
  if (!isLocal) return console.log(`Using remote database at ${url.hostname}`)
  if (await isOpen(port)) return console.log(`Using the database already running on port ${port}`)
  const { default: EmbeddedPostgres } = await import('embedded-postgres')
  const databaseDir = path.join(root, '.pgdata')
  pg = new EmbeddedPostgres({
    databaseDir, port,
    user: decodeURIComponent(url.username),
    password: decodeURIComponent(url.password),
    authMethod: 'scram-sha-256',
    persistent: true,
    initdbFlags: ['--encoding=UTF8', '--locale=C'],
    postgresFlags: ['-h', '127.0.0.1'],
    onLog: () => {},
    onError: (error) => error && console.error(error),
  })
  if (!existsSync(path.join(databaseDir, 'PG_VERSION'))) await pg.initialise()
  await pg.start()
  const client = pg.getPgClient()
  await client.connect()
  for (const name of [url.pathname.slice(1), `${url.pathname.slice(1)}_test`]) {
    const found = await client.query('SELECT 1 FROM pg_database WHERE datname = $1', [name])
    if (!found.rowCount) await client.query(`CREATE DATABASE ${client.escapeIdentifier(name)}`)
  }
  await client.end()
  console.log(`PostgreSQL ready on 127.0.0.1:${port}`)
}

function start(command, args, cwd) {
  const child = spawn(command, args, { cwd, stdio: 'inherit' })
  child.on('exit', (code) => stop(code ?? 1))
  children.push(child)
}

try {
  await startDatabase()
  if (dbOnly) {
    console.log('Database only. Press Ctrl+C to stop.')
    setInterval(() => {}, 1 << 30)
  } else {
    for (const p of [8000, 5173]) {
      if (await isOpen(p)) throw new Error(`Port ${p} is already in use. Close the program using it and try again.`)
    }
    const migrated = spawnSync(python, ['-m', 'alembic', 'upgrade', 'head'], { cwd: backend, stdio: 'inherit' })
    if (migrated.status !== 0) throw new Error('Database migration failed.')
    const seeded = spawnSync(python, ['-m', 'app.seed'], { cwd: backend, stdio: 'inherit' })
    if (seeded.status !== 0) throw new Error('Loading the food database failed.')
    start(python, ['-m', 'uvicorn', 'app.main:app', '--reload', '--reload-dir', 'app', '--port', '8000'], backend)
    start(process.execPath, ['node_modules/vite/bin/vite.js', '--strictPort'], path.join(root, 'frontend'))
    console.log('\nWeb: http://localhost:5173   API docs: http://127.0.0.1:8000/docs\n')
  }
} catch (error) {
  console.error(error?.message ?? 'PostgreSQL failed to start. Another copy may be using .pgdata.')
  await stop(1)
}
