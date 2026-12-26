import { readFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { expect, test } from 'vitest'

const caddyfile = readFileSync(
  join(dirname(fileURLToPath(import.meta.url)), 'Caddyfile'),
  'utf8',
)

test('hosted Caddy proxies /api to API_UPSTREAM', () => {
  expect(caddyfile).toContain('handle_path /api/*')
  expect(caddyfile).toContain('reverse_proxy {$API_UPSTREAM}')
  expect(caddyfile).not.toContain('8090')
  expect(caddyfile).not.toContain('token_proxy')
})
