"""
Email Templates

Generates formatted emails for client communication.
"""

import logging
from dataclasses import dataclass
from typing import Optional

logger = logging.getLogger(__name__)


@dataclass
class WelcomeEmailData:
    """Data required for welcome email."""
    client_name: str
    contact_name: str
    contact_email: str
    service_type: str
    booking_url: Optional[str] = None
    clickup_url: Optional[str] = None
    drive_url: Optional[str] = None
    owner_name: Optional[str] = None
    owner_email: Optional[str] = None


@dataclass
class GeneratedEmail:
    """Generated email ready to send or review."""
    to: str
    subject: str
    body_text: str
    body_html: str


def generate_welcome_email(data: WelcomeEmailData) -> GeneratedEmail:
    """
    Generate onboarding welcome email.

    Args:
        data: WelcomeEmailData with client and project info

    Returns:
        GeneratedEmail with subject and body (text and HTML)
    """
    logger.info(f"Generating welcome email for {data.client_name}")

    # Determine greeting name (first name if available)
    greeting_name = data.contact_name.split()[0] if data.contact_name else "there"

    # Build subject
    subject = f"Welcome to {data.service_type.replace('_', ' ').title()} - Let's Get Started!"

    # Build plain text body
    body_text = f"""Hi {greeting_name},

Welcome aboard! We're excited to begin working with {data.client_name}.

NEXT STEPS
----------

1. Schedule Your Onboarding Call
   This is where we'll dive deep into your business, goals, and requirements.
"""

    if data.booking_url:
        body_text += f"""
   Book your call here: {data.booking_url}
"""

    body_text += """
2. Prepare for the Call
   Think about:
   - Your target audience and ideal customer
   - Your unique value proposition
   - Any design preferences or brand guidelines
   - Competitors you admire (or want to differentiate from)

3. Share Any Existing Materials
   If you have brand assets, previous marketing materials, or relevant documents,
   feel free to share them before our call.

"""

    if data.drive_url:
        body_text += f"""PROJECT RESOURCES
-----------------
Your project folder: {data.drive_url}

"""

    if data.clickup_url:
        body_text += f"""Track project progress: {data.clickup_url}

"""

    body_text += """WHAT TO EXPECT
--------------

After our onboarding call, we'll:
- Create a detailed project brief based on our discussion
- Develop messaging and copy tailored to your audience
- Design and build your deliverables
- Keep you updated at every milestone

"""

    if data.owner_name:
        body_text += f"""Your project owner is {data.owner_name}"""
        if data.owner_email:
            body_text += f""" ({data.owner_email})"""
        body_text += """. Feel free to reach out with any questions.

"""

    body_text += """Looking forward to our call!

Best regards,
The Team
"""

    # Build HTML body
    body_html = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <style>
        body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; line-height: 1.6; color: #333; max-width: 600px; margin: 0 auto; padding: 20px; }}
        h1 {{ color: #2563eb; font-size: 24px; }}
        h2 {{ color: #1e40af; font-size: 18px; margin-top: 30px; }}
        .cta-button {{ display: inline-block; background: #2563eb; color: white; padding: 12px 24px; text-decoration: none; border-radius: 6px; margin: 10px 0; }}
        .cta-button:hover {{ background: #1d4ed8; }}
        .info-box {{ background: #f3f4f6; padding: 15px; border-radius: 8px; margin: 15px 0; }}
        ul {{ padding-left: 20px; }}
        li {{ margin: 8px 0; }}
        .footer {{ margin-top: 30px; padding-top: 20px; border-top: 1px solid #e5e7eb; color: #6b7280; font-size: 14px; }}
    </style>
</head>
<body>
    <h1>Welcome, {greeting_name}!</h1>

    <p>We're excited to begin working with <strong>{data.client_name}</strong>.</p>

    <h2>Next Steps</h2>

    <div class="info-box">
        <strong>1. Schedule Your Onboarding Call</strong>
        <p>This is where we'll dive deep into your business, goals, and requirements.</p>
"""

    if data.booking_url:
        body_html += f"""        <a href="{data.booking_url}" class="cta-button">Book Your Call</a>
"""

    body_html += """    </div>

    <div class="info-box">
        <strong>2. Prepare for the Call</strong>
        <p>Think about:</p>
        <ul>
            <li>Your target audience and ideal customer</li>
            <li>Your unique value proposition</li>
            <li>Any design preferences or brand guidelines</li>
            <li>Competitors you admire (or want to differentiate from)</li>
        </ul>
    </div>

    <div class="info-box">
        <strong>3. Share Any Existing Materials</strong>
        <p>If you have brand assets, previous marketing materials, or relevant documents, feel free to share them before our call.</p>
    </div>
"""

    if data.drive_url or data.clickup_url:
        body_html += """
    <h2>Project Resources</h2>
    <ul>
"""
        if data.drive_url:
            body_html += f"""        <li><a href="{data.drive_url}">Project Folder (Google Drive)</a></li>
"""
        if data.clickup_url:
            body_html += f"""        <li><a href="{data.clickup_url}">Project Tasks (ClickUp)</a></li>
"""
        body_html += """    </ul>
"""

    body_html += """
    <h2>What to Expect</h2>
    <p>After our onboarding call, we'll:</p>
    <ul>
        <li>Create a detailed project brief based on our discussion</li>
        <li>Develop messaging and copy tailored to your audience</li>
        <li>Design and build your deliverables</li>
        <li>Keep you updated at every milestone</li>
    </ul>
"""

    if data.owner_name:
        body_html += f"""
    <p>Your project owner is <strong>{data.owner_name}</strong>"""
        if data.owner_email:
            body_html += f""" (<a href="mailto:{data.owner_email}">{data.owner_email}</a>)"""
        body_html += """. Feel free to reach out with any questions.</p>
"""

    body_html += """
    <p>Looking forward to our call!</p>

    <div class="footer">
        <p>Best regards,<br>The Team</p>
    </div>
</body>
</html>
"""

    return GeneratedEmail(
        to=data.contact_email,
        subject=subject,
        body_text=body_text,
        body_html=body_html,
    )


# =============================================================================
# Event Emission
# =============================================================================

@dataclass
class ProjectSetupCompleteEvent:
    """
    Event emitted when Auto1 project setup is complete.

    Downstream automations listen for this event to trigger:
    - Auto2: Onboarding call processing (after call completed)

    In production, this would be published to:
    - Webhook endpoint
    - Message queue (SQS, RabbitMQ)
    - Event bus (EventBridge)
    """
    event_type: str = "PROJECT_CORE_SETUP_DONE"
    client_name: str = ""
    client_email: str = ""
    service_type: str = ""
    clickup_project_id: str = ""
    clickup_project_url: str = ""
    drive_folder_id: str = ""
    drive_folder_url: str = ""
    onboarding_task_id: str = ""
    booking_url: str = ""


def emit_project_setup_complete(event: ProjectSetupCompleteEvent) -> bool:
    """
    Emit PROJECT_CORE_SETUP_DONE event.

    In production, this would send to a webhook or message queue.
    For now, logs the event for manual verification.

    Args:
        event: ProjectSetupCompleteEvent with all project data

    Returns:
        True if event emitted successfully
    """
    logger.info(f"EVENT: {event.event_type}")
    logger.info(f"  Client: {event.client_name}")
    logger.info(f"  Service: {event.service_type}")
    logger.info(f"  ClickUp: {event.clickup_project_url}")
    logger.info(f"  Drive: {event.drive_folder_url}")
    logger.info(f"  Booking: {event.booking_url}")

    # TODO: In production, publish to:
    # - requests.post(WEBHOOK_URL, json=asdict(event))
    # - sqs_client.send_message(QueueUrl=..., MessageBody=json.dumps(asdict(event)))
    # - eventbridge.put_events(Entries=[...])

    return True
