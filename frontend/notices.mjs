import { readdirSync, readFileSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'

// Include build dependencies too, since compilers may inject helpers.
const entries = new Map()
function collect(dir) {
  for (const name of readdirSync(dir, {withFileTypes:true})) {
    if (!name.isDirectory()) continue
    const path = join(dir, name.name)
    if (name.name.startsWith('@')) { collect(path); continue }
    const files = readdirSync(path)
    if (!files.includes('package.json')) continue
    const pkg = JSON.parse(readFileSync(join(path, 'package.json')))
    const id = pkg.name + '@' + pkg.version
    const texts = files.filter(f => /^(licen[cs]e|notice|copying)([.-]|$)/i.test(f))
      .map(f => readFileSync(join(path,f),'utf8'))
    entries.set(id, [id, JSON.stringify(pkg.license), ...texts].join('\n'))
  }
}
for (const dir of readdirSync('node_modules/.pnpm',{withFileTypes:true})) {
  if (dir.isDirectory() && dir.name !== 'node_modules') collect(join('node_modules/.pnpm',dir.name,'node_modules'))
}
if (!entries.size) throw Error('Empty dependency inventory')
writeFileSync('frontend-notices.txt', [...entries.values()].sort().join('\n\n'))
