"""Sprint risk analysis for Jira issues."""

from datetime import datetime
from typing import Dict, List, Any


class SprintAnalyzer:
    """Analyzes sprint issues for completion risk."""

    RISK_HIGH = "🔴"
    RISK_MEDIUM = "🟡"
    RISK_LOW = "🟢"

    def __init__(
        self,
        done_states: List[str],
        todo_states: List[str] = None,
        in_progress_states: List[str] = None,
        high_risk_todo_days: int = 3,
        high_risk_in_progress_days: int = 1,
        medium_risk_todo_days: int = 5,
        medium_risk_in_progress_days: int = 2
    ):
        """
        Initialize sprint analyzer.

        Args:
            done_states: List of status names that represent "done"
            todo_states: List of status names for "to do" states (defaults to common values)
            in_progress_states: List of status names for "in progress" states (defaults to common values)
            high_risk_todo_days: Days remaining threshold for high risk "to do" issues
            high_risk_in_progress_days: Days remaining threshold for high risk "in progress" issues
            medium_risk_todo_days: Days remaining threshold for medium risk "to do" issues
            medium_risk_in_progress_days: Days remaining threshold for medium risk "in progress" issues
        """
        self.done_states = [s.lower() for s in done_states]
        self.todo_states = [s.lower() for s in (todo_states or ["to do", "backlog", "open", "new"])]
        self.in_progress_states = [s.lower() for s in (in_progress_states or ["in progress", "in review", "in development"])]
        self.high_risk_todo_days = high_risk_todo_days
        self.high_risk_in_progress_days = high_risk_in_progress_days
        self.medium_risk_todo_days = medium_risk_todo_days
        self.medium_risk_in_progress_days = medium_risk_in_progress_days

    def analyze_sprint(
        self,
        sprint: Dict[str, Any],
        issues: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Analyze sprint for at-risk issues.

        Args:
            sprint: Sprint dictionary with endDate
            issues: List of issues in the sprint

        Returns:
            Analysis results with risk categories and statistics
        """
        if not sprint or not sprint.get("endDate"):
            return {
                "has_sprint": False,
                "days_remaining": None,
                "high_risk": [],
                "medium_risk": [],
                "on_track": [],
                "done": []
            }

        days_remaining = self._calculate_days_remaining(sprint["endDate"])

        high_risk = []
        medium_risk = []
        on_track = []
        done = []

        for issue in issues:
            status = self._get_status(issue)
            status_lower = status.lower()

            # Categorize by completion status
            if status_lower in self.done_states:
                done.append(issue)
                continue

            # Assess risk for incomplete issues
            risk_level = self._assess_risk(status_lower, days_remaining)

            issue_with_risk = {
                **issue,
                "risk_level": risk_level,
                "current_status": status
            }

            if risk_level == self.RISK_HIGH:
                high_risk.append(issue_with_risk)
            elif risk_level == self.RISK_MEDIUM:
                medium_risk.append(issue_with_risk)
            else:
                on_track.append(issue_with_risk)

        return {
            "has_sprint": True,
            "sprint_name": sprint.get("name", "Unknown"),
            "end_date": sprint.get("endDate"),
            "days_remaining": days_remaining,
            "high_risk": high_risk,
            "medium_risk": medium_risk,
            "on_track": on_track,
            "done": done
        }

    def _calculate_days_remaining(self, end_date_str: str) -> int:
        """
        Calculate days remaining until sprint end.

        Args:
            end_date_str: ISO format date string

        Returns:
            Number of days remaining (can be negative if sprint ended)
        """
        try:
            # Parse ISO date (e.g., "2024-03-15T17:00:00.000Z")
            end_date = datetime.fromisoformat(end_date_str.replace("Z", "+00:00"))
            now = datetime.now(end_date.tzinfo)
            delta = end_date - now
            return max(0, delta.days)  # Don't return negative days
        except (ValueError, AttributeError):
            return 0

    def _get_status(self, issue: Dict[str, Any]) -> str:
        """
        Extract status name from issue.

        Args:
            issue: Issue dictionary

        Returns:
            Status name
        """
        fields = issue.get("fields", {})
        status = fields.get("status", {})
        return status.get("name", "Unknown")

    def _assess_risk(self, status: str, days_remaining: int) -> str:
        """
        Assess risk level for an incomplete issue.

        Args:
            status: Issue status (lowercase)
            days_remaining: Days until sprint end

        Returns:
            Risk emoji (🔴, 🟡, or 🟢)
        """
        # High risk
        if status in self.todo_states and days_remaining <= self.high_risk_todo_days:
            return self.RISK_HIGH
        if status in self.in_progress_states and days_remaining <= self.high_risk_in_progress_days:
            return self.RISK_HIGH

        # Medium risk
        if status in self.todo_states and days_remaining <= self.medium_risk_todo_days:
            return self.RISK_MEDIUM
        if status in self.in_progress_states and days_remaining <= self.medium_risk_in_progress_days:
            return self.RISK_MEDIUM

        # Everything else is on track
        return self.RISK_LOW

    def get_completed_yesterday(
        self,
        issues: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        Filter issues that were marked done in the lookback period.

        Args:
            issues: List of updated issues with parsed_changes

        Returns:
            Issues that transitioned to done status
        """
        completed = []

        for issue in issues:
            parsed_changes = issue.get("parsed_changes", {})
            status_changes = parsed_changes.get("status_changes", [])

            # Check if any status change was to a done state
            for change in status_changes:
                if change["to"].lower() in self.done_states:
                    completed.append({
                        **issue,
                        "completed_by": change["author"],
                        "completed_at": change["timestamp"]
                    })
                    break  # Only count once per issue

        return completed
