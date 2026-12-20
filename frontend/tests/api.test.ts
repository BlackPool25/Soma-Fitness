import { describe, expect, it } from 'vitest'
import { queueable } from '../src/lib/api'

describe('queueable', () => {
  it('queues body-less DELETE', () => {
    expect(queueable('/api/workouts/sets/3', 'DELETE')).toBe(true)
    expect(queueable('/api/workouts/sets/3', 'DELETE', null)).toBe(true)
  })
  it('queues body-less POST and session finish', () => {
    expect(queueable('/api/push/test', 'POST')).toBe(true)
    expect(queueable('/api/workouts/session/5/finish', 'POST', {})).toBe(true)
    expect(queueable('/api/workouts/session/5/sets', 'POST', { exercise_id: 1 })).toBe(true)
  })
  it('does not queue GET', () => {
    expect(queueable('/api/workouts/plan', 'GET')).toBe(false)
  })
  it('does not queue auth / AI / export / import', () => {
    expect(queueable('/api/auth/login', 'POST', {})).toBe(false)
    expect(queueable('/api/ai/parse-text', 'POST', {})).toBe(false)
    expect(queueable('/api/profile/export?format=json', 'POST')).toBe(false)
    expect(queueable('/api/profile/import', 'POST')).toBe(false)
  })
  it('does not queue non-api paths', () => {
    expect(queueable('/sw.js', 'POST')).toBe(false)
  })
})
