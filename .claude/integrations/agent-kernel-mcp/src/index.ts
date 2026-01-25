import { Server } from "@modelcontextprotocol/sdk/server/index.js";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import {
  CallToolRequestSchema,
  ListToolsRequestSchema,
} from "@modelcontextprotocol/sdk/types.js";
import * as path from "path";
import { fileURLToPath } from "url";

// Tool implementations
import { getPrinciple, listPrinciples, searchPrinciples } from "./tools/principles.js";
import { getCommand, listCommands } from "./tools/commands.js";
import { loadSkill } from "./tools/skills.js";
import { getDslpPattern, listDslpDomains } from "./tools/dslp.js";
import { getAgent } from "./tools/agents.js";
import { getClaudeMd } from "./tools/claude-md.js";

// Get __dirname equivalent in ES modules
const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

// Path to project root (4 levels up from build/index.js)
// build/index.js -> build -> agent-kernel-mcp -> integrations -> .claude -> project root
const CLAUDE_DIR = path.resolve(__dirname, "../../../..");

const server = new Server(
  {
    name: "agent-kernel-mcp",
    version: "1.0.0",
  },
  {
    capabilities: {
      tools: {},
    },
  }
);

// Register tools
server.setRequestHandler(ListToolsRequestSchema, async () => {
  return {
    tools: [
      {
        name: "get_principle",
        description: "Get principle content by name from .claude/principles/",
        inputSchema: {
          type: "object",
          properties: {
            name: {
              type: "string",
              description: "Principle name (e.g., 'defensive-programming')",
            },
          },
          required: ["name"],
        },
      },
      {
        name: "list_principles",
        description: "List all available principles",
        inputSchema: {
          type: "object",
          properties: {
            tier: {
              type: "number",
              description: "Optional: filter by tier (0-3)",
            },
          },
        },
      },
      {
        name: "get_command",
        description: "Get command instructions from .claude/commands/",
        inputSchema: {
          type: "object",
          properties: {
            name: {
              type: "string",
              description: "Command name (e.g., 'explore', 'run')",
            },
          },
          required: ["name"],
        },
      },
      {
        name: "list_commands",
        description: "List available commands",
        inputSchema: {
          type: "object",
          properties: {
            category: {
              type: "string",
              description: "Filter: primitive, process, alias, all",
              enum: ["primitive", "process", "alias", "all"],
            },
          },
        },
      },
      {
        name: "load_skill",
        description: "Load skill checklist from .claude/skills/",
        inputSchema: {
          type: "object",
          properties: {
            skill_name: {
              type: "string",
              description: "Skill name (e.g., 'code-review')",
            },
          },
          required: ["skill_name"],
        },
      },
      {
        name: "get_dslp_pattern",
        description: "Get DSLP pattern definition from .claude/domain_packs/",
        inputSchema: {
          type: "object",
          properties: {
            domain: {
              type: "string",
              description: "Domain name (e.g., 'web_motion')",
            },
            pattern_name: {
              type: "string",
              description: "Pattern name (e.g., 'scroll_reveal')",
            },
          },
          required: ["domain", "pattern_name"],
        },
      },
      {
        name: "list_dslp_domains",
        description: "List available DSLP domains",
        inputSchema: {
          type: "object",
          properties: {},
        },
      },
      {
        name: "get_claude_md",
        description: "Get complete CLAUDE.md content",
        inputSchema: {
          type: "object",
          properties: {},
        },
      },
      {
        name: "search_principles",
        description: "Search principles by keyword",
        inputSchema: {
          type: "object",
          properties: {
            keyword: {
              type: "string",
              description: "Keyword to search for",
            },
          },
          required: ["keyword"],
        },
      },
      {
        name: "get_agent",
        description: "Get agent definition from .claude/agents/",
        inputSchema: {
          type: "object",
          properties: {
            agent_name: {
              type: "string",
              description: "Agent name (e.g., 'explorer', 'verifier')",
            },
          },
          required: ["agent_name"],
        },
      },
    ],
  };
});

// Handle tool calls
server.setRequestHandler(CallToolRequestSchema, async (request) => {
  const { name, arguments: args } = request.params;

  if (!args) {
    return {
      content: [
        {
          type: "text",
          text: "Error: Missing arguments for tool call",
        },
      ],
      isError: true,
    };
  }

  try {
    switch (name) {
      case "get_principle":
        return await getPrinciple(CLAUDE_DIR, args.name as string);
      case "list_principles":
        return await listPrinciples(CLAUDE_DIR, args.tier as number | undefined);
      case "get_command":
        return await getCommand(CLAUDE_DIR, args.name as string);
      case "list_commands":
        return await listCommands(CLAUDE_DIR, args.category as string | undefined);
      case "load_skill":
        return await loadSkill(CLAUDE_DIR, args.skill_name as string);
      case "get_dslp_pattern":
        return await getDslpPattern(
          CLAUDE_DIR,
          args.domain as string,
          args.pattern_name as string
        );
      case "list_dslp_domains":
        return await listDslpDomains(CLAUDE_DIR);
      case "get_claude_md":
        return await getClaudeMd(CLAUDE_DIR);
      case "search_principles":
        return await searchPrinciples(CLAUDE_DIR, args.keyword as string);
      case "get_agent":
        return await getAgent(CLAUDE_DIR, args.agent_name as string);
      default:
        throw new Error(`Unknown tool: ${name}`);
    }
  } catch (error: any) {
    return {
      content: [
        {
          type: "text",
          text: `Error: ${error.message}`,
        },
      ],
      isError: true,
    };
  }
});

// Start server
async function main() {
  const transport = new StdioServerTransport();
  await server.connect(transport);
  console.error("Agent Kernel MCP server running on stdio");
}

main().catch((error) => {
  console.error("Fatal error:", error);
  process.exit(1);
});
