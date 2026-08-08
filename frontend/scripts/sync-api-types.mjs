/**
 * Documents that API types are maintained alongside openapi/dj-library-api-v1.json.
 * Regenerate the OpenAPI snapshot from the backend with: make openapi
 * Then update frontend/src/api/types.ts if schemas changed.
 */
import { readFileSync } from 'node:fs'
import { resolve, dirname } from 'node:path'
import { fileURLToPath } from 'node:url'

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..')
const specPath = resolve(root, '..', 'openapi', 'dj-library-api-v1.json')
const spec = JSON.parse(readFileSync(specPath, 'utf8'))
const paths = Object.keys(spec.paths ?? {})
console.log(`OpenAPI v${spec.info?.version}: ${paths.length} paths`)
console.log('Types live in src/api/types.ts — update manually after schema changes.')
