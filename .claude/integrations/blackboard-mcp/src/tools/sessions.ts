import * as fs from "fs";
import * as path from "path";
import { readYaml } from "../utils/file-ops.js";

interface Fact {
  source: string;
}

interface Claim {
  agent_id: string;
}

function blackboardDir(projectRoot: string): string {
  return path.join(projectRoot, ".claude", "state", "blackboard");
}

export async function sessionSummary(projectRoot: string, sessionId: string) {
  const dir = path.join(blackboardDir(projectRoot), sessionId);
  const factsFile = path.join(dir, "facts.yaml");
  const claimsFile = path.join(dir, "claims.yaml");

  const facts: Fact[] = readYaml(factsFile, []);
  const claims: Claim[] = readYaml(claimsFile, []);

  const agents = new Set<string>();
  for (const f of facts) agents.add(f.source);
  for (const c of claims) agents.add(c.agent_id);

  return {
    content: [
      {
        type: "text" as const,
        text: JSON.stringify(
          {
            session_id: sessionId,
            facts_count: facts.length,
            claims_count: claims.length,
            agents: [...agents].sort(),
          },
          null,
          2
        ),
      },
    ],
  };
}

export async function listSessions(projectRoot: string) {
  const dir = blackboardDir(projectRoot);
  let sessions: string[] = [];

  if (fs.existsSync(dir)) {
    sessions = fs
      .readdirSync(dir, { withFileTypes: true })
      .filter((d) => d.isDirectory())
      .map((d) => d.name);
  }

  return {
    content: [
      {
        type: "text" as const,
        text: JSON.stringify({ sessions, count: sessions.length }, null, 2),
      },
    ],
  };
}
