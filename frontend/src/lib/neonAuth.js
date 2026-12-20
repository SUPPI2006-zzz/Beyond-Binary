import { createAuthClient } from '@neondatabase/auth'

const neonAuthUrl = import.meta.env.VITE_NEON_AUTH_URL || ''

export const isNeonAuthConfigured = Boolean(neonAuthUrl.trim())

export const neonAuthClient = isNeonAuthConfigured
  ? createAuthClient(neonAuthUrl.trim())
  : null
