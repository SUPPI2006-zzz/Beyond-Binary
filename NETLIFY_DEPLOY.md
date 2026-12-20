# Netlify Deployment Guide

## Quick Deploy to Netlify

### Step 1: Deploy Frontend to Netlify

1. **Go to Netlify**: https://app.netlify.com/
2. **Click "Add new site" → "Import an existing project"**
3. **Connect to GitHub**: Select `SUPPI2006-zzz/Beyond-Binary`
4. **Configure build settings**:
   ```
   Base directory: frontend
   Build command: npm run build
   Publish directory: frontend/dist
   ```

### Step 2: Set Environment Variables in Netlify

Go to **Site settings → Environment variables** and add:

```env
VITE_NEON_AUTH_URL=https://ep-weathered-snow-bihyuyv4.neonauth.c-5.ap-southeast-1.aws.neon.tech/neondb/auth
```

### Step 3: Deploy Backend to Render

1. **Go to Render**: https://render.com/
2. **Click "New +" → "Web Service"**
3. **Connect GitHub repo**: `SUPPI2006-zzz/Beyond-Binary`
4. **Configure**:
   ```
   Name: beyond-binary-backend
   Environment: Python 3
   Build Command: pip install -r backend/requirements.txt
   Start Command: python -m flask --app backend.app:create_app() run --host=0.0.0.0 --port=5000
   ```

5. **Add Environment Variables** in Render:
   ```env
   BEYOND_BINARY_ENV=production
   DATABASE_URL=your-neon-postgres-url
   NEON_AUTH_BASE_URL=your-neon-auth-url
   NEON_AUTH_JWKS_URL=your-neon-auth-jwks-url
   GEMINI_API_KEY=your-gemini-api-key
   CORS_ORIGINS=https://your-netlify-site.netlify.app
   APP_PUBLIC_URL=https://your-netlify-site.netlify.app
   ISSUER_ADMIN_TOKEN=your-secure-token
   ```

### Step 4: Update Netlify API Proxy

After backend is deployed, update `netlify.toml`:

```toml
[[redirects]]
  from = "/api/*"
  to = "https://beyond-binary-backend.onrender.com/api/:splat"
  status = 200
  force = true
```

Then redeploy: **Deploys → Trigger deploy → Clear cache and deploy site**

---

## Common Netlify Errors & Fixes

### Error: "Command failed with exit code 1"
**Fix**: Check build logs for specific error. Usually:
- Missing dependencies → `npm install` in `frontend/`
- Node version → Set `NODE_VERSION=20` in Netlify env vars

### Error: "Failed to load module"
**Fix**: 
1. Check `frontend/package.json` has all dependencies
2. Run `npm install` locally to ensure `package-lock.json` is updated
3. Commit and push changes

### Error: "404 on page refresh"
**Fix**: Already configured in `netlify.toml` with SPA redirect:
```toml
[[redirects]]
  from = "/*"
  to = "/index.html"
  status = 200
```

### Error: "API calls failing (CORS/Network)"
**Fix**:
1. Backend `CORS_ORIGINS` must include your Netlify URL
2. Update `netlify.toml` API proxy with correct backend URL
3. Redeploy Netlify site

### Error: "Environment variables not working"
**Fix**:
- Netlify: Set in **Site settings → Environment variables**
- Must start with `VITE_` to be exposed to frontend
- Redeploy after adding variables

---

## Alternative: One-Click Deploy

### Deploy Backend to Railway (Easier than Render)

1. **Go to Railway**: https://railway.app/
2. **Click "Start a New Project"**
3. **Deploy from GitHub repo**
4. **Railway auto-detects** Python and Flask
5. **Add environment variables**
6. **Railway provides URL**: `https://beyond-binary-backend.up.railway.app`

### Then update Netlify API proxy

```toml
[[redirects]]
  from = "/api/*"
  to = "https://beyond-binary-backend.up.railway.app/api/:splat"
  status = 200
  force = true
```

---

## Verification After Deployment

### Test Your Deployed Site

1. **Frontend**: `https://your-site.netlify.app`
2. **Verification Test**: `https://your-site.netlify.app/verify/CRED-83572d87e1127850`
3. **API Test**: `https://your-backend.onrender.com/api/verify/CRED-83572d87e1127850`

Should return:
```json
{
  "data": {
    "valid": true,
    "status": "valid_and_active",
    "skill_name": "Python",
    "proficiency_level": 2
  }
}
```

---

## Troubleshooting Checklist

- [ ] Frontend builds successfully in Netlify
- [ ] Backend deploys successfully in Render/Railway
- [ ] Environment variables set in both platforms
- [ ] CORS_ORIGINS includes Netlify URL
- [ ] API proxy configured in netlify.toml
- [ ] Database credentials exist (run seed script)
- [ ] Verification endpoint returns 200 OK

---

## Need Help?

**Check Logs**:
- Netlify: **Deploys → Click on deploy → View logs**
- Render: **Logs tab**
- Railway: **Deployments → View logs**

**Common Issues**:
1. Build fails → Check Node/Python version
2. API fails → Check CORS and proxy configuration
3. 404 errors → Check SPA redirect in netlify.toml
4. Database errors → Verify DATABASE_URL and credentials

---

**Status**: 🚀 Ready to deploy!

Just follow steps 1-4 and your app will be live!
