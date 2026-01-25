/**
 * Principle Loader for Cognitive Prompt Injection
 *
 * Loads principles from .claude/principles/ and CLAUDE.md for injection into agent prompts.
 *
 * @module principle-loader
 * @see SS-52: Phase A - Implement Prompt Injection Pattern
 */

import { readFile } from 'fs/promises';
import { join, dirname } from 'path';
import { fileURLToPath } from 'url';
import { existsSync } from 'fs';

const __dirname = dirname(fileURLToPath(import.meta.url));
const CLAUDE_DIR = join(__dirname, '..');
const PRINCIPLES_DIR = join(CLAUDE_DIR, 'principles');

/**
 * Principle cluster mappings
 * Maps cluster names to their file paths and principle numbers
 */
export const PRINCIPLE_CLUSTERS = {
  core: {
    file: null, // Core principles are in CLAUDE.md
    principles: [1, 2, 18, 20, 23, 25, 26, 27, 28, 29, 30, 31, 32]
  },
  deployment: {
    file: 'deployment-principles.md',
    principles: [6, 11, 15, 19, 21]
  },
  testing: {
    file: 'testing-principles.md',
    principles: [10, 19]
  },
  data: {
    file: 'data-principles.md',
    principles: [3, 5, 14, 16]
  },
  configuration: {
    file: 'configuration-principles.md',
    principles: [13, 24]
  },
  integration: {
    file: 'integration-principles.md',
    principles: [4, 7, 8, 22, 31]
  },
  meta: {
    file: 'meta-principles.md',
    principles: [9, 12, 17]
  }
};

/**
 * Principle name to number mapping
 * Allows loading principles by semantic name
 */
export const PRINCIPLE_NAMES = {
  // Core (Tier-0)
  'defensive-programming': { number: 1, cluster: 'core' },
  'progressive-evidence': { number: 2, cluster: 'core' },
  'logging-discipline': { number: 18, cluster: 'core' },
  'execution-boundary': { number: 20, cluster: 'core' },
  'configuration-variation': { number: 23, cluster: 'core' },
  'universal-property-verification': { number: 25, cluster: 'core' },
  'thinking-tuple': { number: 26, cluster: 'core' },
  'commands-as-modes': { number: 27, cluster: 'core' },
  'dslp-framework': { number: 28, cluster: 'core' },
  'unified-ontology': { number: 29, cluster: 'core' },
  'semantic-inheritance': { number: 30, cluster: 'core' },
  'execution-modes': { number: 31, cluster: 'core' },
  'cognitive-architecture': { number: 32, cluster: 'core' },

  // Integration
  'type-system-integration': { number: 4, cluster: 'integration' },
  'loud-mock-pattern': { number: 7, cluster: 'integration' },
  'error-handling-duality': { number: 8, cluster: 'integration' },
  'llm-observability': { number: 22, cluster: 'integration' },
  'platform-integration': { number: 31, cluster: 'integration' },

  // Testing
  'testing-anti-patterns': { number: 10, cluster: 'testing' },
  'cross-boundary-testing': { number: 19, cluster: 'testing' },

  // Configuration
  'secret-management': { number: 13, cluster: 'configuration' },
  'external-service-credentials': { number: 24, cluster: 'configuration' },

  // Data
  'database-first': { number: 3, cluster: 'data' },
  'database-migrations': { number: 5, cluster: 'data' },
  'database-naming': { number: 14, cluster: 'data' },
  'timezone-discipline': { number: 16, cluster: 'data' },

  // Deployment
  'deployment-monitoring': { number: 6, cluster: 'deployment' },
  'artifact-promotion': { number: 11, cluster: 'deployment' },
  'infrastructure-app-contract': { number: 15, cluster: 'deployment' },
  'deployment-blocker': { number: 21, cluster: 'deployment' },

  // Meta
  'feedback-loop-awareness': { number: 9, cluster: 'meta' },
  'owl-relationship-analysis': { number: 12, cluster: 'meta' },
  'shared-virtual-environment': { number: 17, cluster: 'meta' }
};

/**
 * Extract a specific principle section from a cluster file
 *
 * @param {string} content - Full file content
 * @param {number} principleNumber - The principle number to extract
 * @returns {string|null} Extracted principle content
 */
function extractPrincipleSection(content, principleNumber) {
  // Match ## Principle #N: Title pattern
  const regex = new RegExp(
    `## Principle #${principleNumber}[^#]*?(?=## Principle #|## Quick Checklist|---\\s*$|$)`,
    's'
  );
  const match = content.match(regex);
  return match ? match[0].trim() : null;
}

/**
 * Extract a Tier-0 principle from CLAUDE.md
 *
 * @param {number} principleNumber - The principle number
 * @returns {Promise<string|null>} The principle content
 */
async function extractCorePrinciple(principleNumber) {
  const claudeMdPath = join(CLAUDE_DIR, 'CLAUDE.md');

  if (!existsSync(claudeMdPath)) {
    console.warn(`CLAUDE.md not found at ${claudeMdPath}`);
    return null;
  }

  const content = await readFile(claudeMdPath, 'utf-8');

  // Core principles in CLAUDE.md use ### {number}. Title format
  const regex = new RegExp(
    `### ${principleNumber}\\. [^#]*?(?=### \\d+\\.|## Principle Routing|---\\s*$|$)`,
    's'
  );
  const match = content.match(regex);
  return match ? match[0].trim() : null;
}

/**
 * Load a principle cluster file
 *
 * @param {string} clusterName - Name of the cluster
 * @returns {Promise<string|null>} Full cluster content
 */
export async function loadPrincipleCluster(clusterName) {
  const cluster = PRINCIPLE_CLUSTERS[clusterName];
  if (!cluster) {
    console.warn(`Unknown principle cluster: ${clusterName}`);
    return null;
  }

  if (!cluster.file) {
    // Core principles are in CLAUDE.md, return summary
    return `[Core Tier-0 principles - see CLAUDE.md for full content]`;
  }

  const filePath = join(PRINCIPLES_DIR, cluster.file);

  if (!existsSync(filePath)) {
    console.warn(`Principle cluster file not found: ${filePath}`);
    return null;
  }

  return readFile(filePath, 'utf-8');
}

/**
 * Load principles by name or number
 *
 * @param {(string|number)[]} principles - Array of principle names or numbers
 * @returns {Promise<string>} Combined principles content
 */
export async function loadPrinciples(principles) {
  const loaded = [];

  for (const p of principles) {
    let principleNumber;
    let cluster;

    if (typeof p === 'string') {
      const named = PRINCIPLE_NAMES[p];
      if (!named) {
        console.warn(`Unknown principle name: ${p}`);
        continue;
      }
      principleNumber = named.number;
      cluster = named.cluster;
    } else {
      principleNumber = p;
      // Find cluster for this number
      cluster = Object.entries(PRINCIPLE_CLUSTERS)
        .find(([, c]) => c.principles.includes(principleNumber))?.[0] || 'core';
    }

    let content;

    if (cluster === 'core') {
      content = await extractCorePrinciple(principleNumber);
    } else {
      const clusterContent = await loadPrincipleCluster(cluster);
      if (clusterContent) {
        content = extractPrincipleSection(clusterContent, principleNumber);
      }
    }

    if (content) {
      loaded.push(content);
    }
  }

  return loaded.join('\n\n---\n\n');
}

/**
 * Get a compact summary of principles (for token efficiency)
 *
 * @param {(string|number)[]} principles - Principles to summarize
 * @returns {string} Compact principle summary
 */
export function getPrincipleSummary(principles) {
  const summaries = {
    1: 'Defensive Programming: Fail fast, no silent failures',
    2: 'Progressive Evidence: Verify weak→strong (L1-L4)',
    18: 'Logging Discipline: Log for narrative reconstruction',
    20: 'Execution Boundary: Reading code ≠ verifying it works',
    23: 'Configuration Variation: Choose config by what varies',
    25: 'Universal Property Verification: Verify ALL units for ∀ claims',
    26: 'Thinking Tuple: (Constraints, Invariant, Principles, Strategy, Check)',
    4: 'Type System Integration: Research types before integrating',
    7: 'Loud Mock Pattern: Centralize and log all mocks',
    8: 'Error Handling Duality: Utilities raise, pipelines collect',
    10: 'Testing Anti-Patterns: Avoid testing implementation details',
    13: 'Secret Management: Never hardcode, use secret managers',
    19: 'Cross-Boundary Testing: Test at integration points'
  };

  return principles
    .map(p => {
      const num = typeof p === 'string' ? PRINCIPLE_NAMES[p]?.number : p;
      return summaries[num] || `Principle #${num}`;
    })
    .map(s => `- ${s}`)
    .join('\n');
}

// CLI support
if (process.argv[1] && process.argv[1].endsWith('principle-loader.mjs')) {
  const args = process.argv.slice(2);

  if (args.length === 0) {
    console.log(`Usage: node principle-loader.mjs <principle-name|number> [...]

Available principle names:
${Object.keys(PRINCIPLE_NAMES).map(n => `  - ${n}`).join('\n')}

Available clusters:
${Object.keys(PRINCIPLE_CLUSTERS).map(c => `  - ${c}`).join('\n')}

Examples:
  node principle-loader.mjs defensive-programming error-handling-duality
  node principle-loader.mjs 1 2 8
  node principle-loader.mjs --cluster integration
`);
    process.exit(0);
  }

  if (args[0] === '--cluster') {
    const content = await loadPrincipleCluster(args[1]);
    console.log(content || 'Cluster not found');
  } else {
    const principles = args.map(a => isNaN(a) ? a : parseInt(a));
    const content = await loadPrinciples(principles);
    console.log(content);
  }
}
