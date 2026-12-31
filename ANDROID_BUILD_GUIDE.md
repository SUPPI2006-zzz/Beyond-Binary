# Beyond Binary 2.0 — Android Distribution Guide (TWA)

## 1. Current Build Status
- **Status**: **Unbuilt Android Project Configuration** (JDK 17+ / Gradle / Android SDK signing keystore are not installed in this development sandbox).
- **Files Prepared**:
  - `android/twa-manifest.json`
  - `android/app/src/main/AndroidManifest.xml`
  - `android/app/build.gradle`

## 2. Security & Permissions
- Requests **only** `android.permission.INTERNET` in `AndroidManifest.xml` (no unnecessary location, contacts, or background surveillance permissions).
- Uses Digital Asset Links (`/.well-known/assetlinks.json`) for verified HTTPS TWA launch and falls back to Chrome Custom Tabs (`fallbackType: "customtabs"`).

## 3. Reproducible Build Instructions (External Machine with JDK 17 + Android SDK)
1. Install JDK 17+ and Android SDK (API 35) and set `JAVA_HOME` & `ANDROID_HOME`.
2. Update `host` in `android/twa-manifest.json` and `AndroidManifest.xml` to your deployed HTTPS domain, and publish `/.well-known/assetlinks.json` with your signing certificate SHA-256 fingerprint.
3. Run `./gradlew assembleRelease` inside `android/` (or `bubblewrap build` using `android/twa-manifest.json`) to produce a signed `.apk` / `.aab`.
4. Do not publish to Google Play without explicit release approval and verification on physical Android hardware.
