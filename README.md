# 🔔 Jira Daily Digest Agent

AI-powered daily email summaries of your Jira project with sprint risk analysis.

Built with Python 3.10+, Jira REST API v3, OpenAI (GPT-4o-mini) / Anthropic Claude (Sonnet 4).

---

## ✨ Features

- **📧 Daily Email Digests** — Clean markdown summaries delivered to your inbox
- **🤖 AI-Powered** — OpenAI GPT or Anthropic Claude analyzes patterns and generates actionable insights
- **⚠️ Sprint Risk Analysis** — Auto-flags cards at risk of missing sprint deadlines
- **🏷️ Epic Tracking** — Shows parent Epic for every issue in the digest
- **📊 Smart Changelog Parsing** — Tracks status changes, reassignments, priority shifts
- **🔄 Cron-Ready** — Set it and forget it with automated scheduling
- **🛡️ Production-Grade** — Error handling, rate limiting, pagination, retries

---

## 🔄 How It Works

```mermaid
flowchart TD
    Start([Run jira_agent.py]) --> LoadConfig[Load Configuration<br/>from .env file]
    LoadConfig --> Validate{Validate<br/>Credentials}
    Validate -->|Missing| Error1[❌ Exit with Error]
    Validate -->|Valid| InitJira[Initialize Jira Client]

    InitJira --> FetchCreated[📥 Fetch Created Issues<br/>Last N days]
    FetchCreated --> FetchUpdated[📥 Fetch Updated Issues<br/>Last N days]
    FetchUpdated --> FetchSprint[📥 Fetch Active Sprint<br/>Get sprint details]

    FetchSprint --> HasSprint{Active<br/>Sprint?}
    HasSprint -->|No| NoSprintData[No Sprint Analysis]
    HasSprint -->|Yes| FetchSprintIssues[📥 Fetch Sprint Issues]

    FetchSprintIssues --> AnalyzeSprint[🔍 Analyze Sprint Risks<br/>Calculate days remaining]
    AnalyzeSprint --> ClassifyRisk[Classify Each Issue]

    ClassifyRisk --> CheckTodo{Status =<br/>To Do?}
    CheckTodo -->|Yes| TodoDays{Days<br/>Remaining}
    CheckTodo -->|No| CheckProgress{Status =<br/>In Progress?}

    TodoDays -->|≤3 days| HighRisk1[🔴 High Risk]
    TodoDays -->|≤5 days| MediumRisk1[🟡 Medium Risk]
    TodoDays -->|>5 days| OnTrack1[🟢 On Track]

    CheckProgress -->|Yes| ProgressDays{Days<br/>Remaining}
    CheckProgress -->|No| CheckDone{Status =<br/>Done?}

    ProgressDays -->|≤2 days| HighRisk2[🔴 High Risk]
    ProgressDays -->|≤3 days| MediumRisk2[🟡 Medium Risk]
    ProgressDays -->|>3 days| OnTrack2[🟢 On Track]

    CheckDone -->|Yes| Completed[✅ Completed]
    CheckDone -->|No| OnTrack3[🟢 On Track]

    HighRisk1 --> CollectRisks[Collect All Risk Data]
    MediumRisk1 --> CollectRisks
    OnTrack1 --> CollectRisks
    HighRisk2 --> CollectRisks
    MediumRisk2 --> CollectRisks
    OnTrack2 --> CollectRisks
    OnTrack3 --> CollectRisks
    Completed --> CollectRisks
    NoSprintData --> CollectRisks

    CollectRisks --> NoAI{--no-ai<br/>flag?}
    NoAI -->|Yes| OutputRaw[📄 Output Raw JSON]
    NoAI -->|No| ChooseAI{AI<br/>Provider}

    ChooseAI -->|OpenAI| CallOpenAI[🤖 Call GPT-4o-mini<br/>Generate summary]
    ChooseAI -->|Anthropic| CallClaude[🤖 Call Claude Sonnet<br/>Generate summary]

    CallOpenAI --> FormatDigest[📝 Format Digest<br/>Markdown with sections]
    CallClaude --> FormatDigest

    FormatDigest --> BuildSubject[📬 Build Email Subject<br/>Include stats & risk count]

    BuildSubject --> CheckOutput{Output<br/>Mode}
    CheckOutput -->|console| PrintConsole[🖥️ Print to Console]
    CheckOutput -->|email| CheckDryRun{--dry-run<br/>flag?}
    CheckOutput -->|all| PrintConsole2[🖥️ Print to Console]

    CheckDryRun -->|Yes| PrintEmail[🖥️ Print Email Preview]
    CheckDryRun -->|No| SendEmail[📧 Send via Gmail SMTP]

    PrintConsole2 --> CheckDryRun

    SendEmail --> Success{Email<br/>Sent?}
    Success -->|Yes| Done[✅ Done]
    Success -->|No| Error2[❌ Exit with Error]

    PrintConsole --> Done
    PrintEmail --> Done
    OutputRaw --> Done

    style Start fill:#e1f5e1
    style Done fill:#e1f5e1
    style Error1 fill:#ffe1e1
    style Error2 fill:#ffe1e1
    style HighRisk1 fill:#ffcccc
    style HighRisk2 fill:#ffcccc
    style MediumRisk1 fill:#fff4cc
    style MediumRisk2 fill:#fff4cc
    style OnTrack1 fill:#ccffcc
    style OnTrack2 fill:#ccffcc
    style OnTrack3 fill:#ccffcc
    style Completed fill:#ccffcc
    style CallOpenAI fill:#e1f0ff
    style CallClaude fill:#e1f0ff
    style SendEmail fill:#ffe1f5
```

### Key Components

| Component | Responsibility |
|-----------|----------------|
| **jira_agent.py** | Main orchestrator - handles CLI args, coordinates all modules |
| **config.py** | Loads and validates .env configuration |
| **jira_client.py** | Jira REST API v3 client - fetches issues, sprints, boards |
| **sprint_analyzer.py** | Risk analysis engine - classifies issues based on days remaining |
| **summarizer.py** | AI integration - calls OpenAI/Anthropic to generate digest |
| **emailer.py** | Email delivery - sends formatted digest via Gmail SMTP |

---

## 🚀 Quick Start

### 1. Install Dependencies

```bash
cd /path/to/jira-agent
pip install -r requirements.txt
```

### 2. Configure Environment

```bash
# Copy the example config
cp .env.example .env

# Edit with your credentials
nano .env  # or use any text editor
```

Fill in these required values:

| Variable | How to Get It |
|----------|---------------|
| `JIRA_BASE_URL` | Your Jira URL (e.g., `https://company.atlassian.net`) |
| `JIRA_EMAIL` | Your Jira account email |
| `JIRA_API_TOKEN` | [Create token](https://id.atlassian.com/manage-profile/security/api-tokens) |
| `JIRA_PROJECT_KEY` | Project key from Jira (e.g., `PROJ`) |
| `AI_PROVIDER` | `openai` (default) or `anthropic` |
| `OPENAI_API_KEY` | [Get API key](https://platform.openai.com/api-keys) (if using OpenAI) |
| `ANTHROPIC_API_KEY` | [Get API key](https://console.anthropic.com/settings/keys) (if using Anthropic) |
| `SMTP_EMAIL` | Your Gmail address |
| `SMTP_PASSWORD` | Gmail App Password (see below) |
| `SMTP_TO` | Comma-separated recipients |

### 3. Test It

```bash
# Dry run - preview output without sending email
python3 jira_agent.py --dry-run

# Send a real email
python3 jira_agent.py
```

### 4. Schedule It

```bash
# Edit your crontab
crontab -e

# Add this line (update path to your project):
0 9 * * 1-5 cd /path/to/jira-agent && /usr/bin/python3 jira_agent.py >> /tmp/jira-digest.log 2>&1
```

**Monday lookback adjustment** (covers weekend):
```bash
# Monday: 3 days back, Tue-Fri: 1 day back
0 9 * * 1 cd /path/to/jira-agent && /usr/bin/python3 jira_agent.py --days 3 >> /tmp/jira-digest.log 2>&1
0 9 * * 2-5 cd /path/to/jira-agent && /usr/bin/python3 jira_agent.py >> /tmp/jira-digest.log 2>&1
```

### 5. Verify

```bash
# Check cron is scheduled
crontab -l

# Monitor logs
tail -f /tmp/jira-digest.log
```

---

## 🔑 How to Get Credentials

### Jira API Token

1. Go to [https://id.atlassian.com/manage-profile/security/api-tokens](https://id.atlassian.com/manage-profile/security/api-tokens)
2. Click **Create API token**
3. Give it a name (e.g., "Jira Daily Digest")
4. Copy the token and paste into `.env` as `JIRA_API_TOKEN`

### Gmail App Password

**IMPORTANT:** You must use an App Password, not your regular Gmail password.

1. **Enable 2-Factor Authentication** on your Google account (required for App Passwords)
2. Go to [https://myaccount.google.com/apppasswords](https://myaccount.google.com/apppasswords)
3. Select "Mail" and "Other (Custom name)"
4. Enter "Jira Daily Digest" as the name
5. Click **Generate**
6. Copy the 16-character password (spaces don't matter)
7. Paste into `.env` as `SMTP_PASSWORD`

### AI API Key (Choose One)

**Option 1: OpenAI (Default - Recommended)**

1. Go to [https://platform.openai.com/api-keys](https://platform.openai.com/api-keys)
2. Create a new API key
3. Copy and paste into `.env` as `OPENAI_API_KEY`
4. Set `AI_PROVIDER=openai` (or omit, as it's the default)

**Models available:** `gpt-4o-mini` (default, fast & cheap), `gpt-4o` (most capable), `gpt-4-turbo`

**Option 2: Anthropic Claude**

1. Go to [https://console.anthropic.com/settings/keys](https://console.anthropic.com/settings/keys)
2. Create a new API key
3. Copy and paste into `.env` as `ANTHROPIC_API_KEY`
4. Set `AI_PROVIDER=anthropic`

**Models available:** `claude-sonnet-4-20250514` (default, balanced), `claude-opus-4-20250514` (most capable)

---

## 📖 Usage

### Basic Commands

```bash
# Default: 1-day lookback, send email
python3 jira_agent.py

# Look back 3 days (useful for Mondays)
python3 jira_agent.py --days 3

# Preview output without sending
python3 jira_agent.py --dry-run

# Print to console AND send email
python3 jira_agent.py --output all

# Skip AI, output raw data
python3 jira_agent.py --no-ai --output console
```

### Command-Line Options

| Option | Description |
|--------|-------------|
| `--days N` | Days to look back (default: from `LOOKBACK_DAYS` env or 1) |
| `--dry-run` | Print to console instead of sending email |
| `--no-ai` | Skip AI generation, output raw data |
| `--output {console,email,all}` | Delivery target (default: email) |
| `--project KEY` | Process only specific project (if multiple configured) |

---

## ⚙️ Configuration

All configuration is done via the `.env` file. See `.env.example` for full documentation.

### Required Configuration

| Variable | Description | Example |
|----------|-------------|---------|
| `JIRA_BASE_URL` | Your Jira instance URL | `https://company.atlassian.net` |
| `JIRA_EMAIL` | Your Jira email | `you@company.com` |
| `JIRA_API_TOKEN` | Jira API token | `ATATT3x...` |
| `JIRA_PROJECT_KEY` | Single project key (or use `JIRA_PROJECT_KEYS` for multiple) | `PROJ` |
| `AI_PROVIDER` | AI provider: `openai` or `anthropic` | `openai` (default) |
| `OPENAI_API_KEY` or `ANTHROPIC_API_KEY` | API key for chosen provider | `sk-proj-...` |
| `SMTP_EMAIL` | Gmail sender address | `you@gmail.com` |
| `SMTP_PASSWORD` | Gmail App Password (16 chars) | `abcd efgh ijkl mnop` |
| `SMTP_TO` | Recipient email(s) (comma-separated) | `team@company.com` |

### Optional Configuration

**Multi-Project Support:**
```bash
# Process multiple projects (sends separate digest per project)
JIRA_PROJECT_KEYS=PROJ1,PROJ2,PROJ3
```

**Status Mappings (customize for your Jira workflow - these are examples):**
```bash
# Define which statuses mean "To Do", "In Progress", "Done" (case-insensitive, comma-separated)
JIRA_TODO_STATES=To Do,Open,Rework,Backlog
JIRA_IN_PROGRESS_STATES=In Progress,In Review,In Development
JIRA_DONE_STATES=Done,Closed,Resolved,Deployed,Released
```

**Note:** These are example values. The actual defaults in config.py are:
- `JIRA_TODO_STATES`: "to do,backlog,open,new"
- `JIRA_IN_PROGRESS_STATES`: "in progress,in review,in development"
- `JIRA_DONE_STATES`: "Done,Closed,Resolved"

Customize these in your `.env` file to match your Jira board's workflow.

**Sprint Risk Thresholds (customize based on team velocity):**
```bash
# High risk flags (🔴): Issues that need immediate attention
RISK_HIGH_TODO_DAYS=3          # "To Do" with ≤3 days left
RISK_HIGH_IN_PROGRESS_DAYS=2   # "In Progress" with ≤2 days left

# Medium risk warnings (🟡): Issues to watch closely
RISK_MEDIUM_TODO_DAYS=5        # "To Do" with ≤5 days left
RISK_MEDIUM_IN_PROGRESS_DAYS=3 # "In Progress" with ≤3 days left
```

**AI Model Selection:**
```bash
# OpenAI models
OPENAI_MODEL=gpt-4o-mini       # Fast & cheap (default)
# OPENAI_MODEL=gpt-4o          # Most capable
# OPENAI_MODEL=gpt-4-turbo     # Balanced

# Anthropic models
ANTHROPIC_MODEL=claude-sonnet-4-20250514  # Balanced (default)
# ANTHROPIC_MODEL=claude-opus-4-20250514  # Most capable

# AI response tuning (optimized for comprehensive digests)
AI_MAX_TOKENS=8192             # Max response length (default: 8192, allows 20+ risk items)
AI_TEMPERATURE=0.1             # Sampling temperature (default: 0.1, deterministic output)
```

**Other Settings:**
```bash
LOOKBACK_DAYS=1                # Default days to look back (default: 1)
```

---

## 📊 Example Output

The digest uses plain text format with bullet points for easy scanning:

```
🌅 JIRA DAILY DIGEST — PROJ 2024-03-15
Sprint: Sprint 23 | 4 days remaining

📊 OVERVIEW
• 12 issues updated, 3 new issues created, 2 completed yesterday

🆕 NEW ISSUES
• PROJ-456 — Add user authentication
  Epic: [EPIC-10] Auth System Overhaul
  Priority: High | Assigned: John Smith
  Link: https://company.atlassian.net/browse/PROJ-456
• PROJ-457 — Fix mobile layout bug
  Epic: No Epic
  Priority: Medium | Assigned: Unassigned
  Link: https://company.atlassian.net/browse/PROJ-457

🔀 STATUS CHANGES
• PROJ-123 — Payment integration: To Do → In Progress (by Sarah Jones)
  Epic: [EPIC-12] Payments Infrastructure
  Link: https://company.atlassian.net/browse/PROJ-123
• PROJ-234 — API refactor: In Progress → Done (by Mike Chen)
  Epic: [EPIC-8] Technical Debt
  Link: https://company.atlassian.net/browse/PROJ-234

✅ COMPLETED YESTERDAY
• PROJ-234 — API refactor (completed by Mike Chen)
  Epic: [EPIC-8] Technical Debt
  Link: https://company.atlassian.net/browse/PROJ-234
• PROJ-345 — Update docs (completed by Alice Wang)
  Epic: No Epic
  Link: https://company.atlassian.net/browse/PROJ-345

⚠️ SPRINT RISK REPORT
Sprint ends: 2024-03-19

High Risk (🔴):
• PROJ-111 — Database migration — Still in "To Do" with 4 days left
  Epic: [EPIC-15] Infrastructure Updates
  Link: https://company.atlassian.net/browse/PROJ-111

Medium Risk (🟡):
• PROJ-222 — Email notifications — In "In Progress" with 4 days left
  Epic: [EPIC-10] Auth System Overhaul
  Link: https://company.atlassian.net/browse/PROJ-222

On Track: 8 issues (🟢)

💡 ACTION ITEMS
• PROJ-457 is Medium priority but unassigned — needs an owner
• PROJ-111 is High priority in To Do with only 4 days remaining in sprint
• 2 cards marked as blockers still in In Progress status
```

---

## 🛠️ Troubleshooting

### "Authentication failed" (Jira)

- ✅ Make sure you're using an **API token**, not your Jira password
- ✅ Check that `JIRA_EMAIL` matches the account that created the token
- ✅ Verify the token hasn't expired or been revoked

### "SMTP authentication failed"

- ✅ You **must** use a Gmail App Password, not your regular password
- ✅ Ensure 2FA is enabled on your Google account
- ✅ Check for spaces in the App Password (they don't matter, but remove them to be safe)
- ✅ Try generating a new App Password

### "No board found for project"

- ✅ Verify your project key is correct in `.env`
- ✅ Make sure your Jira account has access to the project
- ✅ Check that the project has at least one board configured

### "Rate limited"

- The agent automatically retries with backoff
- If it persists, reduce the lookback period or run less frequently

### Cron job not running

```bash
# Check cron service is running (macOS)
sudo launchctl list | grep cron

# Check logs
tail -f /tmp/jira-digest.log

# Test manually first
cd /path/to/jira-agent
python3 jira_agent.py --dry-run

# Make sure paths are absolute in crontab
which python3  # Use this path in crontab
pwd            # Use this path in crontab
```

### No issues found

- ✅ Check your project key is correct
- ✅ Verify there were actually changes in the lookback period
- ✅ Try increasing `--days` to look back further

---

## 🧩 Project Structure

```
jira-digest-agent/
├── jira_agent.py          # Main orchestrator (run this)
├── jira_client.py         # Jira REST API client
├── sprint_analyzer.py     # Sprint risk analysis
├── summarizer.py          # Claude AI summarization
├── emailer.py             # Gmail SMTP delivery
├── config.py              # Environment config loader
├── .env                   # Your credentials (DO NOT COMMIT)
├── .env.example           # Template for .env
├── requirements.txt       # Python dependencies
├── README.md              # This file
└── crontab.example        # Cron scheduling examples
```

---

## 🔒 Security Notes

- ✅ **Never commit `.env`** — it contains sensitive credentials
- ✅ Add `.env` to `.gitignore` if using version control
- ✅ Use API tokens and App Passwords, never real passwords
- ✅ Rotate credentials regularly
- ✅ Restrict file permissions: `chmod 600 .env`

---

## 🎯 Sprint Risk Logic

| Status | Days Remaining | Risk Level |
|--------|----------------|------------|
| To Do / Backlog | ≤ 3 days | 🔴 High Risk |
| To Do / Backlog | ≤ 5 days | 🟡 Medium Risk |
| In Progress | ≤ 2 days | 🔴 High Risk |
| In Progress | ≤ 3 days | 🟡 Medium Risk |
| Everything else | Any | 🟢 On Track |
| Done / Closed / Resolved | Any | ✅ Completed |

**Done states** are configurable via `JIRA_DONE_STATES` in `.env`.

---

## 📝 Configuration Reference

### Required Variables

| Variable | Description | Example |
|----------|-------------|---------|
| `JIRA_BASE_URL` | Jira instance URL | `https://company.atlassian.net` |
| `JIRA_EMAIL` | Jira account email | `you@company.com` |
| `JIRA_API_TOKEN` | Jira API token | `ATATT3x...` |
| `JIRA_PROJECT_KEY` | Project key | `PROJ` |
| `ANTHROPIC_API_KEY` | Claude API key | `sk-ant-...` |
| `SMTP_EMAIL` | Gmail address | `you@gmail.com` |
| `SMTP_PASSWORD` | Gmail App Password | `abcd efgh ijkl mnop` |
| `SMTP_TO` | Recipients (comma-separated) | `team@company.com,manager@company.com` |

### Optional Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `JIRA_DONE_STATES` | Done status names (comma-separated) | `Done,Closed,Resolved` |
| `LOOKBACK_DAYS` | Default lookback period | `1` |

---

## 🤝 Support

- **Issues**: Check the Troubleshooting section above
- **Jira API Docs**: [https://developer.atlassian.com/cloud/jira/platform/rest/v3/](https://developer.atlassian.com/cloud/jira/platform/rest/v3/)
- **Claude API Docs**: [https://docs.anthropic.com/](https://docs.anthropic.com/)

---

## 📜 License

MIT License - Use freely, modify as needed.

---

## 🎉 Tips & Best Practices

1. **Test before scheduling**: Always run `--dry-run` first
2. **Monday adjustment**: Use `--days 3` on Mondays to cover weekends
3. **Multiple projects**: Create separate `.env` files and directories for each project
4. **Customize risk thresholds**: Edit `sprint_analyzer.py` to match your team's sprint cadence
5. **Log rotation**: Set up logrotate for `/tmp/jira-digest.log` if running long-term
6. **Monitor failures**: Set up alerts on cron job failures (e.g., with `MAILTO` in crontab)

---

**Built with ❤️ for engineering teams who want to stay in sync without constant Jira checking.**
