import '@testing-library/jest-dom/vitest'
import { cleanup } from '@testing-library/react'
import { afterEach, vi } from 'vitest'

// Browser features jsdom does not provide.
globalThis.IntersectionObserver = class { observe() {} unobserve() {} disconnect() {} }
window.matchMedia ??= () => ({ matches: false, addEventListener() {}, removeEventListener() {}, addListener() {}, removeListener() {} })
window.scrollTo = vi.fn()
Element.prototype.scrollIntoView = vi.fn()
HTMLCanvasElement.prototype.getContext = () => null
afterEach(cleanup)
