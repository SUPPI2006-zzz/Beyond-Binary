/**
 * Single source of truth for the three-mode motion feature matrix.
 * 'full' = enabled, 'simplified' = reduced, 'off' = disabled / static alternative.
 */
export const MOTION_MODES = ['immersive', 'balanced', 'lite']

export const MOTION_MODE_LABELS = {
  immersive: {
    name: 'Immersive',
    summary: 'Full editorial motion and interactive depth (capable desktops)',
  },
  balanced: {
    name: 'Balanced',
    summary: 'Essential, lightweight transitions (default for ordinary devices)',
  },
  lite: {
    name: 'Lite',
    summary: 'Minimal motion and solid surfaces (low-end phones & reduced motion)',
  },
}

export const MOTION_MATRIX = {
  immersive: {
    glassNav: 'full',
    liquidSilkBg: 'full',
    magneticButtons: 'full',
    cursorSpotlight: 'full',
    tapPillIndicator: 'full',
    skeletonHandoff: 'full',
    passportTilt3D: 'full',
    evidenceConstellation: 'full',
    roadmapGraphAnim: 'full',
    credentialCeremony: 'full',
    candidateReorder: 'full',
    ragSourceConnection: 'full',
    chartAnimations: 'full',
    themeTransition: 'full',
    toggleSquash: 'full',
    durationFast: 0.16,
    durationBase: 0.28,
    durationSlow: 0.48,
    spring: { type: 'spring', stiffness: 360, damping: 30, mass: 0.8 },
  },
  balanced: {
    glassNav: 'simplified',
    liquidSilkBg: 'off',
    magneticButtons: 'off',
    cursorSpotlight: 'off',
    tapPillIndicator: 'full',
    skeletonHandoff: 'full',
    passportTilt3D: 'simplified',
    evidenceConstellation: 'simplified',
    roadmapGraphAnim: 'full',
    credentialCeremony: 'simplified',
    candidateReorder: 'full',
    ragSourceConnection: 'full',
    chartAnimations: 'full',
    themeTransition: 'full',
    toggleSquash: 'simplified',
    durationFast: 0.12,
    durationBase: 0.2,
    durationSlow: 0.32,
    spring: { type: 'spring', stiffness: 420, damping: 36, mass: 0.9 },
  },
  lite: {
    glassNav: 'off',
    liquidSilkBg: 'off',
    magneticButtons: 'off',
    cursorSpotlight: 'off',
    tapPillIndicator: 'off',
    skeletonHandoff: 'off',
    passportTilt3D: 'off',
    evidenceConstellation: 'off',
    roadmapGraphAnim: 'off',
    credentialCeremony: 'off',
    candidateReorder: 'off',
    ragSourceConnection: 'off',
    chartAnimations: 'off',
    themeTransition: 'off',
    toggleSquash: 'off',
    durationFast: 0,
    durationBase: 0,
    durationSlow: 0,
    spring: { duration: 0 },
  },
}

export function detectDefaultMotionMode() {
  if (typeof window === 'undefined') return 'balanced'
  if (window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
    return 'lite'
  }
  const memory = typeof navigator !== 'undefined' ? navigator.deviceMemory : undefined
  const cores = typeof navigator !== 'undefined' ? navigator.hardwareConcurrency : undefined
  if ((memory && memory <= 2) || (cores && cores <= 2)) {
    return 'lite'
  }
  return 'balanced'
}
