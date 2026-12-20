import { describe, expect, it } from 'vitest'
import { clamp, fmt, mealLabel, minutesToHm, muscleLabel, pct, signed } from '../src/lib/format'

describe('format helpers', () => {
  it('clamp bounds', () => {
    expect(clamp(5, 0, 10)).toBe(5)
    expect(clamp(-1, 0, 10)).toBe(0)
    expect(clamp(99, 0, 10)).toBe(10)
  })
  it('fmt handles null/NaN', () => {
    expect(fmt(null)).toBe('—')
    expect(fmt(undefined)).toBe('—')
    expect(fmt(Number.NaN)).toBe('—')
    expect(fmt(1234.5, 1)).toContain('1,234.5')
  })
  it('signed adds + only for positives', () => {
    expect(signed(2)).toBe('+2.0')
    expect(signed(-1.5)).toBe('-1.5')
    expect(signed(null)).toBe('—')
  })
  it('pct caps at 150 and guards zero targets', () => {
    expect(pct(50, 100)).toBe(50)
    expect(pct(300, 100)).toBe(150)
    expect(pct(10, 0)).toBe(0)
    expect(pct(null, 100)).toBe(0)
  })
  it('minutesToHm', () => {
    expect(minutesToHm(0)).toBe('0m')
    expect(minutesToHm(45)).toBe('45m')
    expect(minutesToHm(90)).toBe('1h 30m')
  })
  it('labels fall back gracefully', () => {
    expect(muscleLabel('chest')).toBe('Chest')
    expect(muscleLabel('unknown_muscle')).toBe('unknown_muscle')
    expect(mealLabel('lunch')).toBe('Lunch')
    expect(mealLabel('pre_workout')).toBe('Pre-workout')
  })
})
