// Lists interface strings passed to t()/tr() as literals and checks each has an Arabic entry in src/lib/ar.ts.
//   node scripts/i18n-check.mjs            # exit 1 if any entry is missing
//   node scripts/i18n-check.mjs --list     # print every key found
// Strings chosen at run time (lookup tables, API labels) are covered by the Arabic Playwright suite instead.
import { readFileSync, readdirSync, statSync } from 'node:fs'
import { join } from 'node:path'

const files = []
const walk = (d) => {
  for (const f of readdirSync(d)) {
    const p = join(d, f)
    if (statSync(p).isDirectory()) walk(p)
    else if (/\.tsx?$/.test(f)) files.push(p)
  }
}
walk('src')

const keys = new Set()
// the first argument of t()/tr(): plain characters or quoted strings, up to the first top-level comma or ")"
const call = /\b(?:t|tr)\(\s*((?:[^()'"`,]|'(?:[^'\\]|\\.)*'|"(?:[^"\\]|\\.)*")*)\s*[,)]/g
const lit = /'((?:[^'\\]|\\.)*)'|"((?:[^"\\]|\\.)*)"/g
const unescape = (s) => s.replace(/\\(.)/g, '$1')
for (const f of files) {
  if (f.endsWith('ar.ts')) continue
  const src = readFileSync(f, 'utf8')
  for (const m of src.matchAll(call)) {
    const arg = m[1].trim()
    if (!/^['"]/.test(arg) && !arg.includes('?')) continue
    for (const l of arg.matchAll(lit)) keys.add(unescape(l[1] ?? l[2]))
  }
}

const ar = readFileSync('src/lib/ar.ts', 'utf8')
const have = new Set()
for (const m of ar.matchAll(/^\s*'((?:[^'\\]|\\.)*)'\s*:|^\s*"((?:[^"\\]|\\.)*)"\s*:/gm)) have.add(unescape(m[1] ?? m[2]))

if (process.argv.includes('--list')) {
  for (const k of [...keys].sort()) console.log(k)
  process.exit(0)
}
// literals the pattern picks up that are not interface text (comparison operands, the doc example)
const IGNORE = new Set(['English text', 'light', 'ipc_latest_current', 'model_risk'])
const missing = [...keys].filter((k) => !have.has(k) && !IGNORE.has(k)).sort()
console.log(`${keys.size} interface strings, ${have.size} Arabic entries, ${missing.length} missing`)
for (const k of missing) console.log('  missing:', JSON.stringify(k))
process.exit(missing.length ? 1 : 0)
