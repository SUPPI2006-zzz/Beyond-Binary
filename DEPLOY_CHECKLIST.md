# 🚀 Deployment Checklist

## Before You Deploy

### ✅ Prerequisites
- [ ] GitHub repository ready: https://github.com/SUPPI2006-zzz/Beyond-Binary.git
- [ ] Neon PostgreSQL database URL
- [ ] Neon Auth credentials
- [ ] Gemini API key
- [ ] Netlify account
- [ ] Render/Railway account

---

## 📦 Deploy Backend (Choose One)

### Option A: Render (Recommended)

1. **Go to Render Dashboard**: https://dashboard.render.com/
2. **Click "New +" → "Web Service"**
3. **Connect GitHub**: `SUPPI2006-zzz/Beyond-Binary`
4. **Configure**:
   ```
   Name: beyond-binary-backend
   Environment: Python
   Branch: main
   Root Directory: (leave empty)
   Build Command: pip install -r backend/requirements.txt
   Start Command: python -m flask --app backend.app:create_app() run --host=0.0.0.0 --port=$PORT
   ```

5. **Add Environment Variables**:
   ```env
   BEYOND_BINARY_ENV = production
   DATABASE_URL = postgresql://neondb_owner:npg_...@ep-....neon.tech/neondb
   NEON_AUTH_BASE_URL = https://ep-....neonauth....neon.tech/neondb/auth
   NEON_AUTH_JWKS_URL = https://ep-....neonauth....neon.tech/neondb/auth/.well-known/jwks.json
   GEMINI_API_KEY = AQ.Ab8RN6LEFg8...
   CORS_ORIGINS = https://your-site.netlify.app
   APP_PUBLIC_URL = https://your-site.netlify.app
   ISSUER_ADMIN_TOKEN = (generate secure random token)
   PYTHON_VERSION = 3.11.0
   ```

6. **Deploy**: Click "Create Web Service"
7. **Wait for build** (3-5 minutes)
8. **Copy backend URL**: `https://beyond-binary-backend.onrender.com`

### Option B: Railway (Faster)

1. **Go to Railway**: https://railway.app/new
2. **Deploy from GitHub repo**: `SUPPI2006-zzz/Beyond-Binary`
3. **Railway auto-detects** Python
4. **Add same environment variables** as above
5. **Copy Railway URL**: `https://beyond-binary-backend.up.railway.app`

---

## 🌐 Deploy Frontend (Netlify)

### Step 1: Initial Setup

1. **Go to Netlify**: https://app.netlify.com/
2. **Click "Add new site" → "Import an existing project"**
3. **Choose GitHub**: Select `SUPPI2006-zzz/Beyond-Binary`
4. **Configure build settings**:
   ```
   Base directory: frontend
   Build command: npm run build
   Publish directory: frontend/dist
   Node version: 20
   ```
5. **Click "Deploy"**

### Step 2: Environment Variables

1. **Go to Site settings → Environment variables**
2. **Add variable**:
   ```
   VITE_NEON_AUTH_URL = https://ep-weathered-snow-bihyuyv4.neonauth.c-5.ap-southeast-1.aws.neon.tech/neondb/auth
   ```
3. **Save**

### Step 3: Configure API Proxy

1. **Update `netlify.toml`** (already in repo):
   ```toml
   [[redirects]]
     from = "/api/*"
     to = "https://YOUR-BACKEND-URL.onrender.com/api/:splat"
     status = 200
     force = true
   ```

2. **Replace** `YOUR-BACKEND-URL.onrender.com` with your actual backend URL

3. **Commit and push**:
   ```bash
   git add netlify.toml
   git commit -m "Configure API proxy for production"
   git push origin main
   ```

4. **Netlify auto-deploys** (or trigger manually)

---

## 🗄️ Initialize Database

### SSH into Render/Railway or run locally:

```bash
# Set environment variables
export DATABASE_URL="your-neon-postgres-url"
export BEYOND_BINARY_ENV=production

# Initialize schema
python backend/scripts/setup_neon.py

# Seed base data
python -m backend.scripts.seed

# Create demo credentials
python backend/scripts/seed_complete_demo.py
```

**OR** Use Render Shell:
1. Go to your service → **Shell**
2. Run above commands

---

## ✅ Verification Tests

### Test Backend API
```bash
# Health check
curl https://your-backend.onrender.com/api/health

# Verify credential
curl https://your-backend.onrender.com/api/verify/CRED-83572d87e1127850
```

**Expected**: 
```json
{"data": {"valid": true, "status": "valid_and_active", "skill_name": "Python"}}
```

### Test Frontend
1. **Visit**: `https://your-site.netlify.app`
2. **Test verification**: `https://your-site.netlify.app/verify/CRED-83572d87e1127850`
3. **Should show**: Green checkmark, "Valid & Active Credential"

---

## 🔒 Security Checklist

- [ ] `BEYOND_BINARY_ENV=production` set
- [ ] Strong `ISSUER_ADMIN_TOKEN` generated
- [ ] Database connection uses SSL (`sslmode=require`)
- [ ] CORS origins restricted to your domain
- [ ] No secrets in Git repository
- [ ] API keys stored as environment variables only

---

## 🐛 Common Issues & Fixes

### ❌ Netlify Build Fails
**Error**: "Command failed with exit code 1"

**Fix**:
```bash
# Update frontend dependencies
cd frontend
npm install
npm run build  # Test locally first
git add package-lock.json
git commit -m "Update dependencies"
git push
```

### ❌ API Calls Fail (404/CORS)
**Error**: "Failed to fetch" or CORS errors

**Fix**:
1. Check `CORS_ORIGINS` includes Netlify URL
2. Update `netlify.toml` API proxy
3. Redeploy both backend and frontend

### ❌ Backend Won't Start
**Error**: "Application failed to respond"

**Fix**:
1. Check Render logs
2. Verify `DATABASE_URL` is correct
3. Check Python version: `PYTHON_VERSION=3.11.0`
4. Ensure start command is correct

### ❌ Credentials Return 404
**Error**: "not_registered"

**Fix**:
1. SSH into Render Shell
2. Run: `python backend/scripts/seed_complete_demo.py`
3. Verify: `python backend/scripts/check_credentials.py`

---

## 📊 Monitoring

### Netlify
- **Deploys**: View build logs and deploy status
- **Functions**: Check serverless function logs
- **Analytics**: View site traffic

### Render
- **Logs**: Real-time application logs
- **Metrics**: CPU, Memory, Request count
- **Health**: Auto-restart on failures

### Database (Neon)
- **Dashboard**: Monitor queries and connections
- **Insights**: Query performance
- **Branches**: Create dev/staging branches

---

## 🎯 Final Checklist

- [ ] Backend deployed and responding
- [ ] Frontend deployed and accessible
- [ ] Database initialized with credentials
- [ ] Environment variables configured
- [ ] API proxy working (test /api/verify)
- [ ] CORS configured correctly
- [ ] Security headers enabled
- [ ] SSL/HTTPS working
- [ ] Demo verification URL works
- [ ] No errors in logs

---

## 🚨 If Something Goes Wrong

1. **Check Logs**:
   - Netlify: Deploys → View logs
   - Render: Logs tab
   
2. **Test Locally**:
   ```bash
   git pull
   .\start-local.ps1
   # Test on http://localhost:5173
   ```

3. **Roll Back**:
   - Netlify: Deploys → Click previous deploy → Publish deploy
   - Render: Rollback option in dashboard

4. **Get Help**:
   - Check `NETLIFY_DEPLOY.md` for detailed troubleshooting
   - Review `FIXES_APPLIED.md` for known issues

---

## ✅ Success!

If all checks pass, your app is live! 🎉

**Share your links**:
- Frontend: `https://your-site.netlify.app`
- Verification Demo: `https://your-site.netlify.app/verify/CRED-83572d87e1127850`
- Backend API: `https://your-backend.onrender.com/api/health`
