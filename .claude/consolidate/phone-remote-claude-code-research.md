# Remote Claude Code from Phone: Deep Research Report

**Date**: 2026-01-22
**Task**: Research enabling Claude Code CLI interaction from mobile phone for "fire and forget" long-running tasks

---

## Executive Summary

The vision is valid and achievable: **run Claude Code from anywhere via phone, receive notifications on completion, and send follow-up commands**. The ecosystem has matured significantly with multiple production-ready solutions ranging from simple SSH+tmux to dedicated mobile clients.

---

## Solution Landscape

### Tier 1: Production-Ready Solutions (Minimal Setup)

#### 1. Happy Coder (Recommended for UX)
**What it is**: Native mobile app (iOS/Android) + CLI tool that wraps Claude Code with end-to-end encryption.

**Key Features**:
- Push notifications on: completion, errors, permission requests, input needed
- Session persistence across device switches
- Signal-level encryption (TweetNaCl)
- QR code pairing (no manual config)

**Installation**:
```bash
npm install -g happy-coder
happy  # Use instead of `claude`
```

**Pros**: Best UX, native push notifications, open source
**Cons**: Requires running `happy` wrapper instead of `claude` directly

**Links**: [happy.engineering](https://happy.engineering/), [App Store](https://apps.apple.com/us/app/happy-codex-claude-code-app/id6748571505), [Google Play](https://play.google.com/store/apps/details?id=com.ex3ndr.happy)

---

#### 2. Claude Code Remote (Best for Messaging Integration)
**What it is**: Hook-based system that enables control via Email, Telegram, Discord, or LINE.

**Key Features**:
- Reply to email/Telegram to send new commands
- Multi-channel notifications (Desktop + Telegram + Email simultaneously)
- Interactive Telegram buttons for common actions
- ID-based whitelist security

**How It Works**:
1. Uses Claude Code's hook system for event triggers
2. Notifications sent via configured channels
3. Commands return via webhook (Telegram/LINE) or IMAP polling (email)
4. PTY or tmux injection for command execution

**Installation**:
```bash
git clone https://github.com/JessyTsui/Claude-Code-Remote
cd Claude-Code-Remote
npm install
npm run setup  # Interactive wizard
```

**Pros**: Multiple channels, email-based (works anywhere), two-way communication
**Cons**: More setup complexity, self-hosted

**Link**: [GitHub - Claude-Code-Remote](https://github.com/JessyTsui/Claude-Code-Remote)

---

### Tier 2: SSH + Terminal Solutions (Maximum Control)

#### 3. SSH + tmux/Mosh (The Classic)
**What it is**: Traditional remote access with persistent sessions.

**The Pattern**:
```bash
# On your dev machine (once)
tmux new-session -s claude

# From phone SSH app
ssh user@your-machine
tmux attach -t claude  # Reconnect to running session
```

**Mobile SSH Apps**:
| Platform | App | tmux Support | Best For |
|----------|-----|--------------|----------|
| iOS | **NeoServer** | Excellent | Power users |
| iOS | Termius | Good | Clean UI |
| iOS | Blink Shell | Excellent | Mosh support |
| Android | **Termux** | Native Linux | Full control |
| Android | JuiceSSH | Good | Simple use |

**Mosh Advantage**:
- UDP-based (survives network switches)
- Handles packet loss gracefully
- Roaming between WiFi/cellular
```bash
mosh user@your-machine -- tmux attach -t claude
```

**Pros**: No additional software, full terminal access, works with any CLI
**Cons**: Typing on phone keyboard, no push notifications

**Links**: [Mosh](https://mosh.org/), [tmux guide](https://dev.to/idoko/persistent-ssh-sessions-with-tmux-25dm)

---

#### 4. Tailscale (Secure Private Network)
**What it is**: WireGuard-based mesh VPN for secure device-to-device access.

**Why It Matters**:
- No port forwarding needed
- No public IP required
- End-to-end encrypted
- SSO authentication (Google, GitHub, etc.)

**Setup**:
1. Install Tailscale on dev machine
2. Install Tailscale app on phone
3. Both join same tailnet
4. SSH/Mosh to `your-machine.tailnet-name.ts.net`

**Pros**: Zero-config networking, works behind NAT, mobile-friendly
**Cons**: Adds dependency (though minimal)

**Links**: [Tailscale](https://tailscale.com/), [Setup Guide](https://fullmetalbrackets.com/blog/comprehensive-guide-tailscale-securely-access-home-network/)

---

### Tier 3: Messaging Bot Integration (Custom Automation)

#### 5. Telegram Bot + n8n (Maximum Flexibility)
**What it is**: Build custom workflow where Telegram commands trigger Claude Code.

**Architecture**:
```
Phone → Telegram Bot → n8n Webhook → SSH/CLI → Claude Code
                                           ↓
                                    Completion Hook
                                           ↓
                                    Telegram Notification
```

**n8n Workflow**:
1. Telegram Trigger node receives command
2. SSH node executes: `cd /project && claude --print "{{message}}"`
3. Claude Code hook sends completion to webhook
4. Telegram node sends result back

**Pros**: Fully customizable, integrates with existing automation, voice messages possible
**Cons**: Most setup complexity, requires n8n instance

**Links**: [n8n Telegram Integration](https://n8n.io/integrations/telegram/), [Telegram Trigger Docs](https://docs.n8n.io/integrations/builtin/trigger-nodes/n8n-nodes-base.telegramtrigger/)

---

#### 6. GitHub Integration (Issue-Driven)
**What it is**: Tag @claude in GitHub issues to trigger work.

**How It Works**:
1. Open GitHub mobile app
2. Create issue or comment mentioning @claude
3. GitHub webhook triggers Claude Code workflow
4. Results posted back as comments

**Pros**: Already integrated with your workflow, no new tools
**Cons**: GitHub-centric, slower feedback loop

**Link**: [Claude GitHub Integration](https://support.claude.com/en/articles/10167454-using-the-github-integration)

---

## Comparison Matrix

| Solution | Setup Time | Push Notify | Two-Way | Encryption | Offline Resume |
|----------|-----------|-------------|---------|------------|----------------|
| Happy Coder | 5 min | ✅ Native | ✅ | ✅ E2E | ✅ |
| Claude Code Remote | 30 min | ✅ Multi-ch | ✅ Email/TG | ⚠️ Transport | ✅ |
| SSH + tmux | 10 min | ❌ Manual | ✅ | ✅ SSH | ✅ |
| Tailscale + SSH | 20 min | ❌ Manual | ✅ | ✅ WireGuard | ✅ |
| Telegram + n8n | 60 min | ✅ | ✅ | ⚠️ Transport | ✅ |
| GitHub @claude | 15 min | ✅ GH notify | ✅ | ✅ | ✅ |

---

## Recommended Implementation Paths

### Path A: Quick Start (Happy Coder)
**Best for**: Immediate use, clean UX, push notifications

```bash
# Install
npm install -g happy-coder

# Start session
happy

# Pair phone via QR code in app
# Work happens, notifications arrive on phone
```

**Integration with /run**:
- No changes needed to /run command
- Happy Coder wraps the CLI transparently
- Push notifications on each gradient evaluation milestone

---

### Path B: Messaging-First (Claude Code Remote + Telegram)
**Best for**: Existing Telegram usage, team visibility, email fallback

```bash
# Setup
git clone https://github.com/JessyTsui/Claude-Code-Remote
cd Claude-Code-Remote
npm install
npm run setup

# Configure Telegram bot token and chat ID
# Run /run SS-19 in tmux
# Receive completion notification in Telegram
# Reply with follow-up commands
```

**Integration with /run**:
- Claude Code hooks already support notification injection
- Add custom hook to post Linear milestone comments to Telegram
- Two-way: reply to Telegram → inject into running session

---

### Path C: Infrastructure-Grade (Tailscale + Mosh + tmux)
**Best for**: Maximum control, multiple machines, power users

```bash
# One-time setup
# 1. Install Tailscale on dev machine + phone
# 2. Install mosh on dev machine
# 3. Create persistent tmux session

# From phone (Blink Shell / Termius)
mosh 100.x.x.x -- tmux attach -t claude

# Session survives network switches
# Full terminal access
# No additional abstraction layers
```

**Integration with /run**:
- Run `/run SS-19` in tmux
- Detach (Ctrl+B, D)
- Reconnect from phone anytime
- See full output, send commands

---

### Path D: Workflow Automation (n8n + Telegram)
**Best for**: Custom automation, voice commands, team workflows

**n8n Workflow Design**:
```
1. Telegram Trigger → filters for /run commands
2. Extract issue ID or task from message
3. SSH Execute: `cd ~/dev/ss-automation && tmux send-keys -t claude "/run {{task}}" Enter`
4. Set Watch on completion hook output
5. When complete → Telegram Send: "Task done: {{summary}}"
```

**Voice Command Flow**:
```
Phone → Telegram voice message → n8n Speech-to-Text → Command injection
```

---

## Security Considerations

### Transport Security
| Method | Encryption | Auth |
|--------|------------|------|
| SSH | ✅ Strong | Keys or password |
| Mosh | ✅ AES-128-OCB | Via SSH |
| Tailscale | ✅ WireGuard | SSO + device keys |
| Happy Coder | ✅ TweetNaCl E2E | QR pairing |
| Telegram | ⚠️ TLS only | Bot token + user ID |

### Recommendations
1. **Always use key-based SSH auth** (no passwords)
2. **Tailscale adds zero-trust layer** even on home network
3. **Whitelist senders** in Claude Code Remote
4. **Use app-specific passwords** for email integrations
5. **Don't expose raw ports** to internet; use VPN or tunneling

---

## Integration with Your Agent Kernel

### Current Linear → GitHub → Claude Pipeline
Your existing automation:
```
Linear (idea) → Pipedream → GitHub Issue → Claude (PRD) → Human Review → Claude (Implementation)
```

### Enhanced Mobile-Triggered Flow
```
Phone (Telegram/Happy) → "/run SS-19" → Claude Code
       ↓
Linear: "In Progress"
       ↓
Claude executes with gradient loop
       ↓
Milestone → Telegram notification
       ↓
Completion → Linear: "Done" + Telegram summary
       ↓
User reviews on phone
       ↓
Reply to continue or close
```

### Hook Integration Points
Modify `.claude/settings.json` or use Claude Code Remote hooks:

```json
{
  "hooks": {
    "post_execution": [
      "telegram-notify.sh",
      "linear-update.sh"
    ]
  }
}
```

---

## Recommended Next Steps

1. **Immediate (Today)**: Install Happy Coder for instant mobile access
   ```bash
   npm install -g happy-coder
   ```

2. **Short-term (This Week)**: Set up Tailscale for secure access from anywhere
   - Install on dev machine
   - Install on phone
   - Test SSH/Mosh from coffee shop

3. **Medium-term (This Month)**: Evaluate Claude Code Remote for Telegram integration
   - Aligns with Linear notification pattern
   - Enables voice-to-command workflow

4. **Long-term**: Build custom n8n workflow for full automation
   - Telegram → Linear → Claude → Telegram loop
   - Voice commands for hands-free operation

---

## Sources

- [Elliot Bonneville: SSH From Your Phone With tmux](https://elliotbonneville.com/phone-to-mac-persistent-terminal/)
- [Happy Coder Mobile Client](https://happy.engineering/)
- [Claude Code Remote GitHub](https://github.com/JessyTsui/Claude-Code-Remote)
- [Mosh: Mobile Shell](https://mosh.org/)
- [Sealos: Claude Code on Phone Guide](https://sealos.io/blog/claude-code-on-phone)
- [Harper Reed: Claude Code is Better on Your Phone](https://harper.blog/2026/01/05/claude-code-is-better-on-your-phone/)
- [Tailscale Documentation](https://tailscale.com/kb)
- [n8n Telegram Integration](https://n8n.io/integrations/telegram/)
- [NeoServer iOS SSH Client](https://www.playshare.cc/en/doc/best-ios-tmux-ssh-client-neoserver-for-claude-code.html)
