#!/usr/bin/env python3
"""
LinkedIn Auto-Responder

Main entry point for the LinkedIn LLM-based automated response system.

Usage:
    # Run webhook server (for production)
    python linkedin_responder.py serve

    # Test connectivity
    python linkedin_responder.py test

    # Check stats
    python linkedin_responder.py stats

    # Process pending approvals (if using approval mode)
    python linkedin_responder.py approve

Environment Variables Required:
    UNIPILE_API_KEY     - Your Unipile API key
    ANTHROPIC_API_KEY   - Your Anthropic API key

Optional:
    UNIPILE_DSN                   - Unipile server (default: api1.unipile.com:13241)
    LINKEDIN_MAX_DAILY_RESPONSES  - Max responses per day (default: 50)
    LINKEDIN_MIN_DELAY_SECONDS    - Min delay before response (default: 30)
    LINKEDIN_MAX_DELAY_SECONDS    - Max delay before response (default: 120)
    LINKEDIN_SYSTEM_PROMPT        - Custom system prompt for LLM
"""

import argparse
import logging
import sys

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


def cmd_serve(args):
    """Run the webhook server."""
    import uvicorn
    from src.linkedin.webhook_handler import app

    logger.info(f"Starting LinkedIn Auto-Responder on port {args.port}...")
    logger.info("Make sure to register your webhook URL in Unipile dashboard:")
    logger.info(f"  Webhook URL: https://your-domain/webhook/unipile")
    logger.info("")
    logger.info("For local development, use ngrok:")
    logger.info(f"  ngrok http {args.port}")
    logger.info("")

    uvicorn.run(
        app,
        host=args.host,
        port=args.port,
        reload=args.reload,
    )


def cmd_test(args):
    """Test connectivity to Unipile and Anthropic."""
    from src.config import LINKEDIN_CONFIGURED, UNIPILE_API_KEY, ANTHROPIC_API_KEY

    print("=" * 60)
    print("LinkedIn Auto-Responder - Connectivity Test")
    print("=" * 60)
    print()

    # Check configuration
    print("Configuration:")
    print(f"  UNIPILE_API_KEY: {'*' * 8 + UNIPILE_API_KEY[-4:] if UNIPILE_API_KEY else '❌ NOT SET'}")
    print(f"  ANTHROPIC_API_KEY: {'*' * 8 + ANTHROPIC_API_KEY[-4:] if ANTHROPIC_API_KEY else '❌ NOT SET'}")
    print(f"  LINKEDIN_CONFIGURED: {LINKEDIN_CONFIGURED}")
    print()

    if not LINKEDIN_CONFIGURED:
        print("❌ Missing required configuration. Set UNIPILE_API_KEY and ANTHROPIC_API_KEY.")
        sys.exit(1)

    # Test Unipile
    print("Testing Unipile connection...")
    try:
        from src.linkedin.unipile_client import UnipileClient
        client = UnipileClient()
        accounts = client.get_accounts()
        print(f"  ✅ Unipile connected - {len(accounts)} account(s) found")
        for acc in accounts:
            print(f"     - {acc.get('provider', 'unknown')}: {acc.get('name', 'unnamed')}")
    except Exception as e:
        print(f"  ❌ Unipile connection failed: {e}")

    print()

    # Test Anthropic
    print("Testing Anthropic (Claude) connection...")
    try:
        from src.linkedin.llm_responder import LLMResponder
        responder = LLMResponder()
        if responder.health_check():
            print(f"  ✅ Anthropic connected - Model: {responder.model}")
        else:
            print("  ❌ Anthropic health check failed")
    except Exception as e:
        print(f"  ❌ Anthropic connection failed: {e}")

    print()
    print("=" * 60)


def cmd_stats(args):
    """Show current statistics."""
    from src.linkedin.safety import RateLimiter, ApprovalQueue

    print("=" * 60)
    print("LinkedIn Auto-Responder - Statistics")
    print("=" * 60)
    print()

    # Rate limit stats
    limiter = RateLimiter()
    stats = limiter.get_stats()
    print("Rate Limiting:")
    print(f"  Date: {stats['date']}")
    print(f"  Responses today: {stats['count']} / {stats['max_daily']}")
    print(f"  Remaining: {stats['remaining']}")
    print(f"  Messages processed: {stats['messages_processed']}")
    print()

    # Approval queue stats
    queue = ApprovalQueue()
    pending = queue.get_pending()
    print("Approval Queue:")
    print(f"  Pending approvals: {len(pending)}")
    if pending:
        print("  Pending messages:")
        for item in pending[:5]:  # Show first 5
            print(f"    - From {item['sender_name']}: {item['original_message'][:40]}...")
    print()
    print("=" * 60)


def cmd_approve(args):
    """Interactive approval of pending responses."""
    from src.linkedin.safety import ApprovalQueue, RateLimiter
    from src.linkedin.unipile_client import UnipileClient
    from src.linkedin.safety import ResponseDelayer

    queue = ApprovalQueue()
    pending = queue.get_pending()

    if not pending:
        print("No pending approvals.")
        return

    print(f"Found {len(pending)} pending approval(s)")
    print()

    client = UnipileClient()
    limiter = RateLimiter()
    delayer = ResponseDelayer()

    for item in pending:
        print("=" * 60)
        print(f"From: {item['sender_name']}")
        print(f"Message: {item['original_message']}")
        print("-" * 60)
        print(f"Generated Response:")
        print(item['generated_response'])
        print("-" * 60)

        while True:
            action = input("Action? [a]pprove / [r]eject / [s]kip / [q]uit: ").lower().strip()

            if action == 'a':
                # Check rate limit
                if not limiter.can_respond():
                    print("❌ Rate limit reached, cannot send more today.")
                    break

                # Send with delay
                print(f"Waiting {delayer.min_seconds}-{delayer.max_seconds}s before sending...")
                delay = delayer.wait()
                print(f"Waited {delay:.1f}s, sending...")

                try:
                    client.send_message(item['chat_id'], item['generated_response'])
                    queue.approve(item['message_id'])
                    limiter.record_response(item['message_id'])
                    print("✅ Sent and approved")
                except Exception as e:
                    print(f"❌ Failed to send: {e}")
                break

            elif action == 'r':
                reason = input("Rejection reason (optional): ").strip()
                queue.reject(item['message_id'], reason)
                print("❌ Rejected")
                break

            elif action == 's':
                print("Skipped")
                break

            elif action == 'q':
                print("Quitting...")
                return

            else:
                print("Invalid action. Use a/r/s/q")

        print()


def cmd_send(args):
    """Send a test message (for debugging)."""
    from src.linkedin.unipile_client import UnipileClient
    from src.linkedin.llm_responder import LLMResponder

    client = UnipileClient()

    if args.generate:
        # Generate with LLM
        responder = LLMResponder()
        generated = responder.generate_response(
            incoming_message=args.context or "Hello!",
            sender_name="Test User",
        )
        message = generated.text
        print(f"Generated response: {message}")
    else:
        message = args.message

    if not args.dry_run:
        print(f"Sending to chat {args.chat_id}...")
        result = client.send_message(args.chat_id, message)
        print(f"✅ Sent: {result}")
    else:
        print(f"[DRY RUN] Would send to {args.chat_id}: {message}")


def main():
    parser = argparse.ArgumentParser(
        description="LinkedIn Auto-Responder - LLM-based automated responses",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # serve
    serve_parser = subparsers.add_parser("serve", help="Run the webhook server")
    serve_parser.add_argument("--host", default="0.0.0.0", help="Host to bind to")
    serve_parser.add_argument("--port", type=int, default=8000, help="Port to bind to")
    serve_parser.add_argument("--reload", action="store_true", help="Enable auto-reload")

    # test
    subparsers.add_parser("test", help="Test connectivity")

    # stats
    subparsers.add_parser("stats", help="Show current statistics")

    # approve
    subparsers.add_parser("approve", help="Interactive approval of pending responses")

    # send (for debugging)
    send_parser = subparsers.add_parser("send", help="Send a test message")
    send_parser.add_argument("chat_id", help="Chat ID to send to")
    send_parser.add_argument("--message", "-m", help="Message to send")
    send_parser.add_argument("--generate", "-g", action="store_true", help="Generate with LLM")
    send_parser.add_argument("--context", "-c", help="Context for LLM generation")
    send_parser.add_argument("--dry-run", action="store_true", help="Don't actually send")

    args = parser.parse_args()

    if args.command == "serve":
        cmd_serve(args)
    elif args.command == "test":
        cmd_test(args)
    elif args.command == "stats":
        cmd_stats(args)
    elif args.command == "approve":
        cmd_approve(args)
    elif args.command == "send":
        if not args.message and not args.generate:
            print("Error: Either --message or --generate is required")
            sys.exit(1)
        cmd_send(args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
