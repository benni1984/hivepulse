// @vitest-environment node
import { readFileSync } from 'node:fs'
import { ESLint } from 'eslint'
import { describe, expect, it } from 'vitest'

describe('the lint configuration (#784)', () => {
  it('lints a CommonJS script', async () => {
    const eslint = new ESLint()
    const [result] = await eslint.lintText("const fs = require('node:fs')\nfs.readdirSync('.')\n", {
      filePath: 'scripts/probe.cjs',
    })

    expect(result.messages).toEqual([])
  }, 60_000)

  it('runs the web job when a script changes', () => {
    expect(readFileSync('.github/workflows/ci.yml', 'utf8')).toContain("'scripts/**/*.{js,cjs,mjs,ts}'")
  })
})
