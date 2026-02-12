# 🏗️ Jira Daily Digest Agent - Project Overview

## Architecture

This agent follows a clean, modular architecture with clear separation of concerns:

```
┌─────────────┐
│ jira_agent  │  Main orchestrator - CLI, error handling, workflow
└──────┬──────┘
       │
       ├─────► jira_client.py      # Jira REST API v3 + Agile API
       │                           # - Fetch issues, changelogs, sprints
       │                           # - Pagination, retries, rate limiting
       │
       ├─────► sprint_analyzer.py  # Risk assessment logic
       │                           # - Calculate days remaining
       │                           # - Categorize by risk (🔴🟡🟢)
       │                           # - Filter completed issues
       │
       ├─────► summarizer.py       # AI integration (OpenAI/Anthropic)
       │                           # - Structure data for AI
       │                           # - Generate markdown digest
       │                           # - Fallback formatting
       │
       ├─────► emailer.py          # Gmail SMTP delivery
       │                           # - SSL connection
       │                           # - Dry-run support
       │                           # - Multi-recipient
       │
       └─────► config.py           # Environment config
                                   # - Load from .env
                                   # - Validation
                                   # - Defaults
```

---

## Component Details

### 1. `jira_client.py` - API Integration

**Responsibilities:**
- Connect to Jira REST API v3 and Agile API v1
- Authenticate with BasicAuth (email + API token)
- Fetch issues, changelogs, sprints, boards

**Key Methods:**
- `get_updated_issues(days_back)` - Issues updated in last N days with full changelog
- `get_created_issues(days_back)` - New issues created in last N days
- `get_active_sprint()` - Current active sprint with dates
- `get_sprint_issues(sprint_id)` - All issues in a sprint
- `get_board_id()` - Auto-discover board ID from project key

**Features:**
- ✅ Automatic pagination (handles 50-100 item limits)
- ✅ Rate limit handling with backoff (429 errors)
- ✅ Auth error detection (401, 403)
- ✅ Server error retries with exponential backoff (5xx)
- ✅ Timeout handling
- ✅ Changelog parsing for status, assignee, priority, label changes

**Error Handling:**
- Validates credentials
- Retries transient errors
- Clear error messages for users

---

### 2. `sprint_analyzer.py` - Risk Assessment

**Responsibilities:**
- Analyze sprint completion risk
- Calculate days remaining
- Categorize issues by risk level

**Risk Logic:**

| Status | Days Remaining | Risk |
|--------|----------------|------|
| Status | Days Remaining | Risk |
|--------|----------------|------|
| To Do states (configurable) | ≤ 3 days (configurable) | 🔴 High |
| To Do states (configurable) | ≤ 5 days (configurable) | 🟡 Medium |
| In Progress states (configurable) | ≤ 2 days (configurable) | 🔴 High |
| In Progress states (configurable) | ≤ 3 days (configurable) | 🟡 Medium |
| All other incomplete | Any | 🟢 On Track |
| Done states (configurable) | Any | ✅ Done |

**Key Methods:**
- `analyze_sprint(sprint, issues)` - Full sprint analysis
- `get_completed_yesterday(issues)` - Filter recently completed
- `_assess_risk(status, days_remaining)` - Risk categorization

**Configurability (via `.env`):**
- **Status Mappings:**
  - `JIRA_TODO_STATES` - Default: "to do,backlog,open,new"
  - `JIRA_IN_PROGRESS_STATES` - Default: "in progress,in review,in development"
  - `JIRA_DONE_STATES` - Default: "Done,Closed,Resolved"
- **Risk Thresholds:**
  - `RISK_HIGH_TODO_DAYS` - Default: 3
  - `RISK_HIGH_IN_PROGRESS_DAYS` - Default: 2
  - `RISK_MEDIUM_TODO_DAYS` - Default: 5
  - `RISK_MEDIUM_IN_PROGRESS_DAYS` - Default: 3

---

### 3. `summarizer.py` - AI Intelligence

**Responsibilities:**
- Transform raw Jira data into actionable insights
- Generate clean, scannable markdown
- Provide AI-powered recommendations

**Supported AI Providers:**
- **OpenAI** (default): GPT-4o-mini, GPT-4o, GPT-4-turbo
- **Anthropic**: Claude Sonnet 4, Claude Opus 4

**How It Works:**
1. Structures all data as JSON
2. Sends to chosen AI provider with specific system prompt
3. Receives formatted markdown digest
4. Falls back to basic formatting if AI fails

**Configurability (via `.env`):**
- `AI_PROVIDER` - `openai` (default) or `anthropic`
- `OPENAI_MODEL` - Default: `gpt-4o-mini`
- `ANTHROPIC_MODEL` - Default: `claude-sonnet-4-20250514`
- `AI_MAX_TOKENS` - Default: 4096
- `AI_TEMPERATURE` - Default: 0.7 (OpenAI only)

**Output Sections:**
- 📊 Overview (counts and totals)
- 🆕 New Issues (with priority and assignee)
- 🔀 Status Changes (who moved what)
- ✅ Completed Yesterday (who finished what)
- 👤 Reassignments (ownership changes)
- ⚠️ Sprint Risk Report (categorized by risk)
- 💡 Action Items (AI-generated insights)

**AI Prompt Engineering:**
- Instructs AI to be concise (1 line per bullet)
- Always include Epic information and Jira links
- Omit empty sections
- Generate 2-4 smart action items based on patterns

**Fallback Mode:**
- If AI API fails, generates basic digest with core stats
- Ensures agent never fully fails

---

### 4. `emailer.py` - Delivery

**Responsibilities:**
- Send digests via Gmail SMTP
- Support dry-run mode
- Handle multiple recipients

**Features:**
- ✅ Gmail SMTP SSL (port 465)
- ✅ App Password support
- ✅ Multi-recipient (comma-separated)
- ✅ Dry-run preview
- ✅ Clear auth error messages

**Security:**
- Uses Gmail App Passwords (not real password)
- Requires 2FA enabled on Google account

---

### 5. `config.py` - Configuration

**Responsibilities:**
- Load environment variables from `.env`
- Validate required config
- Provide defaults
- Exit with helpful errors if config missing

**Validation:**
- Checks all required vars
- Validates URL format
- Normalizes base URL (removes trailing slash)
- Parses comma-separated lists

**Smart Defaults:**
- Done states: "Done,Closed,Resolved"
- Lookback days: 1

---

### 6. `jira_agent.py` - Orchestrator

**Responsibilities:**
- CLI argument parsing
- Coordinate all components
- Progress reporting
- Error handling

**CLI Options:**
```bash
--days N           # Lookback period (overrides env)
--dry-run          # Preview without sending
--no-ai            # Skip Claude, show raw data
--output {console,email,all}  # Delivery target
```

**Workflow:**
1. Parse CLI args
2. Validate config
3. Fetch Jira data (created, updated, sprint)
4. Analyze sprint risk
5. Generate AI summary
6. Deliver (email/console/both)

**Progress Reporting:**
- `[*]` In progress
- `[✓]` Success
- `[!]` Warning
- `[ERROR]` Failure

---

## Data Flow

```
1. User runs: python3 jira_agent.py
                    ↓
2. config.py validates .env
                    ↓
3. jira_client.py fetches:
   - New issues (created yesterday)
   - Updated issues (with changelogs)
   - Active sprint details
   - All sprint issues
                    ↓
4. sprint_analyzer.py processes:
   - Calculate days remaining
   - Categorize by risk level
   - Find completed issues
                    ↓
5. summarizer.py generates:
   - Structure data as JSON
   - Send to Claude API
   - Receive markdown digest
                    ↓
6. emailer.py delivers:
   - Build email with subject
   - Send via Gmail SMTP SSL
   - (or print to console if dry-run)
                    ↓
7. Success! User receives digest
```

---

## Key Design Decisions

### 1. **Modular Architecture**
Each component has a single responsibility and can be tested/modified independently.

### 2. **No Database Required**
Stateless design - all data comes from Jira API each run. Simpler deployment.

### 3. **Graceful Degradation**
- If sprint endpoint fails → continues without sprint data
- If Claude API fails → uses fallback formatting
- If email fails → clear error, non-zero exit code

### 4. **Production-Grade Error Handling**
- Retry transient errors (rate limits, timeouts)
- Don't retry permanent errors (auth, permissions)
- User-friendly error messages (not raw tracebacks)

### 5. **Security First**
- Never hardcode credentials
- Use API tokens, not passwords
- Validate config before running
- Support for .gitignore

### 6. **Cron-Optimized**
- Single command execution
- Non-interactive
- Logs to file
- Exit codes (0=success, 1=failure)

---

## Configuration Strategy

### Environment Variables (12 Factor App)
All config comes from `.env` file loaded by `python-dotenv`.

**Why `.env`?**
- Keeps secrets out of code
- Easy to manage per-environment
- Industry standard
- Works with Docker, systemd, cron

**Required vs Optional:**
- Required: Jira creds, Anthropic key, SMTP creds
- Optional: Done states, lookback days
- Conditionally required: AI key only if not using `--no-ai`

---

## Extensibility Points

### Add New Data Sources
Extend `jira_client.py` with new methods:
```python
def get_issues_by_label(self, label: str) -> List[Dict]:
    # Add custom JQL queries
```

### Customize Risk Logic
Edit `sprint_analyzer.py`:
```python
def _assess_risk(self, status: str, days_remaining: int) -> str:
    # Adjust thresholds for your team
    if status == "blocked" and days_remaining <= 7:
        return self.RISK_HIGH
```

### Change AI Behavior
Modify `summarizer.py` system prompt:
```python
def _build_system_prompt(self) -> str:
    return """Your custom instructions here"""
```

### Add Slack Delivery
Create `slack_notifier.py`:
```python
class SlackNotifier:
    def send_digest(self, webhook_url: str, digest: str):
        # POST to Slack webhook
```

---

## Testing Strategy

### Manual Testing
```bash
# Test configuration
python3 jira_agent.py --dry-run

# Test with different lookback periods
python3 jira_agent.py --days 7 --dry-run

# Test raw data (no AI)
python3 jira_agent.py --no-ai --output console
```

### Validation Checklist
- [ ] Jira API connection works
- [ ] Issues are fetched correctly
- [ ] Sprint data is accurate
- [ ] Risk categorization is correct
- [ ] Claude API generates good summaries
- [ ] Email sends successfully
- [ ] Dry-run shows correct preview
- [ ] Cron job runs on schedule
- [ ] Logs are being written

---

## Deployment

### Local Cron
```bash
crontab -e
# Add:
0 9 * * 1-5 cd /path && python3 jira_agent.py >> /tmp/log 2>&1
```

### Docker (Future)
```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
CMD ["python3", "jira_agent.py"]
```

### Systemd Timer (Linux)
```ini
[Unit]
Description=Jira Daily Digest

[Service]
Type=oneshot
WorkingDirectory=/path/to/agent
ExecStart=/usr/bin/python3 jira_agent.py
```

---

## Dependencies

### Core (3 packages)
- `requests` - HTTP client for Jira API
- `python-dotenv` - Environment variable loading
- `anthropic` - Claude AI SDK

**Why So Lightweight?**
- Fewer dependencies = easier maintenance
- Faster installation
- Lower security surface
- Standard library handles everything else

---

## Performance

### Typical Runtime
- Small project (<100 issues): ~5-10 seconds
- Medium project (100-500 issues): ~15-30 seconds
- Large project (500+ issues): ~30-60 seconds

**Bottlenecks:**
1. Jira API calls (network latency)
2. Claude API summarization (~5s)
3. SMTP email send (~2s)

**Optimization Opportunities:**
- Cache board ID (currently rediscovered each run)
- Parallel API requests (currently sequential)
- Local caching for changelog parsing

---

## Monitoring

### Success Metrics
- Email delivery rate (should be ~100%)
- Digest generation time (should be <60s)
- API error rate (should be <1%)

### Logging
```bash
# Watch real-time
tail -f /tmp/jira-digest.log

# Check recent runs
tail -20 /tmp/jira-digest.log

# Count errors
grep ERROR /tmp/jira-digest.log | wc -l
```

### Alerting Ideas
- Email yourself on cron failure (`MAILTO` in crontab)
- Parse logs for `[ERROR]` and send to Slack
- Monitor file modification time of log

---

## Security Considerations

### Credentials
- ✅ API tokens, not passwords
- ✅ Gmail App Passwords
- ✅ No credentials in code
- ✅ .env in .gitignore

### Permissions
- Jira: Read-only access sufficient
- Gmail: Send-only access (no read needed)
- File system: `chmod 600 .env`

### Attack Surface
- No web server (no HTTP exposure)
- No database (no SQL injection)
- No user input (CLI args only)
- No file uploads (read-only operations)

---

## Future Enhancements

### High Priority
- [ ] Slack delivery option
- [ ] HTML email rendering (better formatting)
- [ ] Weekly rollup digest
- [ ] Multi-project support (multiple .env configs)

### Medium Priority
- [ ] Docker container
- [ ] Web dashboard (Flask + TailwindCSS)
- [ ] Custom JQL query support
- [ ] Attachment support (charts, graphs)

### Low Priority
- [ ] Unit tests (pytest)
- [ ] Performance profiling
- [ ] Metrics dashboard (Grafana)
- [ ] Webhook delivery (generic POST endpoint)

---

## Troubleshooting Guide

### Issue: No emails received
**Diagnosis:**
```bash
python3 jira_agent.py --dry-run  # Test locally
python3 jira_agent.py --output console  # See if data fetched
tail -f /tmp/jira-digest.log  # Check logs
```

**Common Causes:**
- Cron not running → verify with `crontab -l`
- Wrong SMTP password → use App Password, not regular
- Wrong recipient → check `SMTP_TO` in `.env`

### Issue: "No issues found"
**Diagnosis:**
- Check project key is correct
- Try `--days 7` to look back further
- Verify Jira permissions

### Issue: "Authentication failed"
**Diagnosis:**
- Use API token, not password
- Check email matches token creator
- Regenerate token if needed

---

## Code Quality Standards

### Followed Best Practices
- ✅ Type hints on all functions
- ✅ Docstrings on all public methods
- ✅ No magic numbers (constants at top)
- ✅ Single Responsibility Principle
- ✅ Don't Repeat Yourself (DRY)
- ✅ Explicit is better than implicit
- ✅ Errors should never pass silently
- ✅ Clear progress reporting (`[*]` `[✓]` `[ERROR]`)

### Python Style
- PEP 8 compliant
- Max line length: 100 chars
- Descriptive variable names
- No global state

---

## License & Credits

**License:** MIT - Use freely, modify as needed.

**Built with:**
- Python 3.10+
- Jira REST API v3
- Claude Sonnet 4.5 (Anthropic)
- Gmail SMTP

---

**Questions?** See `README.md` for full documentation or `QUICKSTART.md` for fast setup.
