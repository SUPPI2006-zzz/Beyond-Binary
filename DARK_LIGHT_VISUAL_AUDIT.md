# Beyond Binary 2.0 — Dark & Light Mode Visual Audit (Phase 7.5)

- **Dark Mode (`[data-theme="dark"]`)**: Deep Arctic Navy (`#0F172A` / `#1E293B`), Lavender Indigo (`#818CF8`), Turquoise Teal (`#2DD4BF`), radial aurora backdrop (`.bb-aurora-surface`), high-contrast `#F8FAFC` ink.
- **Light Mode (`[data-theme="light"]`)**: Arctic Slate/White (`#F1F5F9` / `#FFFFFF`), Primary Indigo (`#4F46E5`), Emerald Teal (`#0F766E`), soft indigo/teal atmospheric lighting, `#0F172A` ink.
- **Verified**: Every Phase 7 and Phase 7.5 component uses semantic CSS variables (`--bb-*`) rather than color inversion, and was verified in both Light and Dark themes in Playwright (`phase7_ui_ux.spec.mjs`, `phase7_5_motion.spec.mjs`).
