import * as path from "path";
import { readYaml, writeYaml, ensureDir } from "../utils/file-ops.js";
import { withLock } from "../utils/lock.js";

interface Fact {
  fact: string;
  source: string;
  evidence: string | null;
  confidence: number;
  timestamp: string;
}

function sessionDir(projectRoot: string, sessionId: string): string {
  return path.join(projectRoot, ".claude", "state", "blackboard", sessionId);
}

function factsFile(projectRoot: string, sessionId: string): string {
  return path.join(sessionDir(projectRoot, sessionId), "facts.yaml");
}

export async function contributeFact(
  projectRoot: string,
  sessionId: string,
  fact: string,
  source: string,
  evidence?: string,
  confidence: number = 1.0
) {
  const dir = sessionDir(projectRoot, sessionId);
  const file = factsFile(projectRoot, sessionId);

  await withLock(dir, () => {
    const facts: Fact[] = readYaml(file, []);
    facts.push({
      fact,
      source,
      evidence: evidence ?? null,
      confidence,
      timestamp: new Date().toISOString(),
    });
    writeYaml(file, facts);
  });

  return {
    content: [
      {
        type: "text" as const,
        text: `Fact contributed to session "${sessionId}" by ${source}`,
      },
    ],
  };
}

export async function readFacts(projectRoot: string, sessionId: string) {
  const file = factsFile(projectRoot, sessionId);
  const facts: Fact[] = readYaml(file, []);

  return {
    content: [
      {
        type: "text" as const,
        text: JSON.stringify({ session_id: sessionId, facts, count: facts.length }, null, 2),
      },
    ],
  };
}

export async function readFactsSince(
  projectRoot: string,
  sessionId: string,
  since: string
) {
  const file = factsFile(projectRoot, sessionId);
  const allFacts: Fact[] = readYaml(file, []);
  const filtered = allFacts.filter((f) => f.timestamp > since);

  return {
    content: [
      {
        type: "text" as const,
        text: JSON.stringify(
          { session_id: sessionId, since, facts: filtered, count: filtered.length },
          null,
          2
        ),
      },
    ],
  };
}
