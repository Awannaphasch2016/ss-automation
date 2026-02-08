#!/bin/bash
# Start Cloudflare Tunnels for LinkedIn automation endpoints
#
# Port 8000: Posting API + APScheduler
# Port 8100: Webhook handler + approval queue
#
# Usage: bash scripts/tunnel.sh

set -euo pipefail

echo "Starting Cloudflare Tunnels..."
echo "================================"
echo "Port 8000 — Posting + Main API"
echo "Port 8100 — Webhook Handler + Approvals"
echo "================================"
echo ""
echo "Tunnel URLs will appear below. Share them + your TUNNEL_API_KEY with testers."
echo "Press Ctrl+C to stop both tunnels."
echo ""

cloudflared tunnel --url http://localhost:8000 &
PID1=$!

cloudflared tunnel --url http://localhost:8100 &
PID2=$!

# Trap Ctrl+C to kill both
trap 'kill $PID1 $PID2 2>/dev/null; exit 0' INT TERM

wait
