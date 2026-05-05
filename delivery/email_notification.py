import os
import smtplib
from typing import Optional
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from dotenv import load_dotenv

load_dotenv(override=True)

def generate_combined_html(updates: list[dict], vendor: Optional[str] = None) -> str:
    """
    Generate an HTML email with two sections: Updates and Press.
    Handles different data structures for blog posts and press releases.
    """
    html_content = """
    <html>
    <head>
        <style>
            body {
                font-family: Arial, sans-serif;
                padding: 20px;
                background-color: #f9f9f9;
            }
            h2 {
                color: #333;
                border-bottom: 2px solid #ddd;
                padding-bottom: 10px;
            }
            .section {
                margin-bottom: 40px;
                background-color: #fff;
                padding: 20px;
                border-radius: 8px;
                box-shadow: 0 2px 5px rgba(0,0,0,0.1);
            }
            .update-block {
                margin-bottom: 30px;
                padding: 15px;
                border-left: 4px solid #4a90e2;
                background-color: #f8f9fa;
            }
            .press-block {
                margin-bottom: 30px;
                padding: 15px;
                border-left: 4px solid #50c878;
                background-color: #f0f8f0;
            }
            table {
                width: 100%;
                border-collapse: collapse;
                background-color: #fff;
            }
            th, td {
                border: 1px solid #ccc;
                padding: 10px;
                text-align: left;
                vertical-align: top;
            }
            th {
                background-color: #f0f0f0;
                font-weight: bold;
                width: 120px;
            }
            .section-title {
                display: flex;
                align-items: center;
                gap: 10px;
            }
        </style>
    </head>
    <body>
    """

    # Updates section (for blog posts)
    html_content += f"""
    <div class="section">
        <div class="section-title">
            <h2>📬 {vendor} Updates</h2>
        </div>
    """
    
    # Filter blog posts (items with 'classification' field)
    blog_posts = [item for item in updates if 'classification' in item]
    
    for i, update in enumerate(blog_posts, start=1):
        html_content += f"""
        <div class="update-block">
            <strong>Update {i}</strong>
            <table>
                <tr><th>Title</th><td>{update.get('title', 'N/A')}</td></tr>
                <tr><th>Publish Date</th><td>{update.get('publish_date', 'N/A')}</td></tr>
                <tr><th>Link</th><td><a href="{update.get('url', '#')}">{update.get('url', 'N/A')}</a></td></tr>
                <tr><th>Tags</th><td>{', '.join(update.get('tags', []))}</td></tr>
                <tr><th>Summary</th><td>{update.get('summary', 'No summary available').replace('\n', '<br>')}</td></tr>
            </table>
        </div>
        """
        
    html_content += "</div>"

    # Press section (for press releases)
    html_content += f"""
    <div class="section">
        <div class="section-title">
            <h2>📰 {vendor} Press Releases</h2>
        </div>
    """
    
    # Filter press releases (items with 'content_chunks' field)
    press_releases = [item for item in updates if 'content_chunks' in item]
    
    for i, press in enumerate(press_releases, start=1):
        # Create a summary from the first content chunk if available
        summary = press.get('content_chunks', ['No content available'])[0] if press.get('content_chunks') else 'No content available'
        
        html_content += f"""
        <div class="press-block">
            <strong>Press Release {i}</strong>
            <table>
                <tr><th>Title</th><td>{press.get('title', 'N/A')}</td></tr>
                <tr><th>Publish Date</th><td>{press.get('publish_date', 'N/A')}</td></tr>
                <tr><th>Link</th><td><a href="{press.get('url', '#')}">{press.get('url', 'N/A')}</a></td></tr>
                <tr><th>Source</th><td>{press.get('source', 'N/A')}</td></tr>
                <tr><th>Summary</th><td>{summary.replace('\n', '<br>')}</td></tr>
            </table>
        </div>
        """
        
    html_content += "</div>"

    html_content += "</body></html>"
    return html_content

def send_email_notification(updates: list[dict], vendor: Optional[str] = None) -> bool:
    """
    Sends a single HTML email with all updates to multiple recipients.
    Returns True if successful, False otherwise.
    """
    host = os.getenv("EMAIL_HOST")
    port = int(os.getenv("EMAIL_PORT", 587))
    username = os.getenv("EMAIL_USER")
    password = os.getenv("EMAIL_PASS")

    # Multiple recipients separated by comma in the .env file
    recipients = os.getenv("EMAIL_TO").split(",")  # e.g., "a@example.com,b@example.com"

    html = generate_combined_html(updates, vendor)

    # Count items by type for the subject line
    blog_count = len([item for item in updates if 'classification' in item])
    press_count = len([item for item in updates if 'content_chunks' in item])
    
    subject = f"{vendor} Weekly Digest ({blog_count} updates, {press_count} press releases)"

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = username
    msg["To"] = ", ".join(recipients)

    part_html = MIMEText(html, "html")
    msg.attach(part_html)

    try:
        with smtplib.SMTP(host, port) as server:
            server.starttls()
            server.login(username, password)
            server.sendmail(msg["From"], recipients, msg.as_string())

        print(f"Email sent successfully.")
        return True
    except Exception as e:
        print("Email failed:", str(e))
        return False