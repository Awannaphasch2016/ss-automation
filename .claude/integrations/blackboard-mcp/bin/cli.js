#!/usr/bin/env node
/**
 * CLI entry point for blackboard-mcp
 *
 * Usage:
 *   npx @blackboard/mcp          # Run MCP server (default)
 *   npx @blackboard/mcp --help   # Show help
 *   npx @blackboard/mcp --info   # Show session info
 */

import { spawn } from 'child_process';
import { existsSync } from 'fs';
import { join, dirname } from 'path';
import { fileURLToPath } from 'url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);
const PACKAGE_ROOT = join(__dirname, '..');

function showHelp() {
  console.log(`
Blackboard MCP Server v1.0.0

Usage:
  npx @blackboard/mcp [options]

Options:
  --help    Show this help message
  --info    Show blackboard session information
  --version Show version number

Environment Variables:
  BLACKBOARD_STATE_DIR    Directory for blackboard state files
                          (default: .claude/state/blackboard)

MCP Configuration (.mcp.json):
  {
    "mcpServers": {
      "blackboard": {
        "command": "npx",
        "args": ["-y", "@blackboard/mcp@latest"]
      }
    }
  }

Tools provided:
  - contribute_fact    Add fact to session
  - read_facts         Read all facts
  - read_facts_since   Read facts after timestamp
  - try_claim          Atomically claim work item
  - is_claimed         Check if claimed
  - list_claims        List all claims
  - session_summary    Get session stats
  - list_sessions      List all sessions

For more information, visit: https://github.com/anthropics/blackboard-mcp
`);
}

function showVersion() {
  console.log('1.0.0');
}

function runServer() {
  const serverPath = join(PACKAGE_ROOT, 'build', 'index.js');

  if (!existsSync(serverPath)) {
    console.error('[ERROR] Server not built. Run "npm run build" first.');
    process.exit(1);
  }

  // Spawn the server, inheriting stdio for MCP communication
  const child = spawn('node', [serverPath], {
    stdio: 'inherit',
    env: process.env
  });

  child.on('error', (err) => {
    console.error('[ERROR] Failed to start server:', err.message);
    process.exit(1);
  });

  child.on('exit', (code) => {
    process.exit(code || 0);
  });
}

// Parse arguments
const args = process.argv.slice(2);

if (args.includes('--help') || args.includes('-h')) {
  showHelp();
} else if (args.includes('--version') || args.includes('-v')) {
  showVersion();
} else {
  runServer();
}
