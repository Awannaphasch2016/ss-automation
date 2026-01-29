import * as path from "path";
import { readYaml, writeYaml } from "../utils/file-ops.js";
import { withLock } from "../utils/lock.js";

interface Claim {
  agent_id: string;
  work_item: string;
  claimed_at: string;
}

function sessionDir(projectRoot: string, sessionId: string): string {
  return path.join(projectRoot, ".claude", "state", "blackboard", sessionId);
}

function claimsFile(projectRoot: string, sessionId: string): string {
  return path.join(sessionDir(projectRoot, sessionId), "claims.yaml");
}

export async function tryClaim(
  projectRoot: string,
  sessionId: string,
  agentId: string,
  workItem: string
) {
  const dir = sessionDir(projectRoot, sessionId);
  const file = claimsFile(projectRoot, sessionId);

  const claimed = await withLock(dir, () => {
    const claims: Claim[] = readYaml(file, []);
    if (claims.some((c) => c.work_item === workItem)) {
      return false;
    }
    claims.push({
      agent_id: agentId,
      work_item: workItem,
      claimed_at: new Date().toISOString(),
    });
    writeYaml(file, claims);
    return true;
  });

  return {
    content: [
      {
        type: "text" as const,
        text: JSON.stringify({ claimed, work_item: workItem, agent_id: agentId }),
      },
    ],
  };
}

export async function isClaimed(
  projectRoot: string,
  sessionId: string,
  workItem: string
) {
  const file = claimsFile(projectRoot, sessionId);
  const claims: Claim[] = readYaml(file, []);
  const claim = claims.find((c) => c.work_item === workItem);

  return {
    content: [
      {
        type: "text" as const,
        text: JSON.stringify({
          is_claimed: !!claim,
          work_item: workItem,
          claimed_by: claim?.agent_id ?? null,
        }),
      },
    ],
  };
}

export async function listClaims(projectRoot: string, sessionId: string) {
  const file = claimsFile(projectRoot, sessionId);
  const claims: Claim[] = readYaml(file, []);

  return {
    content: [
      {
        type: "text" as const,
        text: JSON.stringify({ session_id: sessionId, claims, count: claims.length }, null, 2),
      },
    ],
  };
}
