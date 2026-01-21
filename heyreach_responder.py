#!/usr/bin/env python3
"""
HeyReach LinkedIn Auto-Responder

Main entry point for the HeyReach LLM-based automated response system.
Alternative to Unipile-based linkedin_responder.py.

Usage:
    # Run webhook server (for production)
    python heyreach_responder.py serve

    # Test connectivity
    python heyreach_responder.py test

    # Check stats
    python heyreach_responder.py stats

    # Process pending approvals (if using approval mode)
    python heyreach_responder.py approve

    # Poll mode: Check for new messages without webhooks
    python heyreach_responder.py poll

Environment Variables Required:
    HEYREACH_API_KEY    - Your HeyReach API key (get from Integrations > n8n)
    OPENROUTER_API_KEY  - Your OpenRouter API key

Optional:
    HEYREACH_API_URL              - HeyReach API URL (default: https://api.heyreach.io/api/public)
    OPENROUTER_MODEL              - LLM model to use (default: anthropic/claude-sonnet-4)
    LINKEDIN_MAX_DAILY_RESPONSES  - Max responses per day (default: 50)
    LINKEDIN_MIN_DELAY_SECONDS    - Min delay before response (default: 30)
    LINKEDIN_MAX_DELAY_SECONDS    - Max delay before response (default: 120)
    LINKEDIN_SYSTEM_PROMPT        - Custom system prompt for LLM
"""

import argparse
import logging
import sys
import time

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


def cmd_serve(args):
    """Run the webhook server."""
    import uvicorn
    from src.linkedin.heyreach_webhook_handler import app

    logger.info(f"Starting HeyReach LinkedIn Auto-Responder on port {args.port}...")
    logger.info("Configure your webhook URL in HeyReach dashboard:")
    logger.info("  Dashboard > Integrations > Webhooks")
    logger.info(f"  Webhook URL: https://your-domain/webhook/heyreach")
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
    """Test connectivity to HeyReach and OpenRouter."""
    from src.config import HEYREACH_CONFIGURED, HEYREACH_API_KEY, OPENROUTER_API_KEY

    print("=" * 60)
    print("HeyReach LinkedIn Auto-Responder - Connectivity Test")
    print("=" * 60)
    print()

    # Check configuration
    print("Configuration:")
    print(f"  HEYREACH_API_KEY: {'*' * 8 + HEYREACH_API_KEY[-4:] if HEYREACH_API_KEY else '❌ NOT SET'}")
    print(f"  OPENROUTER_API_KEY: {'*' * 8 + OPENROUTER_API_KEY[-4:] if OPENROUTER_API_KEY else '❌ NOT SET'}")
    print(f"  HEYREACH_CONFIGURED: {HEYREACH_CONFIGURED}")
    print()

    if not HEYREACH_CONFIGURED:
        print("❌ Missing required configuration.")
        print("   Set HEYREACH_API_KEY and OPENROUTER_API_KEY in .env file.")
        print("")
        print("   To get HeyReach API key:")
        print("   1. Go to HeyReach Dashboard > Integrations")
        print("   2. Find n8n and click 'Connect Now'")
        print("   3. Generate API key (works for any integration, not just n8n)")
        sys.exit(1)

    # Test HeyReach
    print("Testing HeyReach connection...")
    try:
        from src.linkedin.heyreach_client import HeyReachClient
        client = HeyReachClient()
        accounts = client.get_linkedin_accounts()
        print(f"  ✅ HeyReach connected - {len(accounts)} LinkedIn account(s) found")
        for acc in accounts:
            name = acc.get('name', acc.get('fullName', 'unnamed'))
            status = acc.get('status', 'unknown')
            print(f"     - {name} ({status})")
    except Exception as e:
        print(f"  ❌ HeyReach connection failed: {e}")

    print()

    # Test OpenRouter
    print("Testing OpenRouter (LLM) connection...")
    try:
        from src.linkedin.llm_responder import LLMResponder
        responder = LLMResponder()
        if responder.health_check():
            print(f"  ✅ OpenRouter connected - Model: {responder.model}")
        else:
            print("  ❌ OpenRouter health check failed")
    except Exception as e:
        print(f"  ❌ OpenRouter connection failed: {e}")

    print()

    # Test getting campaigns
    print("Testing HeyReach campaigns...")
    try:
        from src.linkedin.heyreach_client import HeyReachClient
        client = HeyReachClient()
        campaigns = client.get_campaigns()
        print(f"  ✅ Found {len(campaigns)} campaign(s)")
        for camp in campaigns[:5]:  # Show first 5
            name = camp.get('name', 'unnamed')
            status = camp.get('status', 'unknown')
            print(f"     - {name} ({status})")
    except Exception as e:
        print(f"  ❌ Failed to fetch campaigns: {e}")

    print()
    print("=" * 60)


def cmd_stats(args):
    """Show current statistics."""
    from src.linkedin.safety import RateLimiter, ApprovalQueue

    print("=" * 60)
    print("HeyReach LinkedIn Auto-Responder - Statistics")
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
    from src.linkedin.safety import ApprovalQueue, RateLimiter, ResponseDelayer
    from src.linkedin.heyreach_client import HeyReachClient

    queue = ApprovalQueue()
    pending = queue.get_pending()

    if not pending:
        print("No pending approvals.")
        return

    print(f"Found {len(pending)} pending approval(s)")
    print()

    client = HeyReachClient()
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


def cmd_poll(args):
    """
    Poll for new messages (alternative to webhooks).

    Useful when you can't set up webhooks or want to run periodically.
    """
    from src.linkedin.heyreach_client import HeyReachClient
    from src.linkedin.llm_responder import LLMResponder
    from src.linkedin.safety import RateLimiter, ResponseDelayer, MessageFilter

    print("=" * 60)
    print("HeyReach Poll Mode - Checking for New Messages")
    print("=" * 60)
    print()

    client = HeyReachClient()
    responder = LLMResponder()
    limiter = RateLimiter()
    delayer = ResponseDelayer()
    message_filter = MessageFilter()

    # Get LinkedIn accounts
    accounts = client.get_linkedin_accounts()
    if not accounts:
        print("❌ No LinkedIn accounts connected")
        return

    account_id = accounts[0].get('id')
    print(f"Using LinkedIn account: {accounts[0].get('name', account_id)}")
    print()

    # Get conversations with potential new messages
    conversations = client.get_unread_conversations(linkedin_account_id=account_id)
    print(f"Found {len(conversations)} conversation(s) with inbound messages")
    print()

    processed = 0
    for conv in conversations:
        conv_id = conv.get('id')
        lead_name = conv.get('lead', {}).get('name', 'Unknown')
        last_message = conv.get('lastMessage', {})
        message_text = last_message.get('text', '')
        message_id = last_message.get('id', '')

        if not message_text:
            continue

        print(f"Conversation with {lead_name}:")
        print(f"  Last message: {message_text[:60]}...")

        # Check if already responded (duplicate check)
        if limiter.is_duplicate(message_id):
            print(f"  ⏭️  Already processed, skipping")
            continue

        # Check rate limit
        if not limiter.can_respond():
            print(f"  ⚠️  Rate limit reached, stopping")
            break

        # Filter check
        should_respond, reason = message_filter.should_respond(
            message_text=message_text,
            sender_id=conv.get('lead', {}).get('id', ''),
            account_user_id=account_id,
            sender_name=lead_name,
        )

        if not should_respond:
            print(f"  ⏭️  Filtered: {reason}")
            continue

        # Get conversation history for context
        history = client.get_conversation_history(
            conversation_id=conv_id,
            linkedin_account_id=account_id,
            limit=5,
        )

        # Generate response
        print(f"  🤖 Generating response...")
        generated = responder.generate_response(
            incoming_message=message_text,
            sender_name=lead_name,
            chat_history=history,
        )

        # Validate
        is_valid, validation_reason = responder.validate_response(generated.text)
        if not is_valid:
            print(f"  ❌ Response failed validation: {validation_reason}")
            continue

        if args.dry_run:
            print(f"  [DRY RUN] Would respond: {generated.text[:60]}...")
        else:
            # Add delay
            delay = delayer.wait()
            print(f"  ⏳ Waited {delay:.1f}s")

            # Send
            try:
                client.send_message(
                    conversation_id=conv_id,
                    text=generated.text,
                    linkedin_account_id=account_id,
                )
                limiter.record_response(message_id)
                print(f"  ✅ Responded successfully")
                processed += 1
            except Exception as e:
                print(f"  ❌ Failed to send: {e}")

        print()

    print("=" * 60)
    print(f"Processed: {processed} response(s)")
    print(f"Rate limit status: {limiter.get_stats()}")


def cmd_conversations(args):
    """List recent conversations."""
    from src.linkedin.heyreach_client import HeyReachClient

    client = HeyReachClient()

    print("=" * 60)
    print("HeyReach Conversations")
    print("=" * 60)
    print()

    conversations = client.get_conversations(limit=args.limit)

    for conv in conversations:
        lead = conv.get('lead', {})
        name = lead.get('name', lead.get('fullName', 'Unknown'))
        last_msg = conv.get('lastMessage', {})
        text = last_msg.get('text', '')[:50]
        direction = last_msg.get('direction', 'unknown')

        print(f"ID: {conv.get('id')}")
        print(f"  Lead: {name}")
        print(f"  Last: [{direction}] {text}...")
        print()


def main():
    parser = argparse.ArgumentParser(
        description="HeyReach LinkedIn Auto-Responder - LLM-based automated responses",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # serve
    serve_parser = subparsers.add_parser("serve", help="Run the webhook server")
    serve_parser.add_argument("--host", default="0.0.0.0", help="Host to bind to")
    serve_parser.add_argument("--port", type=int, default=8001, help="Port to bind to")
    serve_parser.add_argument("--reload", action="store_true", help="Enable auto-reload")

    # test
    subparsers.add_parser("test", help="Test connectivity")

    # stats
    subparsers.add_parser("stats", help="Show current statistics")

    # approve
    subparsers.add_parser("approve", help="Interactive approval of pending responses")

    # poll
    poll_parser = subparsers.add_parser("poll", help="Poll for new messages (no webhooks)")
    poll_parser.add_argument("--dry-run", action="store_true", help="Don't actually send")

    # conversations
    conv_parser = subparsers.add_parser("conversations", help="List recent conversations")
    conv_parser.add_argument("--limit", type=int, default=20, help="Max conversations to show")

    args = parser.parse_args()

    if args.command == "serve":
        cmd_serve(args)
    elif args.command == "test":
        cmd_test(args)
    elif args.command == "stats":
        cmd_stats(args)
    elif args.command == "approve":
        cmd_approve(args)
    elif args.command == "poll":
        cmd_poll(args)
    elif args.command == "conversations":
        cmd_conversations(args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
