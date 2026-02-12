"""Jira REST API client for fetching issues, changelogs, and sprint data."""

import requests
from requests.auth import HTTPBasicAuth
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta
import time


class JiraClient:
    """Client for interacting with Jira REST API v3 and Agile API."""

    def __init__(self, base_url: str, email: str, api_token: str, project_key: str):
        """
        Initialize Jira client.

        Args:
            base_url: Jira instance URL (e.g., https://company.atlassian.net)
            email: Jira account email
            api_token: Jira API token
            project_key: Project key (e.g., PROJ)
        """
        self.base_url = base_url
        self.email = email
        self.api_token = api_token
        self.project_key = project_key
        self.auth = HTTPBasicAuth(email, api_token)
        self.session = requests.Session()
        self.session.auth = self.auth
        self.board_id: Optional[int] = None

    def _make_request(
        self,
        method: str,
        endpoint: str,
        params: Optional[Dict] = None,
        max_retries: int = 3
    ) -> Dict[str, Any]:
        """
        Make an authenticated request to Jira API with error handling.

        Args:
            method: HTTP method (GET, POST, etc.)
            endpoint: API endpoint (without base URL)
            params: Query parameters
            max_retries: Maximum retry attempts for rate limiting

        Returns:
            JSON response as dictionary

        Raises:
            requests.exceptions.RequestException: On API errors
        """
        url = f"{self.base_url}{endpoint}"

        for attempt in range(max_retries):
            try:
                response = self.session.request(method, url, params=params, timeout=30)

                # Handle rate limiting
                if response.status_code == 429:
                    retry_after = int(response.headers.get("Retry-After", 60))
                    print(f"[!] Rate limited. Waiting {retry_after}s before retry...")
                    time.sleep(retry_after)
                    continue

                # Handle auth errors
                if response.status_code == 401:
                    raise requests.exceptions.RequestException(
                        "Authentication failed. Check JIRA_EMAIL and JIRA_API_TOKEN."
                    )

                if response.status_code == 403:
                    raise requests.exceptions.RequestException(
                        "Permission denied. Check that your API token has access to this project."
                    )

                # Handle server errors
                if response.status_code >= 500:
                    if attempt < max_retries - 1:
                        print(f"[!] Server error {response.status_code}. Retrying...")
                        time.sleep(2 ** attempt)  # Exponential backoff
                        continue
                    else:
                        raise requests.exceptions.RequestException(
                            f"Jira server error: {response.status_code}"
                        )

                response.raise_for_status()
                return response.json()

            except requests.exceptions.Timeout:
                if attempt < max_retries - 1:
                    print(f"[!] Request timeout. Retrying...")
                    time.sleep(2 ** attempt)
                    continue
                else:
                    raise

        raise requests.exceptions.RequestException("Max retries exceeded")

    def _fetch_paginated(
        self,
        endpoint: str,
        params: Dict[str, Any],
        max_results: int = 100
    ) -> List[Dict[str, Any]]:
        """
        Fetch all pages of results from a paginated endpoint.

        Args:
            endpoint: API endpoint
            params: Base query parameters
            max_results: Results per page

        Returns:
            List of all results across all pages
        """
        all_results = []
        start_at = 0

        while True:
            paginated_params = {**params, "startAt": start_at, "maxResults": max_results}
            response = self._make_request("GET", endpoint, paginated_params)

            # Handle different response formats
            if "issues" in response:
                results = response.get("issues", [])
                total = response.get("total", 0)
            elif "values" in response:
                results = response.get("values", [])
                total = response.get("total", len(results))
            else:
                results = [response] if response else []
                total = len(results)

            all_results.extend(results)

            # Check if we've fetched everything
            if start_at + len(results) >= total or not results:
                break

            start_at += len(results)

        return all_results

    def get_board_id(self) -> int:
        """
        Auto-discover the board ID for the project.

        Returns:
            Board ID

        Raises:
            ValueError: If no board found for project
        """
        if self.board_id:
            return self.board_id

        endpoint = "/rest/agile/1.0/board"
        params = {"projectKeyOrId": self.project_key}

        response = self._make_request("GET", endpoint, params)
        boards = response.get("values", [])

        if not boards:
            raise ValueError(f"No board found for project {self.project_key}")

        # Use the first board found
        self.board_id = boards[0]["id"]
        return self.board_id

    def _days_to_hours(self, days: int) -> int:
        """Convert days to hours for JQL queries."""
        return days * 24

    def get_updated_issues(self, days_back: int = 1) -> List[Dict[str, Any]]:
        """
        Get all issues updated in the last N days with changelog data.

        Args:
            days_back: Number of days to look back (uses hours for precise 24h lookback)

        Returns:
            List of issue dictionaries with parsed changelog
        """
        # Use hours instead of days for precise 24-hour lookback
        hours_back = self._days_to_hours(days_back)
        jql = f'project = {self.project_key} AND updated >= -{hours_back}h ORDER BY updated DESC'

        params = {
            "jql": jql,
            "fields": "summary,status,assignee,priority,created,updated,labels,issuetype,parent",
            "expand": "changelog"
        }

        issues = self._fetch_paginated("/rest/api/3/search/jql", params)

        # Parse changelogs
        for issue in issues:
            issue["parsed_changes"] = self._parse_changelog(issue, days_back)

        return issues

    def get_created_issues(self, days_back: int = 1) -> List[Dict[str, Any]]:
        """
        Get all issues created in the last N days.

        Args:
            days_back: Number of days to look back (uses hours for precise 24h lookback)

        Returns:
            List of issue dictionaries
        """
        hours_back = self._days_to_hours(days_back)
        jql = f'project = {self.project_key} AND created >= -{hours_back}h ORDER BY created DESC'

        params = {
            "jql": jql,
            "fields": "summary,status,assignee,priority,created,labels,issuetype,parent"
        }

        return self._fetch_paginated("/rest/api/3/search/jql", params)

    def get_active_sprint(self) -> Optional[Dict[str, Any]]:
        """
        Get the currently active sprint for the project.

        Returns:
            Sprint dictionary with id, name, startDate, endDate, or None if no active sprint
        """
        try:
            board_id = self.get_board_id()
            endpoint = f"/rest/agile/1.0/board/{board_id}/sprint"
            params = {"state": "active"}

            response = self._make_request("GET", endpoint, params)
            sprints = response.get("values", [])

            if not sprints:
                return None

            # Return the first active sprint
            sprint = sprints[0]
            return {
                "id": sprint["id"],
                "name": sprint["name"],
                "startDate": sprint.get("startDate"),
                "endDate": sprint.get("endDate"),
                "state": sprint["state"]
            }

        except Exception as e:
            print(f"[!] Could not fetch active sprint: {e}")
            return None

    def get_sprint_issues(self, sprint_id: int) -> List[Dict[str, Any]]:
        """
        Get all issues in a specific sprint.

        Args:
            sprint_id: Sprint ID

        Returns:
            List of issue dictionaries
        """
        board_id = self.get_board_id()
        endpoint = f"/rest/agile/1.0/board/{board_id}/sprint/{sprint_id}/issue"

        params = {
            "fields": "summary,status,assignee,priority,created,updated,labels,issuetype,parent"
        }

        return self._fetch_paginated(endpoint, params)

    def _parse_changelog(self, issue: Dict[str, Any], days_back: int) -> Dict[str, List[Dict]]:
        """
        Parse changelog to extract relevant changes within the lookback period.

        Args:
            issue: Issue dictionary with changelog
            days_back: Number of days to consider

        Returns:
            Dictionary categorizing changes by type
        """
        changes = {
            "status_changes": [],
            "assignee_changes": [],
            "priority_changes": [],
            "label_changes": []
        }

        cutoff_date = datetime.now() - timedelta(days=days_back)
        changelog = issue.get("changelog", {})

        for history in changelog.get("histories", []):
            created = datetime.strptime(history["created"][:19], "%Y-%m-%dT%H:%M:%S")

            # Only include changes within the lookback period
            if created < cutoff_date:
                continue

            author = history.get("author", {}).get("displayName", "Unknown")

            for item in history.get("items", []):
                field = item.get("field", "")
                from_value = item.get("fromString", "None")
                to_value = item.get("toString", "None")

                change_data = {
                    "from": from_value,
                    "to": to_value,
                    "author": author,
                    "timestamp": history["created"]
                }

                if field == "status":
                    changes["status_changes"].append(change_data)
                elif field == "assignee":
                    changes["assignee_changes"].append(change_data)
                elif field == "priority":
                    changes["priority_changes"].append(change_data)
                elif field == "labels":
                    changes["label_changes"].append(change_data)

        return changes
