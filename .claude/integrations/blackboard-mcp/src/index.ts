import { Server } from "@modelcontextprotocol/sdk/server/index.js";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import {
  CallToolRequestSchema,
  ListToolsRequestSchema,
} from "@modelcontextprotocol/sdk/types.js";

import { contributeFact, readFacts, readFactsSince } from "./tools/facts.js";
import { tryClaim, isClaimed, listClaims } from "./tools/claims.js";
import { sessionSummary, listSessions } from "./tools/sessions.js";

const PROJECT_ROOT = process.env.BLACKBOARD_PROJECT_ROOT || process.cwd();

const server = new Server(
  { name: "blackboard-mcp", version: "1.0.0" },
  { capabilities: { tools: {} } }
);

server.setRequestHandler(ListToolsRequestSchema, async () => ({
  tools: [
    {
      name: "contribute_fact",
      description:
        "Add a fact to a blackboard session. Facts are shared between agents for coordination.",
      inputSchema: {
        type: "object",
        properties: {
          session_id: { type: "string", description: "Run/session ID" },
          fact: { type: "string", description: "The fact content" },
          source: { type: "string", description: "Agent ID that discovered this fact" },
          evidence: { type: "string", description: "Optional evidence reference (file, URL)" },
          confidence: { type: "number", description: "Confidence 0.0-1.0 (default 1.0)" },
        },
        required: ["session_id", "fact", "source"],
      },
    },
    {
      name: "read_facts",
      description: "Read all facts for a blackboard session.",
      inputSchema: {
        type: "object",
        properties: {
          session_id: { type: "string", description: "Run/session ID" },
        },
        required: ["session_id"],
      },
    },
    {
      name: "read_facts_since",
      description: "Read facts contributed after a given ISO timestamp.",
      inputSchema: {
        type: "object",
        properties: {
          session_id: { type: "string", description: "Run/session ID" },
          since: { type: "string", description: "ISO timestamp cutoff" },
        },
        required: ["session_id", "since"],
      },
    },
    {
      name: "try_claim",
      description:
        "Atomically claim a work item. Returns {claimed: true} if successful, {claimed: false} if already taken. Prevents duplicate work.",
      inputSchema: {
        type: "object",
        properties: {
          session_id: { type: "string", description: "Run/session ID" },
          agent_id: { type: "string", description: "Agent claiming the work" },
          work_item: { type: "string", description: "Work item identifier" },
        },
        required: ["session_id", "agent_id", "work_item"],
      },
    },
    {
      name: "is_claimed",
      description: "Check if a work item is already claimed.",
      inputSchema: {
        type: "object",
        properties: {
          session_id: { type: "string", description: "Run/session ID" },
          work_item: { type: "string", description: "Work item to check" },
        },
        required: ["session_id", "work_item"],
      },
    },
    {
      name: "list_claims",
      description: "List all work claims in a session.",
      inputSchema: {
        type: "object",
        properties: {
          session_id: { type: "string", description: "Run/session ID" },
        },
        required: ["session_id"],
      },
    },
    {
      name: "session_summary",
      description: "Get summary stats for a blackboard session (fact count, claim count, agents).",
      inputSchema: {
        type: "object",
        properties: {
          session_id: { type: "string", description: "Run/session ID" },
        },
        required: ["session_id"],
      },
    },
    {
      name: "list_sessions",
      description: "List all blackboard sessions.",
      inputSchema: {
        type: "object",
        properties: {},
      },
    },
  ],
}));

server.setRequestHandler(CallToolRequestSchema, async (request) => {
  const { name, arguments: args } = request.params;

  if (!args) {
    return {
      content: [{ type: "text", text: "Error: Missing arguments" }],
      isError: true,
    };
  }

  try {
    switch (name) {
      case "contribute_fact":
        return await contributeFact(
          PROJECT_ROOT,
          args.session_id as string,
          args.fact as string,
          args.source as string,
          args.evidence as string | undefined,
          (args.confidence as number) ?? 1.0
        );
      case "read_facts":
        return await readFacts(PROJECT_ROOT, args.session_id as string);
      case "read_facts_since":
        return await readFactsSince(
          PROJECT_ROOT,
          args.session_id as string,
          args.since as string
        );
      case "try_claim":
        return await tryClaim(
          PROJECT_ROOT,
          args.session_id as string,
          args.agent_id as string,
          args.work_item as string
        );
      case "is_claimed":
        return await isClaimed(
          PROJECT_ROOT,
          args.session_id as string,
          args.work_item as string
        );
      case "list_claims":
        return await listClaims(PROJECT_ROOT, args.session_id as string);
      case "session_summary":
        return await sessionSummary(PROJECT_ROOT, args.session_id as string);
      case "list_sessions":
        return await listSessions(PROJECT_ROOT);
      default:
        throw new Error(`Unknown tool: ${name}`);
    }
  } catch (error: any) {
    return {
      content: [{ type: "text", text: `Error: ${error.message}` }],
      isError: true,
    };
  }
});

async function main() {
  const transport = new StdioServerTransport();
  await server.connect(transport);
  console.error("Blackboard MCP server v1.0.0 running on stdio");
  console.error("  Tools: 8 (facts: 3, claims: 3, sessions: 2)");
}

main().catch((error) => {
  console.error("Fatal error:", error);
  process.exit(1);
});
