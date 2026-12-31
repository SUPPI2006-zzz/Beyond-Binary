# Beyond Binary 2.0 — Phase 7 UI/UX Reference Matrix

Every design and animation concept from `UIUX CHANGE(1).txt` has been adapted into original Arctic Intelligence components (zero external CDN script imports, zero HireUp assets, original 3D Solar System preserved untouched on `/`).

| # | Reference Concept | Page Location | Component File | Dark & Light Mode | Mobile & Reduced-Motion Fallback | Test / Verification |
|---|---|---|---|---|---|---|
| 1 | Scroll-driven SVG journey connectors | `/journey` | `ArcticScrollStages.jsx` (`ScrollJourneyLine`) | Theme CSS vars (`--bb-cobalt`, `--bb-border-strong`) | Static full-length SVG curve in Lite/minimal | `phase7_ui_ux.spec.mjs` |
| 2 | Interactive cursor-responsive tubes | `/interview` | `ArcticWebGLBackdrops.jsx` (`ArcticTubesBackground`) | Light & Dark Arctic Indigo/Teal palettes | Disabled in Lite/minimal; pauses off-screen via `IntersectionObserver` | `phase7_ui_ux.spec.mjs` |
| 3 | Scroll-based stacking cards | `/learner` | `ArcticScrollStages.jsx` (`StackingCardsDeck`) | `--bb-surface`, `--bb-border-strong` | Sticky responsive stack on all viewports | `phase7_ui_ux.spec.mjs` |
| 4 | GSAP-style card swapping | `/` | `ArcticArtifacts.jsx` (`ArcticCardSwap`) | `--bb-surface`, `--bb-shadow-depth` | Instant swap + manual `Swap Next Card` button | `phase7_arctic_ui.test.jsx`, `phase7_ui_ux.spec.mjs` |
| 5 | Independent 3-var hero lockup (`y`, `scale`, `alpha`) | `/verify/:id` | `ArcticScrollStages.jsx` (`CinematicHeroLockup`) | `--bb-ink`, `--bb-ink-muted` | Character-count `clamp()` sizing; static in Lite/minimal | `phase7_arctic_ui.test.jsx` |
| 6 | Bottom-up clip-path text reveal | `/` | `ArcticTextMotions.jsx` (`ClipWipeManifesto`) | `--bb-ink` 30% base -> 100% wipe | Full-ink static paragraph in Lite/minimal | `phase7_arctic_ui.test.jsx`, `phase7_ui_ux.spec.mjs` |
| 7 | Measured horizontal scrolling card rail | `/journey` | `ArcticScrollStages.jsx` (`MeasuredHorizontalRail`) | `--bb-surface-elevated`, `--bb-cobalt` | Wraps cleanly to flex-wrap grid in Lite/minimal | `phase7_arctic_ui.test.jsx` |
| 8 | Progressive printed credential artifact | `/passport` | `ArcticArtifacts.jsx` (`PrintedArtifactStage`) | `--bb-surface`, `--bb-cobalt` | Interactive 4-cue buttons on all viewports | `phase7_arctic_ui.test.jsx`, `phase7_ui_ux.spec.mjs` |
| 9 | Animated perforation & receipt presentation | `/passport` | `ArcticArtifacts.jsx` (`PrintedArtifactStage`) | Dashed `--bb-cobalt` rule | Deterministic phase toggle | `phase7_ui_ux.spec.mjs` |
| 10 | Parallax contour backgrounds (22 sine lines) | `/` (`ScrollChapterBand`) | `ArcticScrollStages.jsx` (`ParallaxContourPlate`) | Theme-aware Indigo (light) / Teal (dark) lines | Static draw + off-screen pause | `phase7_ui_ux.spec.mjs` |
| 11 | Scroll-driven chapter transitions | `/` | `ArcticScrollStages.jsx` (`ScrollChapterBand`) | `--bb-surface-elevated` | Clickable chapters + 1-col mobile stack | `phase7_ui_ux.spec.mjs` |
| 12 | Staggered word & element animations | `/` | `ArcticTextMotions.jsx` (`StaggeredWordReveal`) | `--bb-ink` | Immediate render in Lite/minimal | `phase7_arctic_ui.test.jsx` |
| 13 | Continuous horizontal text flow w/ inline icons | `/` | `ArcticTextMotions.jsx` (`TickerSentenceFlow`) | `--bb-surface-elevated`, `--bb-cobalt-text` | Wraps statically in Lite/minimal | `phase7_ui_ux.spec.mjs` |
| 14 | Responsive heading typography | `/games` & global | `ArcticTextMotions.jsx` (`ArcticHeading`) | Smooth color transitions | Fluid `clamp(1.35rem, 2.8vw, 2.35rem)` | `phase7_arctic_ui.test.jsx` |
| 15 | Per-letter fade, upward move & blur reveal | `/verify/:id` | `ArcticTextMotions.jsx` (`BlurLetterReveal`) | `--bb-ink` | Plain span in Lite/minimal | `phase7_arctic_ui.test.jsx` |
| 16 | Exploded-view component assembly/reassembly | `/proof-graph` | `ArcticArtifacts.jsx` (`ExplodedProofAssembly`) | `--bb-surface`, `--bb-border-strong` | Interactive `Reassemble & Lock` / `Explode` toggle | `phase7_arctic_ui.test.jsx`, `phase7_ui_ux.spec.mjs` |
| 17 | Cursor-responsive variable-font TextPressure | `/games` | `ArcticTextMotions.jsx` (`TextPressure`) | `--bb-cobalt-text` | rAF-throttled; static weight on touch/Lite/minimal | `phase7_arctic_ui.test.jsx`, `phase7_ui_ux.spec.mjs` |
| 18 | Inertia-based curved circular gallery | `/passport` | `ArcticWebGLBackdrops.jsx` (`ArcticCircularGallery`) | `--bb-surface-elevated`, `--bb-cobalt` | Drag, Prev/Next buttons, & ArrowLeft/ArrowRight keys | `phase7_arctic_ui.test.jsx`, `phase7_ui_ux.spec.mjs` |
