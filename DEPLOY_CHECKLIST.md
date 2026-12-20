# 🚀 Deployment Checklist

## Before You Deploy

### ✅ Prerequisites
- [ ] GitHub repository ready: https://github.com/SUPPI2006-zzz/Beyond-Binary.git
- [ ] Neon PostgreSQL database URL
- [ ] Neon Auth credentials
- [ ] Gemini API key
Import the repository root into Vercel. Set the Production variables in the project settings, then deploy. See [the deployment guide](docs/DEPLOYMENT_GUIDE.md).

## 🗄️ Initialize Database

### Run locally against the intended database:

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

---

## ✅ Verification Tests

### Test Backend API
```bash
# Health check
curl https://your-project.vercel.app/api/health

# Verify credential
curl https://your-project.vercel.app/api/verify/CRED-83572d87e1127850
```

**Expected**: 
```json
{"data": {"valid": true, "status": "valid_and_active", "skill_name": "Python"}}
```

### Test Frontend
1. **Visit**: `https://your-project.vercel.app`
2. **Test verification**: `https://your-project.vercel.app/verify/CRED-83572d87e1127850`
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

### ❌ Vercel Build Fails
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
1. Check `CORS_ORIGINS` includes Vercel URL
2. Check the /api rewrite in vercel.json
3. Redeploy both backend and frontend

### ❌ Backend Won't Start
**Error**: "Application failed to respond"

**Fix**:
1. Check Vercel runtime logs
2. Verify `DATABASE_URL` is correct
3. Check Python version: `PYTHON_VERSION=3.11.0`
4. Check that backend/wsgi.py exports app

### ❌ Credentials Return 404
**Error**: "not_registered"

**Fix**:
1. Open a local terminal with the intended DATABASE_URL set
2. Run: `python backend/scripts/seed_complete_demo.py`
3. Verify: `python backend/scripts/check_credentials.py`

---

## 📊 Monitoring

### Vercel

Check the project build and runtime logs.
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
   - Vercel: Check deployment and runtime logs.
   
2. **Test Locally**:
   ```bash
   git pull
   .\start-local.ps1
   # Test on http://localhost:5173
   ```

3. **Roll Back**:
   - Vercel: Select the previous working production deployment.

4. **Get Help**:
   - Check `docs/DEPLOYMENT_GUIDE.md` for detailed troubleshooting
   - Review `FIXES_APPLIED.md` for known issues

---

## ✅ Success!

If all checks pass, your app is live! 🎉

**Share your links**:
- Frontend: `https://your-project.vercel.app`
- Verification Demo: `https://your-project.vercel.app/verify/CRED-83572d87e1127850`
- Backend API: `https://your-project.vercel.app/api/health`
