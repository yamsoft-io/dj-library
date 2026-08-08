import type { ImportJobStatus } from '../api/types'

const TERMINAL: ImportJobStatus[] = [
  'completed',
  'completed_with_errors',
  'dry_run',
  'failed',
]

export function isTerminalJobStatus(status: ImportJobStatus): boolean {
  return TERMINAL.includes(status)
}
