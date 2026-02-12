#!/usr/bin/env python3
"""
Jira Daily Digest Agent
Fetches daily updates from Jira, analyzes sprint risks, and emails a smart AI summary.
"""

import argparse
import sys
from datetime import datetime
from typing import Dict, Any

from config import Config, get_config
from jira_client import JiraClient
from sprint_analyzer import SprintAnalyzer
from summarizer import Summarizer
from emailer import Emailer


def main() -> int:
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Jira Daily Digest Agent - AI-powered daily updates",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s                          # Run with defaults (1 day lookback, send email)
  %(prog)s --days 3 --dry-run       # Check last 3 days, print to console only
  %(prog)s --no-ai --output console # Skip AI, output raw data to console
  %(prog)s --output all             # Send email AND print to console
        """
    )

    parser.add_argument(
        "--days",
        type=int,
        default=None,
        metavar="N",
        help="Days to look back (default: from LOOKBACK_DAYS env or 1)"
    )

    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print to console instead of sending email"
    )

    parser.add_argument(
        "--no-ai",
        action="store_true",
        help="Skip AI summarization, output raw data"
    )

    parser.add_argument(
        "--output",
        choices=["console", "email", "all"],
        default="email",
        help="Delivery target (default: email)"
    )

    parser.add_argument(
        "--project",
        type=str,
        metavar="KEY",
        help="Process only this project (if multiple configured)"
    )

    args = parser.parse_args()

    # Determine requirements based on flags
    require_ai = not args.no_ai
    require_email = args.output in ["email", "all"] and not args.dry_run

    # Validate configuration
    print("[*] Validating configuration...")
    try:
        cfg = get_config()
        cfg.validate(require_ai=require_ai, require_email=require_email)
    except SystemExit:
        return 1

    # Determine lookback period
    days_back = args.days if args.days is not None else cfg.LOOKBACK_DAYS

    # Get list of projects to process
    project_keys = cfg.JIRA_PROJECT_KEYS

    # Filter to specific project if requested
    if args.project:
        if args.project not in project_keys:
            print(f"[ERROR] Project {args.project} not in configured projects: {project_keys}")
            return 1
        project_keys = [args.project]

    print(f"[*] Starting Jira Daily Digest for {len(project_keys)} project(s): {', '.join(project_keys)}")
    print(f"[*] Lookback period: {days_back} day(s)")

    # Initialize emailer once if needed
    emailer = None
    if args.output in ["email", "all"]:
        emailer = Emailer(cfg.SMTP_EMAIL, cfg.SMTP_PASSWORD)

    try:
        # Process each project
        for project_key in project_keys:
            print(f"\n[*] Processing project: {project_key}")

            # Initialize Jira client for this project
            print("[*] Connecting to Jira...")
            jira = JiraClient(
                base_url=cfg.JIRA_BASE_URL,
                email=cfg.JIRA_EMAIL,
                api_token=cfg.JIRA_API_TOKEN,
                project_key=project_key
            )

            # Fetch data
            print("[*] Fetching created issues...")
            created_issues = jira.get_created_issues(days_back)
            print(f"    Found {len(created_issues)} new issue(s)")

            print("[*] Fetching updated issues...")
            updated_issues = jira.get_updated_issues(days_back)
            print(f"    Found {len(updated_issues)} updated issue(s)")

            print("[*] Fetching active sprint...")
            active_sprint = jira.get_active_sprint()

            # Analyze sprint with configurable parameters
            analyzer = SprintAnalyzer(
                done_states=cfg.JIRA_DONE_STATES,
                todo_states=cfg.JIRA_TODO_STATES,
                in_progress_states=cfg.JIRA_IN_PROGRESS_STATES,
                high_risk_todo_days=cfg.RISK_HIGH_TODO_DAYS,
                high_risk_in_progress_days=cfg.RISK_HIGH_IN_PROGRESS_DAYS,
                medium_risk_todo_days=cfg.RISK_MEDIUM_TODO_DAYS,
                medium_risk_in_progress_days=cfg.RISK_MEDIUM_IN_PROGRESS_DAYS
            )

            if active_sprint:
                print(f"    Active sprint: {active_sprint['name']}")
                sprint_issues = jira.get_sprint_issues(active_sprint["id"])
                sprint_analysis = analyzer.analyze_sprint(active_sprint, sprint_issues)
                print(f"    Sprint has {len(sprint_issues)} issue(s)")
                print(f"    Risk: {len(sprint_analysis['high_risk'])} 🔴  "
                      f"{len(sprint_analysis['medium_risk'])} 🟡  "
                      f"{len(sprint_analysis['on_track'])} 🟢")
            else:
                print("    No active sprint found")
                sprint_analysis = {"has_sprint": False}

            # Get completed issues
            if sprint_analysis.get("has_sprint"):
                completed = analyzer.get_completed_yesterday(updated_issues)
                sprint_analysis["done"] = completed

            # Generate output
            today = datetime.now().strftime("%Y-%m-%d")

            if args.no_ai:
                # Raw data output
                print("\n" + "="*80)
                print(f"RAW DATA OUTPUT — {project_key}")
                print("="*80)
                print(f"Created: {len(created_issues)}")
                print(f"Updated: {len(updated_issues)}")
                print(f"Sprint: {sprint_analysis}")
                print("="*80 + "\n")
                continue  # Skip to next project

            # AI summarization with configurable parameters
            print(f"[*] Generating AI summary using {cfg.AI_PROVIDER.upper()}...")

            # Get the right API key and model based on provider
            api_key, model = cfg.get_ai_credentials()

            summarizer = Summarizer(
                api_key=api_key,
                jira_base_url=cfg.JIRA_BASE_URL,
                project_key=project_key,
                provider=cfg.AI_PROVIDER,
                model=model,
                max_tokens=cfg.AI_MAX_TOKENS,
                temperature=cfg.AI_TEMPERATURE
            )

            digest = summarizer.generate_digest(
                created_issues=created_issues,
                updated_issues=updated_issues,
                sprint_analysis=sprint_analysis,
                date=today
            )

            # Build email subject
            at_risk_count = 0
            if sprint_analysis.get("has_sprint"):
                at_risk_count = (
                    len(sprint_analysis.get("high_risk", [])) +
                    len(sprint_analysis.get("medium_risk", []))
                )

            subject = (
                f"🔔 Jira Digest — {project_key} — {today} | "
                f"{len(updated_issues)} updates, {at_risk_count} at risk"
            )

            # Deliver output
            if args.output in ["console", "all"]:
                print("\n" + "="*80)
                print(digest)
                print("="*80 + "\n")

            if args.output in ["email", "all"]:
                print(f"[*] Sending email for {project_key}...")

                success = emailer.send_digest(
                    subject=subject,
                    body=digest,
                    recipients=cfg.SMTP_TO,
                    dry_run=args.dry_run
                )

                if not success and not args.dry_run:
                    print(f"[ERROR] Failed to send email for {project_key}")
                    return 1

        print("\n[✓] Done! Processed all projects successfully.")
        return 0

    except KeyboardInterrupt:
        print("\n[!] Interrupted by user")
        return 130

    except Exception as e:
        print(f"[ERROR] {e}")
        if "--debug" in sys.argv:
            raise
        return 1


if __name__ == "__main__":
    sys.exit(main())
