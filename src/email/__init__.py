"""
Email Integration

Generates and sends client emails for the fulfillment automation.
"""

from src.email.templates import generate_welcome_email, WelcomeEmailData

__all__ = [
    "generate_welcome_email",
    "WelcomeEmailData",
]
