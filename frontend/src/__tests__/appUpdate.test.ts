import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

describe('appUpdate', () => {
  const reload = vi.fn()

  beforeEach(() => {
    vi.resetModules()
    window.sessionStorage.clear()
    reload.mockReset()
    Object.defineProperty(window, 'location', {
      configurable: true,
      value: { ...window.location, reload },
    })
  })

  afterEach(() => {
    window.sessionStorage.clear()
  })

  it('is not ready until an update is marked', async () => {
    const { isAppUpdateReady, markAppUpdateReady } = await import('../lib/appUpdate')
    expect(isAppUpdateReady()).toBe(false)
    markAppUpdateReady()
    expect(isAppUpdateReady()).toBe(true)
  })

  it('reloads for a stale build at most once within the guard window', async () => {
    const { reloadForStaleBuild } = await import('../lib/appUpdate')
    expect(reloadForStaleBuild(100_000)).toBe(true)
    expect(reloadForStaleBuild(105_000)).toBe(false)
    expect(reloadForStaleBuild(111_000)).toBe(true)
    expect(reload).toHaveBeenCalledTimes(2)
  })
})
