# ⚡ Quick Start Guide

Get your Jira Daily Digest running in 5 minutes.

---

## Step 1: Install (30 seconds)

```bash
cd /path/to/jira-agent
./setup.sh
```

Or manually:
```bash
pip3 install -r requirements.txt
cp .env.example .env
```

---

## Step 2: Get Your Credentials (3 minutes)

### Jira API Token
1. Visit: [https://id.atlassian.com/manage-profile/security/api-tokens](https://id.atlassian.com/manage-profile/security/api-tokens)
2. Click "Create API token"
3. Copy the token

### Gmail App Password
1. Enable 2FA on Google account (if not already)
2. Visit: [https://myaccount.google.com/apppasswords](https://myaccount.google.com/apppasswords)
3. Select "Mail" → "Other (Custom name)" → "Generate"
4. Copy the 16-character password

### AI API Key (Choose One)

**Option 1: OpenAI (Recommended - Default)**
1. Visit: [https://platform.openai.com/api-keys](https://platform.openai.com/api-keys)
2. Create a new key
3. Copy it (starts with `sk-proj-`)

**Option 2: Anthropic Claude**
1. Visit: [https://console.anthropic.com/settings/keys](https://console.anthropic.com/settings/keys)
2. Create a new key
3. Copy it (starts with `sk-ant-`)

---

## Step 3: Configure `.env` (1 minute)

```bash
nano .env
```

Fill in these required values:

**Jira Configuration:**
```bash
JIRA_BASE_URL=https://YOUR-DOMAIN.atlassian.net
JIRA_EMAIL=your-email@company.com
JIRA_API_TOKEN=paste_jira_token_here
JIRA_PROJECT_KEY=YOURPROJECT
```

**AI Provider (choose one):**
```bash
# Option 1: OpenAI (default - recommended)
AI_PROVIDER=openai
OPENAI_API_KEY=sk-proj-paste_here

# Option 2: Anthropic Claude
# AI_PROVIDER=anthropic
# ANTHROPIC_API_KEY=sk-ant-paste_here
```

**Email Configuration:**
```bash
SMTP_EMAIL=your-email@gmail.com
SMTP_PASSWORD=paste_app_password_here
SMTP_TO=recipient@company.com
```

Save and exit (`Ctrl+X`, then `Y`, then `Enter`).

---

## Step 4: Test It (30 seconds)

```bash
# Preview without sending
python3 jira_agent.py --dry-run
```

If you see a nice markdown digest, you're golden! ✅

---

## Step 5: Schedule It (1 minute)

```bash
# Get your paths
which python3  # Copy this path
pwd            # Copy this path

# Edit crontab
crontab -e

# Add this line (replace paths):
0 9 * * 1-5 cd /YOUR/PROJECT/PATH && /YOUR/PYTHON/PATH jira_agent.py >> /tmp/jira-digest.log 2>&1
```

Save and exit.

Verify:
```bash
crontab -l
```

---

## ✅ You're Done!

You'll receive a digest every weekday at 9 AM.

### Monitor It

```bash
# Watch logs
tail -f /tmp/jira-digest.log

# Test manually anytime
python3 jira_agent.py --dry-run
```

### Common Issues

**"Authentication failed"**
- Make sure you're using API tokens, not passwords
- Jira: API token from security settings
- Gmail: App Password (not regular password)

**"No issues found"**
- Check your project key is correct
- Try `--days 3` to look back further

**Cron not running**
- Check logs: `tail /tmp/jira-digest.log`
- Test manually first: `python3 jira_agent.py --dry-run`
- Use absolute paths in crontab

---

## Advanced Usage

```bash
# Monday special: look back 3 days (covers weekend)
python3 jira_agent.py --days 3

# Print to console AND email
python3 jira_agent.py --output all

# Skip AI, see raw data
python3 jira_agent.py --no-ai --output console

# Multi-project support
# Configure JIRA_PROJECT_KEYS=PROJ1,PROJ2 in .env
python3 jira_agent.py                 # Processes all configured projects
python3 jira_agent.py --project PROJ1 # Process only PROJ1
```

---

**Need help?** See `README.md` for detailed docs and troubleshooting.
