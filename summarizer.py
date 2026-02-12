"""AI-powered summarization using OpenAI or Claude API."""

import json
from typing import Dict, Any, List, Optional


class Summarizer:
    """Generate markdown digest using AI (OpenAI or Claude)."""

    def __init__(
        self,
        api_key: str,
        jira_base_url: str,
        project_key: str,
        provider: str = "openai",
        model: str = None,
        max_tokens: int = 4096,
        temperature: float = 0.7
    ):
        """
        Initialize summarizer.

        Args:
            api_key: OpenAI or Anthropic API key
            jira_base_url: Jira instance URL for generating links
            project_key: Project key
            provider: "openai" or "anthropic" (default: openai)
            model: AI model name (optional, uses provider defaults if not specified)
            max_tokens: Maximum tokens for AI response (default: 4096)
            temperature: Sampling temperature for AI (default: 0.7, only used for OpenAI)
        """
        self.jira_base_url = jira_base_url
        self.project_key = project_key
        self.provider = provider.lower()
        self.max_tokens = max_tokens
        self.temperature = temperature

        if self.provider == "openai":
            try:
                from openai import OpenAI
                self.client = OpenAI(api_key=api_key)
                self.model = model or "gpt-4o-mini"  # Use override or default
            except ImportError:
                raise ImportError("OpenAI package not installed. Run: pip install openai")
        elif self.provider == "anthropic":
            try:
                from anthropic import Anthropic
                self.client = Anthropic(api_key=api_key)
                self.model = model or "claude-sonnet-4-20250514"  # Use override or default
            except ImportError:
                raise ImportError("Anthropic package not installed. Run: pip install anthropic")
        else:
            raise ValueError(f"Unknown provider: {provider}. Use 'openai' or 'anthropic'")

    def generate_digest(
        self,
        created_issues: List[Dict[str, Any]],
        updated_issues: List[Dict[str, Any]],
        sprint_analysis: Dict[str, Any],
        date: str
    ) -> str:
        """
        Generate markdown digest from Jira data.

        Args:
            created_issues: New issues created
            updated_issues: Issues updated with changelogs
            sprint_analysis: Sprint risk analysis results
            date: Today's date string

        Returns:
            Markdown-formatted digest
        """
        # Prepare structured data for AI
        data = {
            "project_key": self.project_key,
            "date": date,
            "jira_base_url": self.jira_base_url,
            "sprint": sprint_analysis if sprint_analysis.get("has_sprint") else None,
            "created_issues": self._format_issues_for_ai(created_issues),
            "updated_issues": self._format_updates_for_ai(updated_issues),
            "statistics": {
                "created_count": len(created_issues),
                "updated_count": len(updated_issues),
                "completed_count": len(sprint_analysis.get("done", [])) if sprint_analysis.get("has_sprint") else 0
            }
        }

        system_prompt = self._build_system_prompt()

        # Build explicit counts
        high_risk_count = len(data.get('sprint', {}).get('high_risk', [])) if data.get('sprint') else 0
        medium_risk_count = len(data.get('sprint', {}).get('medium_risk', [])) if data.get('sprint') else 0
        updated_count = len(data.get('updated_issues', []))
        created_count = len(data.get('created_issues', []))

        user_message = f"""Generate a daily digest from this Jira data.

COMPLETENESS REQUIREMENTS - YOU MUST MEET THESE MINIMUMS:
- New Issues: Show ALL {created_count} items
- Status Changes: Show 10-15 items with status changes from updated_issues
- Completed Yesterday: Show ALL completed items
- Reassignments: Show ALL items with assignee changes (minimum 5-10 if present)
- ⚠️ High Risk: Show MINIMUM 20 items from the {high_risk_count} available (prioritize by severity/status)
- ⚠️ Medium Risk: Show MINIMUM 15 items from the {medium_risk_count} available (or all if fewer)

IMPORTANT: Make sure to:
1. Parse updated_issues to extract ALL status changes for the Status Changes section
2. Parse updated_issues to extract ALL reassignments for the Reassignments section
3. Show a comprehensive list of at-risk items (aim for 15-20 high-risk, 10-15 medium-risk)
4. Do not skip sections - if there are reassignments in the data, show them all

Data:
{json.dumps(data, indent=2)}"""

        try:
            if self.provider == "openai":
                return self._generate_with_openai(system_prompt, user_message)
            else:
                return self._generate_with_anthropic(system_prompt, user_message)

        except Exception as e:
            print(f"[ERROR] {self.provider.upper()} API error: {e}")
            # Fallback to basic formatting
            return self._generate_fallback_digest(data)

    def _generate_with_openai(self, system_prompt: str, user_message: str) -> str:
        """Generate digest using OpenAI API."""
        # GPT-5 models use max_completion_tokens instead of max_tokens
        # GPT-5 models also only support temperature=1 (default) and use reasoning
        is_gpt5 = self.model.startswith("gpt-5")
        token_param = "max_completion_tokens" if is_gpt5 else "max_tokens"

        params = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message}
            ],
            token_param: 16000 if is_gpt5 else self.max_tokens  # GPT-5 needs more tokens for reasoning
        }

        # Only add temperature for non-GPT-5 models
        if not is_gpt5:
            params["temperature"] = self.temperature
        else:
            # GPT-5 requires store parameter to enable output
            params["store"] = True

        response = self.client.chat.completions.create(**params)

        # For GPT-5, reasoning is in the content, but we may need to access it differently
        content = response.choices[0].message.content

        # If content is empty but there are reasoning tokens, the model is using internal reasoning
        # In this case, we need to fall back to a simpler approach
        if not content and is_gpt5:
            # Try without store parameter
            params.pop("store", None)
            response = self.client.chat.completions.create(**params)
            content = response.choices[0].message.content

        return content if content else ""

    def _generate_with_anthropic(self, system_prompt: str, user_message: str) -> str:
        """Generate digest using Anthropic Claude API."""
        response = self.client.messages.create(
            model=self.model,
            max_tokens=self.max_tokens,
            system=system_prompt,
            messages=[{"role": "user", "content": user_message}]
        )
        return response.content[0].text

    def _build_system_prompt(self) -> str:
        """Build system prompt for AI."""
        return """You are a technical summarizer creating daily Jira digests for engineering teams.

Output a PLAIN TEXT bullet-point digest (NO markdown formatting, NO asterisks, NO brackets) with EXACTLY these sections (omit empty sections):

🌅 JIRA DAILY DIGEST — {Project Key} {Date}
Sprint: {Sprint Name} | {X days remaining}

📊 OVERVIEW
• {X} issues updated, {Y} new issues created, {Z} completed yesterday

🆕 NEW ISSUES
• {KEY} — {Summary}
  Epic: {Epic Key and Summary or "No Epic"}
  Priority: {P} | Assigned: {Name or "Unassigned"}
  Link: {full_url}

🔀 STATUS CHANGES
• {KEY} — {Summary}: {Old Status} → {New Status} (by {Who})
  Epic: {Epic Key and Summary or "No Epic"}
  Link: {full_url}

✅ COMPLETED YESTERDAY
• {KEY} — {Summary} (completed by {Who})
  Epic: {Epic Key and Summary or "No Epic"}
  Link: {full_url}

👤 REASSIGNMENTS
• {KEY} — {Summary}: {Old Assignee} → {New Assignee}
  Epic: {Epic Key and Summary or "No Epic"}
  Link: {full_url}

⚠️ SPRINT RISK REPORT
Sprint ends: {End Date}

High Risk (🔴):
• {KEY} — {Summary} — Still in "{Status}" with {X} days left
  Epic: {Epic Key and Summary or "No Epic"}
  Link: {full_url}

Medium Risk (🟡):
• {KEY} — {Summary} — In "{Status}" with {X} days left
  Epic: {Epic Key and Summary or "No Epic"}
  Link: {full_url}

On Track: {X} issues (🟢)

💡 ACTION ITEMS
• {AI-generated recommendations based on patterns}

CRITICAL RULES - FOLLOW EXACTLY:
1. **COMPLETENESS**: Include EVERY SINGLE item from the provided data
   - DO NOT summarize, filter, or sample
   - DO NOT say "and X more items"
   - If data has 39 high-risk issues, show ALL 39
   - If data has 15 updated issues, show ALL 15
   - NEVER skip items to save space

2. **FORMAT**: Use PLAIN TEXT only
   - NO markdown, NO **, NO [], NO ()
   - Use bullet points with • character
   - Keep each bullet to 1 line — be concise per item
   - ALWAYS include Epic line: "Epic: [KEY] Summary" or "Epic: No Epic"
   - ALWAYS include link line: "Link: {full_url}"

3. **SECTIONS**: Include all sections with data
   - Omit sections with no data (don't show empty sections)
   - Use exact status names from data
   - Use emoji for organization (🌅 📊 🆕 🔀 ✅ 👤 ⚠️ 💡 🔴 🟡 🟢)
   - For Sprint header: if no sprint, use "No Active Sprint"
   - Action Items: 2-4 smart observations only

REMEMBER: This is a COMPLETE daily digest, not a summary. Include EVERYTHING."""

    def _extract_epic_info(self, fields: Dict[str, Any]) -> Optional[str]:
        """Extract Epic key and summary from issue fields."""
        parent = fields.get("parent")
        if not parent:
            return None

        epic_key = parent.get("key", "")
        if not epic_key:
            return None

        epic_summary = parent.get("fields", {}).get("summary", "")
        return f"[{epic_key}] {epic_summary}" if epic_summary else epic_key

    def _extract_issue_data(self, issue: Dict[str, Any], include_changes: bool = False) -> Dict[str, Any]:
        """Extract common issue data for AI formatting."""
        fields = issue.get("fields", {})

        data = {
            "key": issue["key"],
            "summary": fields.get("summary", ""),
            "status": fields.get("status", {}).get("name", ""),
            "priority": fields.get("priority", {}).get("name", "None"),
            "assignee": fields.get("assignee", {}).get("displayName") if fields.get("assignee") else "Unassigned",
            "epic": self._extract_epic_info(fields),
            "link": f"{self.jira_base_url}/browse/{issue['key']}"
        }

        if include_changes:
            data["changes"] = issue.get("parsed_changes", {})

        return data

    def _format_issues_for_ai(self, issues: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Format issues for AI consumption."""
        return [self._extract_issue_data(issue) for issue in issues]

    def _format_updates_for_ai(self, issues: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Format updated issues with changes for AI."""
        return [self._extract_issue_data(issue, include_changes=True) for issue in issues]

    def _generate_fallback_digest(self, data: Dict) -> str:
        """Generate basic digest if AI API fails."""
        sprint = data.get("sprint")
        stats = data["statistics"]

        lines = [
            f"🌅 JIRA DAILY DIGEST — {data['project_key']} {data['date']}"
        ]

        if sprint:
            lines.append(f"Sprint: {sprint['sprint_name']} | {sprint['days_remaining']} days remaining")
        else:
            lines.append("No Active Sprint")

        lines.append("")
        lines.append("📊 OVERVIEW")
        lines.append(f"• {stats['updated_count']} issues updated, {stats['created_count']} new issues created, {stats['completed_count']} completed yesterday")
        lines.append("")

        if data["created_issues"]:
            lines.append("🆕 NEW ISSUES")
            for issue in data["created_issues"][:10]:  # Limit to 10
                lines.append(f"• {issue['key']} — {issue['summary']}")
                epic_text = issue.get('epic') or "No Epic"
                lines.append(f"  Epic: {epic_text}")
                lines.append(f"  Priority: {issue['priority']} | Assigned: {issue['assignee']}")
                lines.append(f"  Link: {issue['link']}")
            lines.append("")

        lines.append("Note: Using fallback formatting (AI API unavailable)")

        return "\n".join(lines)
