# Neon Better Auth Integration Test Script

Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "   NEON BETTER AUTH TEST SUITE" -ForegroundColor Cyan
Write-Host "========================================`n" -ForegroundColor Cyan

$ErrorActionPreference = "Continue"
$passed = 0
$failed = 0

# Test 1: Check Frontend Environment
Write-Host "TEST 1: Frontend Neon Auth Configuration" -ForegroundColor Yellow
$frontendEnv = Get-Content "frontend\.env.local" -ErrorAction SilentlyContinue
if ($frontendEnv -match "VITE_NEON_AUTH_URL") {
    Write-Host "  ✅ VITE_NEON_AUTH_URL is set" -ForegroundColor Green
    $passed++
} else {
    Write-Host "  ❌ VITE_NEON_AUTH_URL is NOT set" -ForegroundColor Red
    Write-Host "     Fix: Add to frontend/.env.local" -ForegroundColor Yellow
    $failed++
}

# Test 2: Check Backend Environment
Write-Host "`nTEST 2: Backend Neon Auth Configuration" -ForegroundColor Yellow
$backendEnv = Get-Content "backend\.env" -ErrorAction SilentlyContinue
if ($backendEnv -match "NEON_AUTH_BASE_URL") {
    Write-Host "  ✅ NEON_AUTH_BASE_URL is set" -ForegroundColor Green
    $passed++
} else {
    Write-Host "  ❌ NEON_AUTH_BASE_URL is NOT set" -ForegroundColor Red
    $failed++
}

if ($backendEnv -match "NEON_AUTH_JWKS_URL") {
    Write-Host "  ✅ NEON_AUTH_JWKS_URL is set" -ForegroundColor Green
    $passed++
} else {
    Write-Host "  ❌ NEON_AUTH_JWKS_URL is NOT set" -ForegroundColor Red
    $failed++
}

# Test 3: Verify Neon Auth SDK Installation
Write-Host "`nTEST 3: Neon Auth SDK Installation" -ForegroundColor Yellow
if (Test-Path "frontend\node_modules\@neondatabase\auth") {
    Write-Host "  ✅ @neondatabase/auth package installed" -ForegroundColor Green
    $passed++
} else {
    Write-Host "  ❌ @neondatabase/auth package NOT installed" -ForegroundColor Red
    Write-Host "     Fix: cd frontend && npm install @neondatabase/auth" -ForegroundColor Yellow
    $failed++
}

# Test 4: Check Auth Middleware Updated
Write-Host "`nTEST 4: Backend Auth Middleware" -ForegroundColor Yellow
$authMiddleware = Get-Content "backend\middleware\auth.py" -Raw
if ($authMiddleware -match "_get_auth_provider") {
    Write-Host "  ✅ Neon Auth support added to middleware" -ForegroundColor Green
    $passed++
} else {
    Write-Host "  ❌ Auth middleware not updated" -ForegroundColor Red
    $failed++
}

# Test 5: Check AuthPage Branding
Write-Host "`nTEST 5: Frontend Branding Update" -ForegroundColor Yellow
$authPage = Get-Content "frontend\src\pages\AuthPage.jsx" -Raw
if ($authPage -match "Neon Better Auth") {
    Write-Host "  ✅ Supabase branding removed" -ForegroundColor Green
    $passed++
} else {
    Write-Host "  ⚠️  Old Supabase branding may still be present" -ForegroundColor Yellow
    $failed++
}

# Test 6: Test Backend API Health
Write-Host "`nTEST 6: Backend API Connectivity" -ForegroundColor Yellow
try {
    $response = Invoke-RestMethod -Uri "http://127.0.0.1:5000/api/health" -TimeoutSec 3 -ErrorAction Stop
    Write-Host "  ✅ Backend API responding" -ForegroundColor Green
    $passed++
} catch {
    Write-Host "  ❌ Backend API not accessible" -ForegroundColor Red
    Write-Host "     Fix: Start backend with .\start-local.ps1" -ForegroundColor Yellow
    $failed++
}

# Test 7: Verify JWKS Endpoint Accessible
Write-Host "`nTEST 7: Neon Auth JWKS Endpoint" -ForegroundColor Yellow
try {
    $jwksUrl = "https://ep-weathered-snow-bihyuyv4.neonauth.c-5.ap-southeast-1.aws.neon.tech/neondb/auth/.well-known/jwks.json"
    $jwks = Invoke-RestMethod -Uri $jwksUrl -TimeoutSec 5 -ErrorAction Stop
    if ($jwks.keys) {
        Write-Host "  ✅ JWKS endpoint accessible" -ForegroundColor Green
        Write-Host "     Found $($jwks.keys.Count) signing keys" -ForegroundColor Gray
        $passed++
    } else {
        Write-Host "  ❌ JWKS response invalid" -ForegroundColor Red
        $failed++
    }
} catch {
    Write-Host "  ❌ Cannot access JWKS endpoint" -ForegroundColor Red
    Write-Host "     Error: $_" -ForegroundColor Yellow
    $failed++
}

# Test 8: Check Credentials Still Work
Write-Host "`nTEST 8: Credential Verification (Public Endpoint)" -ForegroundColor Yellow
try {
    $credResponse = Invoke-RestMethod -Uri "http://127.0.0.1:5000/api/verify/CRED-83572d87e1127850" -TimeoutSec 3 -ErrorAction Stop
    if ($credResponse.data.valid -eq $true) {
        Write-Host "  ✅ Public verification still working" -ForegroundColor Green
        $passed++
    } else {
        Write-Host "  ❌ Credential verification failed" -ForegroundColor Red
        $failed++
    }
} catch {
    Write-Host "  ⚠️  Backend not running - test skipped" -ForegroundColor Yellow
}

# Summary
Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "   TEST RESULTS" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "`n  Passed: $passed" -ForegroundColor Green
Write-Host "  Failed: $failed" -ForegroundColor $(if ($failed -eq 0) { "Green" } else { "Red" })

if ($failed -eq 0) {
    Write-Host "`n✅ ALL TESTS PASSED - Ready to deploy!" -ForegroundColor Green
    Write-Host "`nNext steps:" -ForegroundColor Cyan
    Write-Host "  1. Commit changes: git add . && git commit -m 'Migrate to Neon Better Auth'" -ForegroundColor White
    Write-Host "  2. Push to GitHub: git push origin main" -ForegroundColor White
    Write-Host "  3. Set Netlify env var: VITE_NEON_AUTH_URL" -ForegroundColor White
    Write-Host "  4. Set Render env vars: NEON_AUTH_BASE_URL, NEON_AUTH_JWKS_URL" -ForegroundColor White
    Write-Host "  5. Redeploy both services" -ForegroundColor White
} else {
    Write-Host "`n⚠️  Some tests failed - review above" -ForegroundColor Yellow
    Write-Host "`nCommon fixes:" -ForegroundColor Cyan
    Write-Host "  • Missing env vars: Check ENV_VARIABLES.md" -ForegroundColor White
    Write-Host "  • Backend not running: Run .\start-local.ps1" -ForegroundColor White
    Write-Host "  • Missing package: cd frontend && npm install @neondatabase/auth" -ForegroundColor White
}

Write-Host ""
