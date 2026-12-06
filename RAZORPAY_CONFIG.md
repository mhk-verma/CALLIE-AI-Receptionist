# Razorpay Configuration: Test vs Live Mode

## Overview

CALLIE AI uses Razorpay for payment processing. There are TWO separate environments:

1. **TEST MODE** - For development and testing (free, no real money)
2. **LIVE MODE** - For production (real money, real customers)

**CRITICAL:** Never mix test and live credentials. They are completely separate.

---

## Test Mode Configuration

### Purpose
- Development testing
- QA testing
- Verify payment flow without real money
- Test webhook handling
- Test subscription activation

### Test Credentials (Get from Razorpay Dashboard)

1. Log in to https://dashboard.razorpay.com
2. Click Settings → API Keys
3. Select **Test Mode** (toggle at top)
4. Copy:
   - **Key ID** (starts with `rzp_test_`)
   - **Key Secret** (starts with a long string)

### Environment Variables (Test Mode)

```bash
# Test Mode - Development
RAZORPAY_KEY_ID=rzp_test_ABCDEFGHIJKLMNOPQRSTUVWXYZ
RAZORPAY_KEY_SECRET=your_test_secret_here
```

### Test Payment Flow

1. User initiates payment on test site
2. Razorpay shows test checkout
3. User pays with **test card** (see below)
4. Razorpay sends test webhook
5. Server verifies test signature
6. Subscription activated in test database

### Test Cards (Razorpay)

Use these card numbers in test mode:

**Successful Payment:**
- Card: 4111 1111 1111 1111
- Expiry: Any future date
- CVV: Any 3 digits
- Name: Any name

**Failed Payment:**
- Card: 4111 1111 1111 1111
- But use wrong CVV or expired date

**International Card:**
- Card: 4242 4242 4242 4242

### Test Webhook

Webhook URL: `http://localhost:8000/api/webhooks/razorpay/` (for local testing)

Use ngrok or similar to test webhooks locally:
```bash
ngrok http 8000
```

Then configure Razorpay webhook with ngrok URL.

---

## Live Mode Configuration

### Purpose
- Production deployment
- Real customer payments
- Real money transactions
- Production subscription management

### Live Credentials (Get from Razorpay Dashboard)

1. Log in to https://dashboard.razorpay.com
2. Click Settings → API Keys
3. Select **Live Mode** (toggle at top)
4. Click "Generate Key" if not exists
5. Copy:
   - **Key ID** (starts with `rzp_live_`)
   - **Key Secret** (IMPORTANT: Copy immediately, shown only once)

### Environment Variables (Live Mode)

```bash
# Live Mode - Production
RAZORPAY_KEY_ID=rzp_live_ABCDEFGHIJKLMNOPQRSTUVWXYZ
RAZORPAY_KEY_SECRET=your_live_secret_here
```

### Production Webhook

Webhook URL: `https://your-domain.com/api/webhooks/razorpay/`

Configure in Razorpay Dashboard → Settings → Webhooks

### Webhook Secret (Live Mode)

1. In Razorpay Dashboard → Settings → Webhooks
2. Add your production webhook URL
3. Razorpay generates a webhook secret
4. Add to environment variables:
```bash
RAZORPAY_WEBHOOK_SECRET=your_webhook_secret_here
```

---

## How CALLIE AI Distinguishes Test vs Live

### Current Implementation

The application does NOT explicitly distinguish test vs live in code. It uses whatever credentials are configured in environment variables.

**This is the CORRECT approach:**
- Development environment → Test credentials
- Production environment → Live credentials
- Application code is identical
- Razorpay handles the difference

### Verification

The application verifies:
1. Payment signature (HMAC using secret)
2. Payment amount (₹50 hardcoded server-side)
3. Payment status (captured/failed)
4. Webhook signature
5. Idempotency (duplicate payment ID)

These verifications work identically in test and live mode.

---

## NEVER Do This

❌ **NEVER use live credentials in development**
❌ **NEVER use test credentials in production**
❌ **NEVER commit credentials to Git**
❌ **NEVER hardcode credentials in code**
❌ **NEVER share credentials via email/chat**
❌ **NEVER log secrets to console**

---

## Safe Credential Management

### Development (.env)
```bash
# Test Mode Only
RAZORPAY_KEY_ID=rzp_test_...
RAZORPAY_KEY_SECRET=test_secret_...
```

### Production (Render Environment Variables)
```bash
# Live Mode Only
RAZORPAY_KEY_ID=rzp_live_...
RAZORPAY_KEY_SECRET=live_secret_...
RAZORPAY_WEBHOOK_SECRET=webhook_secret_...
```

### .gitignore
```
.env
*.key
*.secret
```

---

## Testing Checklist

Before going live:

- [ ] Test complete payment flow in test mode
- [ ] Verify webhook signature verification
- [ ] Verify subscription activation
- [ ] Verify failed payment handling
- [ ] Verify renewal flow
- [ ] Verify idempotency (duplicate webhooks)
- [ ] Configure production webhook URL
- [ ] Switch to live credentials in production
- [ ] Remove all test credentials from production
- [ ] Make one real small payment to verify live flow
- [ ] Verify production webhook receives events
- [ ] Monitor first few real transactions

---

## Troubleshooting

### Test Payment Fails
- Verify test credentials are correct
- Verify you're in test mode in Razorpay dashboard
- Check webhook is configured correctly
- Check server logs for signature verification errors

### Live Payment Fails
- Verify live credentials are correct
- Verify webhook URL is publicly accessible
- Verify webhook secret matches Razorpay dashboard
- Check Render logs for errors
- Verify ALLOWED_HOSTS includes your domain

### Webhook Not Received
- Verify webhook URL is correct
- Verify URL is publicly accessible (not localhost)
- Check firewall rules
- Check Render logs for 404/500 errors
- Verify webhook is enabled in Razorpay dashboard

---

## Razorpay PAN/KYC Requirements

Razorpay may request PAN information during checkout for:
- Regulatory compliance (RBI requirements)
- High-value transactions
- Fraud prevention

**This is Razorpay's own compliance flow**, not something CALLIE AI controls.

- Do NOT attempt to bypass regulatory requirements
- This is standard for Indian payment gateways
- Users should provide valid PAN when requested
- This does not affect the application's server-side verification

---

## Current Application Status

✅ **Server-side price control:** Price hardcoded to ₹50 in backend
✅ **Signature verification:** HMAC verification implemented
✅ **Webhook verification:** Signature verification implemented
✅ **Idempotency:** Duplicate payment ID check implemented
✅ **Failed payment handling:** Subscriptions not activated on failure
✅ **Renewal flow:** Existing subscription reactivated, not duplicated

⚠️ **Configuration needed:** You must configure test or live credentials in environment variables
