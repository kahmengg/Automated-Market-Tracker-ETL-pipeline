"""
Alert notification module for sending email alerts on significant events.
Implements SMTP email functionality with HTML formatting.
"""

import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
from typing import List, Dict, Optional
import pandas as pd

from src.utils.logger import setup_logger
from src.utils.config import Config

logger = setup_logger('alerts')


class AlertManager:
    """Handles email alert notifications."""
    
    def __init__(self):
        """Initialize the alert manager with SMTP configuration."""
        self.smtp_server = Config.SMTP_SERVER
        self.smtp_port = Config.SMTP_PORT
        self.smtp_username = Config.SMTP_USERNAME
        self.smtp_password = Config.SMTP_PASSWORD
        self.alert_email_to = Config.ALERT_EMAIL_TO
        
        logger.info("Alert manager initialized")
    
    def _create_connection(self):
        """
        Create SMTP connection.
        
        Returns:
            smtplib.SMTP: SMTP connection object
        """
        try:
            server = smtplib.SMTP(self.smtp_server, self.smtp_port)
            server.starttls()  # Enable TLS encryption
            server.login(self.smtp_username, self.smtp_password)
            logger.debug("SMTP connection established")
            return server
        except Exception as e:
            logger.error(f"Failed to create SMTP connection: {e}")
            raise
    
    def send_email(
        self,
        subject: str,
        body: str,
        to_email: Optional[str] = None,
        html_body: Optional[str] = None
    ) -> bool:
        """
        Send an email alert.
        
        Args:
            subject: Email subject
            body: Plain text email body
            to_email: Recipient email (uses config default if not provided)
            html_body: Optional HTML version of the email body
            
        Returns:
            bool: True if email sent successfully
        """
        if not to_email:
            to_email = self.alert_email_to
        
        if not to_email:
            logger.error("No recipient email address configured")
            return False
        
        logger.info(f"Sending email alert to {to_email}")
        
        try:
            # Create message
            msg = MIMEMultipart('alternative')
            msg['From'] = self.smtp_username
            msg['To'] = to_email
            msg['Subject'] = subject
            msg['Date'] = datetime.utcnow().strftime('%a, %d %b %Y %H:%M:%S +0000')
            
            # Attach plain text version
            text_part = MIMEText(body, 'plain')
            msg.attach(text_part)
            
            # Attach HTML version if provided
            if html_body:
                html_part = MIMEText(html_body, 'html')
                msg.attach(html_part)
            
            # Send email
            with self._create_connection() as server:
                server.send_message(msg)
            
            logger.info("Email sent successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send email: {e}")
            return False
    
    def send_price_drop_alert(self, breaches: pd.DataFrame) -> bool:
        """
        Send alert for price drop threshold breaches.
        
        Args:
            breaches: DataFrame containing threshold breach records
            
        Returns:
            bool: True if alert sent successfully
        """
        if breaches.empty:
            logger.info("No breaches to alert on")
            return False
        
        logger.info(f"Sending price drop alert for {len(breaches)} breaches")
        
        # Create email subject
        if len(breaches) == 1:
            row = breaches.iloc[0]
            subject = f"🚨 Price Alert: {row['asset_name']} ({row['asset_symbol']})"
        else:
            subject = f"🚨 Price Alert: {len(breaches)} Assets Triggered"
        
        # Create plain text body
        body_parts = [
            "Market Tracker Price Drop Alert",
            "=" * 50,
            "",
            f"Alert Time: {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')} UTC",
            f"Threshold: {Config.PRICE_DROP_THRESHOLD}%",
            "",
            "Affected Assets:",
            "-" * 50,
        ]
        
        for _, row in breaches.iterrows():
            body_parts.extend([
                "",
                f"Asset: {row['asset_name']} ({row['asset_symbol']})",
                f"  Current Price: ${row['price']:,.2f}",
                f"  24h Change: {row.get('price_change_24h', 0):.2f}%",
                f"  Timestamp: {row['timestamp']}",
            ])
        
        body_parts.extend([
            "",
            "=" * 50,
            "This is an automated alert from the Market Tracker ETL Pipeline.",
        ])
        
        body = "\n".join(body_parts)
        
        # Create HTML body
        html_body = self._create_html_alert(breaches)
        
        return self.send_email(subject, body, html_body=html_body)
    
    def _create_html_alert(self, breaches: pd.DataFrame) -> str:
        """
        Create HTML-formatted alert email.
        
        Args:
            breaches: DataFrame containing breach records
            
        Returns:
            str: HTML formatted email body
        """
        rows_html = ""
        for _, row in breaches.iterrows():
            price_change = row.get('price_change_24h', 0)
            change_color = "#d32f2f" if price_change < 0 else "#388e3c"
            
            rows_html += f"""
            <tr>
                <td style="padding: 12px; border-bottom: 1px solid #e0e0e0;">
                    <strong>{row['asset_name']}</strong><br>
                    <span style="color: #666;">{row['asset_symbol']}</span>
                </td>
                <td style="padding: 12px; border-bottom: 1px solid #e0e0e0; text-align: right;">
                    ${row['price']:,.2f}
                </td>
                <td style="padding: 12px; border-bottom: 1px solid #e0e0e0; text-align: right; color: {change_color};">
                    {price_change:.2f}%
                </td>
                <td style="padding: 12px; border-bottom: 1px solid #e0e0e0; font-size: 12px;">
                    {row['timestamp'].strftime('%Y-%m-%d %H:%M') if hasattr(row['timestamp'], 'strftime') else row['timestamp']}
                </td>
            </tr>
            """
        
        html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="UTF-8">
            <style>
                body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
                .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
                .header {{ background-color: #d32f2f; color: white; padding: 20px; text-align: center; border-radius: 5px 5px 0 0; }}
                .content {{ background-color: #ffffff; padding: 20px; border: 1px solid #e0e0e0; }}
                .alert-info {{ background-color: #fff3cd; padding: 15px; border-left: 4px solid #ffc107; margin-bottom: 20px; }}
                table {{ width: 100%; border-collapse: collapse; margin-top: 20px; }}
                th {{ background-color: #f5f5f5; padding: 12px; text-align: left; font-weight: bold; border-bottom: 2px solid #ddd; }}
                .footer {{ background-color: #f5f5f5; padding: 15px; text-align: center; font-size: 12px; color: #666; border-radius: 0 0 5px 5px; }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1 style="margin: 0;">🚨 Price Drop Alert</h1>
                </div>
                <div class="content">
                    <div class="alert-info">
                        <strong>Alert Triggered:</strong> {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')} UTC<br>
                        <strong>Drop Threshold:</strong> {Config.PRICE_DROP_THRESHOLD}%<br>
                        <strong>Assets Affected:</strong> {len(breaches)}
                    </div>
                    
                    <h2 style="margin-top: 0;">Affected Assets</h2>
                    <table>
                        <thead>
                            <tr>
                                <th>Asset</th>
                                <th style="text-align: right;">Price (USD)</th>
                                <th style="text-align: right;">24h Change</th>
                                <th>Timestamp</th>
                            </tr>
                        </thead>
                        <tbody>
                            {rows_html}
                        </tbody>
                    </table>
                </div>
                <div class="footer">
                    <p style="margin: 0;">This is an automated alert from the Market Tracker ETL Pipeline.</p>
                    <p style="margin: 5px 0 0 0;">Do not reply to this email.</p>
                </div>
            </div>
        </body>
        </html>
        """
        
        return html
    
    def send_pipeline_error_alert(self, error_message: str, component: str) -> bool:
        """
        Send alert for pipeline errors.
        
        Args:
            error_message: Error message to include in alert
            component: Name of the component that failed
            
        Returns:
            bool: True if alert sent successfully
        """
        logger.info(f"Sending pipeline error alert for {component}")
        
        subject = f"⚠️ Pipeline Error: {component}"
        
        body = f"""
Market Tracker Pipeline Error Alert
{'=' * 50}

Component: {component}
Time: {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')} UTC

Error Details:
{'-' * 50}
{error_message}

{'=' * 50}
This is an automated alert from the Market Tracker ETL Pipeline.
Please investigate the issue as soon as possible.
        """
        
        return self.send_email(subject, body)
    
    def send_pipeline_success_summary(self, stats: Dict) -> bool:
        """
        Send summary email after successful pipeline execution.
        
        Args:
            stats: Dictionary containing pipeline statistics
            
        Returns:
            bool: True if alert sent successfully
        """
        logger.info("Sending pipeline success summary")
        
        subject = "✅ Market Tracker Pipeline - Execution Summary"
        
        body = f"""
Market Tracker Pipeline Summary
{'=' * 50}

Execution Time: {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')} UTC
Status: SUCCESS

Pipeline Statistics:
{'-' * 50}
Records Extracted: {stats.get('extracted', 0)}
Records Transformed: {stats.get('transformed', 0)}
Records Loaded: {stats.get('loaded', 0)}
Threshold Breaches: {stats.get('breaches', 0)}
Duration: {stats.get('duration', 'N/A')} seconds

Assets Tracked: {', '.join(stats.get('assets', []))}

{'=' * 50}
This is an automated summary from the Market Tracker ETL Pipeline.
        """
        
        return self.send_email(subject, body)
    
    def test_alert_system(self) -> bool:
        """
        Send a test email to verify alert system is working.
        
        Returns:
            bool: True if test email sent successfully
        """
        logger.info("Sending test alert")
        
        subject = "🧪 Test Alert - Market Tracker"
        body = f"""
This is a test email from the Market Tracker ETL Pipeline.

Test Time: {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')} UTC

If you received this email, the alert system is configured correctly.

Configuration:
- SMTP Server: {self.smtp_server}
- SMTP Port: {self.smtp_port}
- From: {self.smtp_username}
- To: {self.alert_email_to}
        """
        
        return self.send_email(subject, body)


def send_breach_alert(breaches: pd.DataFrame) -> bool:
    """
    Convenience function to send breach alert.
    
    Args:
        breaches: DataFrame with breach records
        
    Returns:
        bool: True if alert sent successfully
    """
    alert_manager = AlertManager()
    return alert_manager.send_price_drop_alert(breaches)


if __name__ == '__main__':
    # Test the alert system
    logger.info("Testing Alert System...")
    
    try:
        alert_manager = AlertManager()
        
        # Test with sample breach data
        test_breaches = pd.DataFrame([
            {
                'asset_id': 'bitcoin',
                'asset_name': 'Bitcoin',
                'asset_symbol': 'BTC',
                'price': 42350.00,
                'price_change_24h': -6.5,
                'timestamp': datetime.utcnow()
            },
            {
                'asset_id': 'ethereum',
                'asset_name': 'Ethereum',
                'asset_symbol': 'ETH',
                'price': 2250.00,
                'price_change_24h': -7.2,
                'timestamp': datetime.utcnow()
            }
        ])
        
        print("\n" + "="*60)
        print("Testing price drop alert...")
        print("="*60)
        
        # Note: This will only work if SMTP credentials are configured
        success = alert_manager.send_price_drop_alert(test_breaches)
        
        if success:
            print("✓ Alert sent successfully!")
        else:
            print("✗ Alert failed to send (check SMTP configuration)")
        
        print("\n" + "="*60)
        
    except Exception as e:
        logger.error(f"Test failed: {e}")
        print(f"\n✗ Alert test failed: {e}")
        print("Make sure SMTP credentials are configured in .env file")
