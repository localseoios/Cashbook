"""
Email Distribution System for Cashbook Application
Provides email functionality for report distribution and notifications
"""
import logging
import smtplib
import ssl
import os
import json

logger = logging.getLogger(__name__)
from utils.credential_manager import store_credential, get_credential
from datetime import datetime
from typing import List, Dict, Any, Optional
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders
from email.utils import formataddr


class EmailConfig:
    """Email configuration settings"""
    
    def __init__(self, smtp_server: str, smtp_port: int, username: str, 
                 password: str, use_tls: bool = True, sender_name: str = None):
        self.smtp_server = smtp_server
        self.smtp_port = smtp_port
        self.username = username
        self.password = password
        self.use_tls = use_tls
        self.sender_name = sender_name or username
    
    def to_dict(self):
        return {
            'smtp_server': self.smtp_server,
            'smtp_port': self.smtp_port,
            'username': self.username,
            'password': self.password,
            'use_tls': self.use_tls,
            'sender_name': self.sender_name
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]):
        return cls(
            data['smtp_server'],
            data['smtp_port'],
            data['username'],
            data['password'],
            data.get('use_tls', True),
            data.get('sender_name')
        )


class EmailTemplate:
    """Email template for different types of notifications"""
    
    def __init__(self, name: str, subject: str, body_html: str, body_text: str = None):
        self.name = name
        self.subject = subject
        self.body_html = body_html
        self.body_text = body_text or self._html_to_text(body_html)
    
    def _html_to_text(self, html: str) -> str:
        """Convert HTML to plain text (basic implementation)"""
        import re
        # Remove HTML tags
        text = re.sub('<[^<]+?>', '', html)
        # Replace common HTML entities
        text = text.replace('&nbsp;', ' ')
        text = text.replace('&amp;', '&')
        text = text.replace('&lt;', '<')
        text = text.replace('&gt;', '>')
        return text.strip()
    
    def render(self, variables: Dict[str, Any]) -> tuple:
        """Render template with variables"""
        subject = self.subject
        body_html = self.body_html
        body_text = self.body_text
        
        # Replace variables in subject and body
        for key, value in variables.items():
            placeholder = f"{{{key}}}"
            subject = subject.replace(placeholder, str(value))
            body_html = body_html.replace(placeholder, str(value))
            body_text = body_text.replace(placeholder, str(value))
        
        return subject, body_html, body_text


class EmailDistributionManager:
    """Manages email distribution for reports and notifications"""
    
    def __init__(self, db_path: str):
        self.db_path = db_path
        self.config_file = os.path.join(os.path.dirname(db_path), "email_config.json")
        self.templates_file = os.path.join(os.path.dirname(db_path), "email_templates.json")
        
        self.email_config = self._load_email_config()
        self.email_templates = self._load_email_templates()
        
        # Initialize default templates if none exist
        if not self.email_templates:
            self._create_default_templates()
    
    def _load_email_config(self) -> Optional[EmailConfig]:
        """Load email configuration from file (password from secure storage)"""
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r') as f:
                    data = json.load(f)
                # Password lives in the OS keyring, not the config file
                secure_password = get_credential("smtp_distribution", data.get('username', 'default'))
                if secure_password:
                    data['password'] = secure_password
                return EmailConfig.from_dict(data)
            except Exception as e:
                logger.error(f"Error loading email config: {e}")

        return None

    def _save_email_config(self):
        """Save email configuration to file (password stored securely, not in the file)"""
        if self.email_config:
            try:
                if self.email_config.password:
                    store_credential("smtp_distribution", self.email_config.username, self.email_config.password)

                config_data = self.email_config.to_dict()
                config_data['password'] = "***SECURED***"
                with open(self.config_file, 'w') as f:
                    json.dump(config_data, f, indent=2)
            except Exception as e:
                logger.error(f"Error saving email config: {e}")
    
    def _load_email_templates(self) -> Dict[str, EmailTemplate]:
        """Load email templates from file"""
        templates = {}
        
        if os.path.exists(self.templates_file):
            try:
                with open(self.templates_file, 'r') as f:
                    data = json.load(f)
                
                for name, template_data in data.items():
                    templates[name] = EmailTemplate(
                        name,
                        template_data['subject'],
                        template_data['body_html'],
                        template_data.get('body_text')
                    )
            except Exception as e:
                logger.error(f"Error loading email templates: {e}")
        
        return templates
    
    def _save_email_templates(self):
        """Save email templates to file"""
        try:
            data = {}
            for name, template in self.email_templates.items():
                data[name] = {
                    'subject': template.subject,
                    'body_html': template.body_html,
                    'body_text': template.body_text
                }
            
            with open(self.templates_file, 'w') as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            logger.error(f"Error saving email templates: {e}")
    
    def _create_default_templates(self):
        """Create default email templates"""
        # Report delivery template
        report_template = EmailTemplate(
            "report_delivery",
            "Scheduled Report: {report_name}",
            """
            <html>
            <body>
                <h2>Scheduled Report Delivery</h2>
                <p>Dear {recipient_name},</p>
                
                <p>Please find attached your scheduled report: <strong>{report_name}</strong></p>
                
                <p><strong>Report Details:</strong></p>
                <ul>
                    <li>Generated on: {generation_date}</li>
                    <li>Report period: {report_period}</li>
                    <li>Total records: {record_count}</li>
                </ul>
                
                <p>If you have any questions about this report, please contact us.</p>
                
                <p>Best regards,<br>
                Cashbook Application</p>
            </body>
            </html>
            """
        )
        
        # Error notification template
        error_template = EmailTemplate(
            "error_notification",
            "Report Generation Error: {report_name}",
            """
            <html>
            <body>
                <h2>Report Generation Error</h2>
                <p>Dear Administrator,</p>
                
                <p>An error occurred while generating the scheduled report: <strong>{report_name}</strong></p>
                
                <p><strong>Error Details:</strong></p>
                <ul>
                    <li>Error time: {error_time}</li>
                    <li>Error message: {error_message}</li>
                    <li>Report schedule: {schedule_info}</li>
                </ul>
                
                <p>Please check the system logs for more details and resolve the issue.</p>
                
                <p>Best regards,<br>
                Cashbook Application</p>
            </body>
            </html>
            """
        )
        
        # Summary notification template
        summary_template = EmailTemplate(
            "summary_notification",
            "Daily Report Summary",
            """
            <html>
            <body>
                <h2>Daily Report Summary</h2>
                <p>Dear {recipient_name},</p>
                
                <p>Here's your daily summary for {summary_date}:</p>
                
                <p><strong>Reports Generated:</strong> {reports_generated}</p>
                <p><strong>Total Records Processed:</strong> {total_records}</p>
                <p><strong>Successful Deliveries:</strong> {successful_deliveries}</p>
                <p><strong>Failed Deliveries:</strong> {failed_deliveries}</p>
                
                {report_list}
                
                <p>Best regards,<br>
                Cashbook Application</p>
            </body>
            </html>
            """
        )
        
        self.email_templates = {
            "report_delivery": report_template,
            "error_notification": error_template,
            "summary_notification": summary_template
        }
        
        self._save_email_templates()
    
    def configure_email(self, smtp_server: str, smtp_port: int, username: str, 
                       password: str, use_tls: bool = True, sender_name: str = None):
        """Configure email settings"""
        self.email_config = EmailConfig(smtp_server, smtp_port, username, password, use_tls, sender_name)
        self._save_email_config()
    
    def test_email_connection(self) -> tuple:
        """Test email connection and return (success, message)"""
        if not self.email_config:
            return False, "Email not configured"
        
        try:
            if self.email_config.use_tls:
                server = smtplib.SMTP(self.email_config.smtp_server, self.email_config.smtp_port)
                server.starttls()
            else:
                server = smtplib.SMTP_SSL(self.email_config.smtp_server, self.email_config.smtp_port)
            
            server.login(self.email_config.username, self.email_config.password)
            server.quit()
            
            return True, "Email connection successful"
        
        except Exception as e:
            return False, f"Email connection failed: {str(e)}"
    
    def send_report_email(self, recipients: List[str], report_name: str, 
                         attachment_path: str, template_variables: Dict[str, Any] = None) -> tuple:
        """Send report via email"""
        if not self.email_config:
            return False, "Email not configured"
        
        template_variables = template_variables or {}
        template_variables.update({
            'report_name': report_name,
            'generation_date': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'recipient_name': 'User'
        })
        
        template = self.email_templates.get('report_delivery')
        if not template:
            return False, "Report delivery template not found"
        
        subject, body_html, body_text = template.render(template_variables)
        
        return self._send_email_with_attachment(recipients, subject, body_html, body_text, attachment_path)
    
    def send_error_notification(self, recipients: List[str], report_name: str, 
                               error_message: str, schedule_info: str = "") -> tuple:
        """Send error notification email"""
        if not self.email_config:
            return False, "Email not configured"
        
        template_variables = {
            'report_name': report_name,
            'error_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'error_message': error_message,
            'schedule_info': schedule_info
        }
        
        template = self.email_templates.get('error_notification')
        if not template:
            return False, "Error notification template not found"
        
        subject, body_html, body_text = template.render(template_variables)
        
        return self._send_email(recipients, subject, body_html, body_text)
    
    def send_summary_notification(self, recipients: List[str], summary_data: Dict[str, Any]) -> tuple:
        """Send daily summary notification"""
        if not self.email_config:
            return False, "Email not configured"
        
        # Build report list HTML
        report_list_html = "<h3>Generated Reports:</h3><ul>"
        for report in summary_data.get('reports', []):
            report_list_html += f"<li>{report['name']} - {report['status']}</li>"
        report_list_html += "</ul>"
        
        template_variables = {
            'recipient_name': 'Administrator',
            'summary_date': datetime.now().strftime('%Y-%m-%d'),
            'reports_generated': summary_data.get('reports_generated', 0),
            'total_records': summary_data.get('total_records', 0),
            'successful_deliveries': summary_data.get('successful_deliveries', 0),
            'failed_deliveries': summary_data.get('failed_deliveries', 0),
            'report_list': report_list_html
        }
        
        template = self.email_templates.get('summary_notification')
        if not template:
            return False, "Summary notification template not found"
        
        subject, body_html, body_text = template.render(template_variables)
        
        return self._send_email(recipients, subject, body_html, body_text)
    
    def _send_email(self, recipients: List[str], subject: str, body_html: str, body_text: str) -> tuple:
        """Send email without attachment"""
        try:
            msg = MIMEMultipart('alternative')
            msg['From'] = formataddr((self.email_config.sender_name, self.email_config.username))
            msg['To'] = ', '.join(recipients)
            msg['Subject'] = subject
            
            # Add text and HTML parts
            part1 = MIMEText(body_text, 'plain')
            part2 = MIMEText(body_html, 'html')
            
            msg.attach(part1)
            msg.attach(part2)
            
            # Send email
            if self.email_config.use_tls:
                server = smtplib.SMTP(self.email_config.smtp_server, self.email_config.smtp_port)
                server.starttls()
            else:
                server = smtplib.SMTP_SSL(self.email_config.smtp_server, self.email_config.smtp_port)
            
            server.login(self.email_config.username, self.email_config.password)
            server.sendmail(self.email_config.username, recipients, msg.as_string())
            server.quit()
            
            return True, "Email sent successfully"
        
        except Exception as e:
            return False, f"Failed to send email: {str(e)}"
    
    def _send_email_with_attachment(self, recipients: List[str], subject: str, 
                                   body_html: str, body_text: str, attachment_path: str) -> tuple:
        """Send email with attachment"""
        try:
            msg = MIMEMultipart()
            msg['From'] = formataddr((self.email_config.sender_name, self.email_config.username))
            msg['To'] = ', '.join(recipients)
            msg['Subject'] = subject
            
            # Add body
            body = MIMEMultipart('alternative')
            body.attach(MIMEText(body_text, 'plain'))
            body.attach(MIMEText(body_html, 'html'))
            msg.attach(body)
            
            # Add attachment
            if os.path.exists(attachment_path):
                with open(attachment_path, "rb") as attachment:
                    part = MIMEBase('application', 'octet-stream')
                    part.set_payload(attachment.read())
                
                encoders.encode_base64(part)
                
                filename = os.path.basename(attachment_path)
                part.add_header(
                    'Content-Disposition',
                    f'attachment; filename= {filename}'
                )
                
                msg.attach(part)
            
            # Send email
            if self.email_config.use_tls:
                server = smtplib.SMTP(self.email_config.smtp_server, self.email_config.smtp_port)
                server.starttls()
            else:
                server = smtplib.SMTP_SSL(self.email_config.smtp_server, self.email_config.smtp_port)
            
            server.login(self.email_config.username, self.email_config.password)
            server.sendmail(self.email_config.username, recipients, msg.as_string())
            server.quit()
            
            return True, "Email with attachment sent successfully"
        
        except Exception as e:
            return False, f"Failed to send email with attachment: {str(e)}"
    
    def add_email_template(self, name: str, subject: str, body_html: str, body_text: str = None):
        """Add a new email template"""
        self.email_templates[name] = EmailTemplate(name, subject, body_html, body_text)
        self._save_email_templates()
    
    def get_email_templates(self) -> Dict[str, EmailTemplate]:
        """Get all email templates"""
        return self.email_templates.copy()
    
    def delete_email_template(self, name: str) -> bool:
        """Delete an email template"""
        if name in self.email_templates:
            del self.email_templates[name]
            self._save_email_templates()
            return True
        return False
