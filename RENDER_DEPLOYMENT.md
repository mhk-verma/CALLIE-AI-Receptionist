# Render Deployment Guide for CALLIE AI

## Prerequisites

1. GitHub repository: https://github.com/mhk-verma/CALLIE-AI-Receptionist
2. Render account (free tier available)
3. Razorpay account (for payments)
4. SendGrid account (recommended for email) or SMTP credentials

---

## Step 1: Push Latest Changes to GitHub

Ensure all changes are committed and pushed to GitHub:

```bash
git add .
git commit -m "Production SaaS transformation complete"
git push origin main
```

---

## Step 2: Create PostgreSQL Database on Render

1. Go to Render Dashboard
2. Click "New +" → "PostgreSQL"
3. Name: `callie-ai-db`
4. Database: `callie_ai`
5. User: `callie_user`
6. Region: Choose nearest to your users
7. Plan: Free (for development) or paid for production
8. Click "Create Database"

**Important:** Copy the Internal Database URL from the database dashboard. You'll need this as `DATABASE_URL`.

---

## Step 3: Create Web Service on Render

1. Go to Render Dashboard
2. Click "New +" → "Web Service"
3. Connect your GitHub repository
4. Configure build settings:

**Build & Deploy:**
- Runtime: Python 3
- Build Command: `pip install -r requirements.txt`
- Start Command: `gunicorn config.wsgi:application --bind 0.0.0.0:$PORT`

**Environment Variables (CRITICAL):**

### Required for All Deployments:
```
DEBUG=False
SECRET_KEY=<generate a secure random string>
ALLOWED_HOSTS=callie-ai-receptionist.onrender.com,www.yourdomain.com
CSRF_TRUSTED_ORIGINS=https://callie-ai-receptionist.onrender.com,https://www.yourdomain.com
SECURE_SSL_REDIRECT=True
SESSION_COOKIE_SECURE=True
CSRF_COOKIE_SECURE=True
```

### Database (Render auto-provides this):
```
DATABASE_URL=<paste from PostgreSQL database dashboard>
```

### Email (Choose ONE):

**Option A: SendGrid (Recommended):**
```
SENDGRID_API_KEY=your-sendgrid-api-key
SENDGRID_SENDER=noreply@yourdomain.com
```

**Option B: SMTP:**
```
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=your-email@gmail.com
EMAIL_HOST_PASSWORD=your-app-password
DEFAULT_FROM_EMAIL=noreply@yourdomain.com
```

### Payment (REQUIRED for production):
```
RAZORPAY_KEY_ID=your-razorpay-key-id
RAZORPAY_KEY_SECRET=your-razorpay-key-secret
```

### AI Provider (Optional):
```
AI_PROVIDER=demo
# Or configure real provider:
# GROQ_API_KEY=your-groq-key
# OPENAI_API_KEY=your-openai-key
# ANTHROPIC_API_KEY=your-anthropic-key
```

### Twilio (Optional - for live phone):
```
TWILIO_ACCOUNT_SID=your-twilio-sid
TWILIO_AUTH_TOKEN=your-twilio-token
TWILIO_PHONE_NUMBER=your-twilio-number
```

5. Click "Create Web Service"

---

## Step 4: Configure Custom Domain (Optional)

1. Go to your web service on Render
2. Click "Domains"
3. Add custom domain (e.g., `callie.ai`)
4. Update DNS records as instructed by Render
5. Update `ALLOWED_HOSTS` and `CSRF_TRUSTED_ORIGINS` in environment variables

---

## Step 5: Run Migrations

Render should automatically run migrations via the Procfile. However, if needed:

1. Go to your web service
2. Click "Manual Deploy"
3. Select "Build & Deploy"
4. This will run: `python manage.py migrate --noinput && python manage.py collectstatic --noinput`

---

## Step 6: Create Superuser for Admin

1. Go to your web service → "Shell"
2. Run: `python manage.py createsuperuser`
3. Follow prompts to create admin account
4. Access admin at: `https://your-app.onrender.com/admin/`

---

## Step 7: Test the Application

### Test Registration:
1. Visit: `https://your-app.onrender.com/accounts/signup/`
2. Register with email and password
3. Check email for verification link

### Test Email Verification:
1. Click verification link from email
2. Should redirect to login with success message

### Test Login:
1. Login with verified email and password
2. Should redirect to onboarding

### Test Onboarding:
1. Complete all onboarding steps
2. Should create business records in database

### Test Payment:
1. Visit: `https://your-app.onrender.com/subscriptions/`
2. Click "Get Started" or "Renew"
3. Complete Razorpay payment (use test mode initially)
4. Verify subscription is activated

### Test Dashboard:
1. Visit: `https://your-app.onrender.com/dashboard/`
2. Verify real data is displayed
3. Check subscription status

---

## Step 8: Configure Razorpay Webhook

1. Go to Razorpay Dashboard → Settings → Webhooks
2. Add webhook URL: `https://your-app.onrender.com/api/webhooks/razorpay/`
3. Secret: Generate and copy webhook secret
4. Add to Render environment variables: `RAZORPAY_WEBHOOK_SECRET=your-secret`
5. Select events: `payment.captured`, `payment.failed`

---

## Troubleshooting

### Issue: 500 Error on Load
- Check Render logs for error details
- Verify `DATABASE_URL` is correct
- Verify all environment variables are set
- Run `python manage.py check` in shell

### Issue: Static Files Not Loading
- Verify `collectstatic` ran successfully
- Check WhiteNoise is in INSTALLED_APPS
- Verify STATIC_ROOT is set correctly

### Issue: Email Not Sending
- Verify SendGrid API key is correct
- Verify sender email is verified in SendGrid
- Check Render logs for email errors
- Try SMTP as fallback

### Issue: Payment Not Processing
- Verify Razorpay keys are correct
- Check webhook is configured
- Verify webhook signature verification
- Check payment status in Razorpay dashboard

### Issue: CSRF Errors
- Verify `CSRF_TRUSTED_ORIGINS` includes your domain
- Verify cookies are secure in production
- Check ALLOWED_HOSTS includes your domain

---

## Security Checklist

- [ ] DEBUG=False in production
- [ ] SECRET_KEY is a secure random string
- [ ] ALLOWED_HOSTS configured correctly
- [ ] CSRF_TRUSTED_ORIGINS configured correctly
- [ ] SECURE_SSL_REDIRECT=True
- [ ] SESSION_COOKIE_SECURE=True
- [ ] CSRF_COOKIE_SECURE=True
- [ ] Database credentials not in code
- [ ] API keys not in code
- [ ] Payment secrets not in frontend
- [ ] .env file in .gitignore
- [ ] No secrets in Git history

---

## Monitoring

### Check Logs:
- Render Dashboard → Web Service → Logs
- Look for errors, warnings, security events

### Database Monitoring:
- Render Dashboard → PostgreSQL → Metrics
- Monitor connection count, storage usage

### Backup Strategy:
- Render automatically backs up PostgreSQL daily
- For manual backups: Use pg_dump in Render shell

---

## Scaling

### When to Scale Up:
- High CPU usage (>80%)
- High memory usage (>80%)
- Slow response times
- Database connection limits

### Scaling Options:
- Upgrade Render plan (more RAM/CPU)
- Use Redis for caching (optional)
- Use CDN for static assets (optional)
- Consider load balancing for high traffic

---

## Cost Estimate (Render Free Tier)

- PostgreSQL Free: $0/month
- Web Service Free: $0/month (with spin-down)
- Paid Web Service: ~$7/month (Basic)
- SendGrid Free: 100 emails/day
- Razorpay: Pay per transaction

**Estimated Minimum Production Cost:** ~$7/month + Razorpay fees

---

## Support

For issues with:
- **Render:** https://render.com/docs
- **Razorpay:** https://razorpay.com/docs
- **SendGrid:** https://sendgrid.com/docs
- **Django:** https://docs.djangoproject.com
