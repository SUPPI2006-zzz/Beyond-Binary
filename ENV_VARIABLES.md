# Environment Variables Reference

## 🔐 Authentication Configuration

### Neon Better Auth (Recommended - Currently Configured)

**Frontend (.env.local in frontend/)**
```env
VITE_NEON_AUTH_URL=https://ep-weathered-snow-bihyuyv4.neonauth.c-5.ap-southeast-1.aws.neon.tech/neondb/auth
```

**Backend (.env or backend/.env)**
```env
NEON_AUTH_BASE_URL=https://ep-weathered-snow-bihyuyv4.neonauth.c-5.ap-southeast-1.aws.neon.tech/neondb/auth
NEON_AUTH_JWKS_URL=https://ep-weathered-snow-bihyuyv4.neonauth.c-5.ap-southeast-1.aws.neon.tech/neondb/auth/.well-known/jwks.json
```

### Supabase Auth (Alternative)

**Frontend**
```env
VITE_SUPABASE_URL=https://your-project.supabase.co
VITE_SUPABASE_PUBLISHABLE_KEY=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
```

**Backend**
```env
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_JWKS_URL=https://your-project.supabase.co/auth/v1/jwks
SUPABASE_JWT_ISSUER=https://your-project.supabase.co/auth/v1
SUPABASE_JWT_AUDIENCE=authenticated
SUPABASE_JWT_SECRET=your-jwt-secret (optional if using JWKS)
```

---

## 📦 Database Configuration

```env
DATABASE_URL=postgresql://neondb_owner:password@host.c-5.ap-southeast-1.aws.neon.tech/neondb?sslmode=require&channel_binding=require
DATABASE_URL_UNPOOLED=postgresql://neondb_owner:password@host.c-5.ap-southeast-1.aws.neon.tech/neondb?sslmode=require&channel_binding=require
```

---

## 🤖 AI Provider Configuration

### Gemini (Recommended)
```env
AI_PROVIDER=gemini
GEMINI_API_KEY=AIzaSy...
GEMINI_GENERATION_MODEL=gemini-3.5-flash-lite
GEMINI_EMBEDDING_MODEL=gemini-embedding-001
```

### OpenAI (Alternative)
```env
AI_PROVIDER=openai
OPENAI_API_KEY=sk-proj-...
OPENAI_MODEL=gpt-4o-mini
OPENAI_EMBEDDING_MODEL=text-embedding-3-small
```

---

## 🌐 Application Configuration

**Backend**
```env
BEYOND_BINARY_ENV=production|development
APP_PUBLIC_URL=https://your-domain.netlify.app
CORS_ORIGINS=https://your-domain.netlify.app,https://www.your-domain.netlify.app
```

**Frontend**
```env
# No VITE_API_URL needed - uses proxy via netlify.toml
```

---

## 🔑 Digital Credentials Configuration

```env
ISSUER_KEY_ID=bb-issuer-ed25519-v1
ISSUER_PRIVATE_KEY_PATH=database/issuer_ed25519_private.pem
ISSUER_ADMIN_TOKEN=your-secure-random-token-here
```

---

## 📊 RAG & Chat Configuration

```env
RAG_TOP_K=5
RAG_TIMEOUT_SECONDS=12
RAG_MAX_RESPONSE_CHARS=2000
CHAT_RATE_LIMIT=30 per minute
```

---

## 🚦 Rate Limiting

```env
RATELIMIT_STORAGE_URI=memory://  # Development
RATELIMIT_STORAGE_URI=redis://redis-host:6379/0  # Production
```

---

## ✅ Current Configuration Status

| Component | Provider | Status |
|-----------|----------|--------|
| **Authentication** | Neon Better Auth | ✅ Configured |
| **Database** | Neon PostgreSQL | ✅ Connected |
| **AI Generation** | Gemini Flash Lite | ✅ Active |
| **Frontend** | Vite + React | ✅ Running |
| **Backend** | Flask + Python | ✅ Running |

---

## 🔄 Migration Checklist (Supabase → Neon Auth)

### Frontend
- [x] Install `@neondatabase/auth` package
- [x] Create `frontend/src/lib/neonAuth.js`
- [x] Update `AuthContext.jsx` to support both providers
- [x] Update `AuthPage.jsx` branding
- [x] Set `VITE_NEON_AUTH_URL` environment variable

### Backend
- [x] Update `backend/middleware/auth.py` to support both providers
- [x] Add `NEON_AUTH_BASE_URL` environment variable
- [x] Add `NEON_AUTH_JWKS_URL` environment variable
- [x] Update JWT verification logic

### Deployment
- [ ] Set environment variables in Netlify
- [ ] Set environment variables in Render/Railway
- [ ] Test authentication flow
- [ ] Verify JWT validation
- [ ] Test role-based access control

---

## 🧪 Testing Authentication

### Local Development

```bash
# Frontend
cd frontend
echo "VITE_NEON_AUTH_URL=https://ep-weathered-snow-bihyuyv4.neonauth.c-5.ap-southeast-1.aws.neon.tech/neondb/auth" > .env.local

# Backend
cd backend
echo "NEON_AUTH_BASE_URL=https://ep-weathered-snow-bihyuyv4.neonauth.c-5.ap-southeast-1.aws.neon.tech/neondb/auth" >> .env
echo "NEON_AUTH_JWKS_URL=https://ep-weathered-snow-bihyuyv4.neonauth.c-5.ap-southeast-1.aws.neon.tech/neondb/auth/.well-known/jwks.json" >> .env
```

### Verify Configuration

```bash
# Check if Neon Auth is detected
curl http://localhost:5173/auth
# Should show "Neon Better Auth" label

# Test registration
# Should use Neon Auth SDK

# Test login
# Should use Neon Auth SDK

# Test protected endpoint
curl -H "Authorization: Bearer <token>" http://localhost:5000/api/learners/L001/skills
# Should validate JWT via Neon JWKS
```

---

## 🚨 Troubleshooting

### "Live Auth is not configured"
**Cause**: Frontend `VITE_NEON_AUTH_URL` not set  
**Fix**: Set in Netlify environment variables

### "Authentication provider is not configured"
**Cause**: Backend `NEON_AUTH_JWKS_URL` not set  
**Fix**: Set in Render/Railway environment variables

### "Invalid authentication token"
**Cause**: JWT from Neon Auth not being validated correctly  
**Fix**: Verify `NEON_AUTH_JWKS_URL` is correct and accessible

### "Disallowed JWT signing algorithm"
**Cause**: Neon Auth uses RS256, old config expected HS256  
**Fix**: Updated in `backend/middleware/auth.py` - should work now

---

## 📝 Deployment Environment Variables

### Netlify (Frontend)
```
VITE_NEON_AUTH_URL=https://ep-weathered-snow-bihyuyv4.neonauth.c-5.ap-southeast-1.aws.neon.tech/neondb/auth
```

### Render/Railway (Backend)
```
BEYOND_BINARY_ENV=production
DATABASE_URL=postgresql://...
NEON_AUTH_BASE_URL=https://ep-weathered-snow-bihyuyv4.neonauth.c-5.ap-southeast-1.aws.neon.tech/neondb/auth
NEON_AUTH_JWKS_URL=https://ep-weathered-snow-bihyuyv4.neonauth.c-5.ap-southeast-1.aws.neon.tech/neondb/auth/.well-known/jwks.json
GEMINI_API_KEY=AIzaSy...
CORS_ORIGINS=https://your-site.netlify.app
APP_PUBLIC_URL=https://your-site.netlify.app
ISSUER_ADMIN_TOKEN=secure-random-token
```

---

**Status**: ✅ Neon Auth migration complete - Ready to deploy
