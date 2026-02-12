"""Email delivery via Gmail SMTP."""

import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import List


class Emailer:
    """Send email digests via Gmail SMTP."""

    SMTP_HOST = "smtp.gmail.com"
    SMTP_PORT = 465  # SSL

    def __init__(self, email: str, password: str):
        """
        Initialize emailer.

        Args:
            email: Gmail address
            password: Gmail App Password (NOT regular password)
        """
        self.email = email
        self.password = password

    def send_digest(
        self,
        subject: str,
        body: str,
        recipients: List[str],
        dry_run: bool = False
    ) -> bool:
        """
        Send digest email.

        Args:
            subject: Email subject
            body: Email body (markdown)
            recipients: List of recipient email addresses
            dry_run: If True, print to console instead of sending

        Returns:
            True if successful, False otherwise
        """
        if dry_run:
            print("\n" + "="*80)
            print("[DRY RUN] Email preview:")
            print("="*80)
            print(f"From: {self.email}")
            print(f"To: {', '.join(recipients)}")
            print(f"Subject: {subject}")
            print("-"*80)
            print(body)
            print("="*80 + "\n")
            return True

        try:
            # Create message
            msg = MIMEMultipart("alternative")
            msg["Subject"] = subject
            msg["From"] = self.email
            msg["To"] = ", ".join(recipients)

            # Attach markdown as plain text
            # Most email clients render markdown reasonably
            msg.attach(MIMEText(body, "plain"))

            # Send via Gmail SMTP with SSL
            with smtplib.SMTP_SSL(self.SMTP_HOST, self.SMTP_PORT, timeout=30) as server:
                server.login(self.email, self.password)
                server.send_message(msg)

            print(f"[✓] Email sent to {len(recipients)} recipient(s)")
            return True

        except smtplib.SMTPAuthenticationError:
            print("[ERROR] SMTP authentication failed.")
            print("  Make sure you're using a Gmail App Password, not your regular password.")
            print("  Create one at: https://myaccount.google.com/apppasswords")
            return False

        except smtplib.SMTPException as e:
            print(f"[ERROR] SMTP error: {e}")
            return False

        except Exception as e:
            print(f"[ERROR] Failed to send email: {e}")
            return False
