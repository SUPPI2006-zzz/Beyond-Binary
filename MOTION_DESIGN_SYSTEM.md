# Beyond Binary 2.0 — Motion Design System

- **Duration Tokens**:
  - `100–180ms`: Immediate interaction feedback (`TiltGlowCard`, button press, toggle, checkmark).
  - `180–300ms`: Standard component transitions (`SpringAccordion`, `AnimatedProgressRing`, `CommandPalette`, `ArcticCircularGallery`).
  - `300–500ms`: Layout & stage transitions (`ArcticCardSwap`, `ExplodedProofAssembly`, `AnimatedCounter` `360ms`).
- **Easing**: `cubic-bezier(0.22, 1, 0.36, 1)` (`--bb-ease-standard`) for UI/microinteractions.
- **Modes**: `Full` (`immersive`), `Balanced` (`standard`), and `Lite` (`lite` / `prefers-reduced-motion`) managed by `MotionContext` and `LowBandwidthContext`.
- **Performance Guardrails**: Off-screen canvas pausing (`IntersectionObserver`), rAF throttling, `prefers-reduced-motion` immediate state rendering, and zero competing WebGL canvases with the preserved homepage 3D Solar System.
