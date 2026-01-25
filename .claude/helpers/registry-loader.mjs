/**
 * Registry Loader for Agent Kernel Integration
 *
 * Provides O(1) agent lookup using the centralized registry.yaml file.
 * Replaces the static AGENT_PROFILES object with dynamic registry loading.
 *
 * @module registry-loader
 * @see SS-53: Phase B - Create Agent Registry File
 */

import { readFile } from 'fs/promises';
import { join, dirname } from 'path';
import { fileURLToPath } from 'url';
import { existsSync } from 'fs';

const __dirname = dirname(fileURLToPath(import.meta.url));
const CLAUDE_DIR = join(__dirname, '..');
const REGISTRY_PATH = join(CLAUDE_DIR, 'agents', 'registry.yaml');

/**
 * Cached registry data
 * @type {Object|null}
 */
let registryCache = null;

/**
 * Parse simple YAML (handles our registry format)
 * Note: This is a lightweight parser for our specific YAML structure.
 * For production, consider using js-yaml.
 *
 * @param {string} content - YAML content
 * @returns {Object} Parsed object
 */
function parseYaml(content) {
  const lines = content.split('\n');
  const result = { agents: {}, metadata: {} };
  let currentSection = null;
  let currentAgent = null;
  let currentArray = null;
  let indent = 0;

  for (let i = 0; i < lines.length; i++) {
    const line = lines[i];
    const trimmed = line.trim();

    // Skip comments and empty lines
    if (!trimmed || trimmed.startsWith('#')) continue;

    // Count leading spaces
    const lineIndent = line.length - line.trimStart().length;

    // Top-level keys
    if (lineIndent === 0 && trimmed.endsWith(':')) {
      const key = trimmed.slice(0, -1);
      if (key === 'agents') {
        currentSection = 'agents';
      } else if (key === 'metadata') {
        currentSection = 'metadata';
      } else if (key === 'version' || key === 'schema_version') {
        // Handle inline values
        const match = line.match(/^(\w+):\s*"?([^"]+)"?$/);
        if (match) result[match[1]] = match[2];
      }
      currentAgent = null;
      currentArray = null;
      continue;
    }

    // Agent names (2-space indent under agents)
    if (currentSection === 'agents' && lineIndent === 2 && trimmed.endsWith(':')) {
      currentAgent = trimmed.slice(0, -1);
      result.agents[currentAgent] = {};
      currentArray = null;
      continue;
    }

    // Agent properties (4-space indent)
    if (currentSection === 'agents' && currentAgent && lineIndent === 4) {
      // Handle key: value
      const match = trimmed.match(/^(\w+):\s*(.*)$/);
      if (match) {
        const [, key, value] = match;

        if (value === '' || value === '[]') {
          // Start of array or empty array
          currentArray = key;
          result.agents[currentAgent][key] = [];
        } else if (value.startsWith('"') || value.startsWith("'")) {
          // Quoted string
          result.agents[currentAgent][key] = value.slice(1, -1);
          currentArray = null;
        } else if (value === 'true' || value === 'false') {
          // Boolean
          result.agents[currentAgent][key] = value === 'true';
          currentArray = null;
        } else if (!isNaN(value) && value !== '') {
          // Number
          result.agents[currentAgent][key] = parseFloat(value);
          currentArray = null;
        } else if (value) {
          // Plain string
          result.agents[currentAgent][key] = value;
          currentArray = null;
        }
      }
      continue;
    }

    // Array items (6-space indent with -)
    if (currentSection === 'agents' && currentAgent && currentArray && lineIndent === 6) {
      if (trimmed.startsWith('- ')) {
        const item = trimmed.slice(2);
        result.agents[currentAgent][currentArray].push(item);
      }
      continue;
    }

    // Nested object under agent (tuple_binding)
    if (currentSection === 'agents' && currentAgent && lineIndent === 6 && !trimmed.startsWith('-')) {
      const match = trimmed.match(/^(\w+):\s*(.+)$/);
      if (match) {
        const [, key, value] = match;
        // Find parent key by looking at previous lines
        const parentLine = lines.slice(0, i).reverse().find(l =>
          l.trimStart().length === l.length - 4 && l.trim().endsWith(':')
        );
        if (parentLine) {
          const parentKey = parentLine.trim().slice(0, -1);
          if (!result.agents[currentAgent][parentKey]) {
            result.agents[currentAgent][parentKey] = {};
          }
          result.agents[currentAgent][parentKey][key] = value;
        }
      }
    }
  }

  return result;
}

/**
 * Load the agent registry
 *
 * @param {boolean} [forceReload=false] - Force reload from disk
 * @returns {Promise<Object>} The parsed registry
 */
export async function loadRegistry(forceReload = false) {
  if (registryCache && !forceReload) {
    return registryCache;
  }

  if (!existsSync(REGISTRY_PATH)) {
    console.warn(`Agent registry not found at ${REGISTRY_PATH}`);
    return { agents: {}, metadata: {} };
  }

  const content = await readFile(REGISTRY_PATH, 'utf-8');
  registryCache = parseYaml(content);
  return registryCache;
}

/**
 * Get agent profile from registry (O(1) lookup)
 *
 * @param {string} agentName - Name of the agent
 * @returns {Promise<Object|null>} Agent profile or null if not found
 */
export async function getAgentFromRegistry(agentName) {
  const registry = await loadRegistry();
  return registry.agents[agentName] || null;
}

/**
 * List all agents in registry
 *
 * @returns {Promise<string[]>} Array of agent names
 */
export async function listAgents() {
  const registry = await loadRegistry();
  return Object.keys(registry.agents);
}

/**
 * List agents by type
 *
 * @param {string} type - Agent type (developer, analyst, coordinator, etc.)
 * @returns {Promise<string[]>} Filtered agent names
 */
export async function listAgentsByType(type) {
  const registry = await loadRegistry();
  return Object.entries(registry.agents)
    .filter(([, agent]) => agent.type === type)
    .map(([name]) => name);
}

/**
 * List agents by tuple slot
 *
 * @param {string} slot - Tuple slot (Constraints, Invariant, Strategy, Check)
 * @returns {Promise<string[]>} Filtered agent names
 */
export async function listAgentsByTupleSlot(slot) {
  const registry = await loadRegistry();
  return Object.entries(registry.agents)
    .filter(([, agent]) => agent.tuple_binding?.slot === slot)
    .map(([name]) => name);
}

/**
 * Get agents with specific principle
 *
 * @param {string} principle - Principle name
 * @returns {Promise<string[]>} Agent names with this principle
 */
export async function listAgentsByPrinciple(principle) {
  const registry = await loadRegistry();
  return Object.entries(registry.agents)
    .filter(([, agent]) => agent.principles?.includes(principle))
    .map(([name]) => name);
}

/**
 * Get agents with specific capability
 *
 * @param {string} capability - Capability name
 * @returns {Promise<string[]>} Agent names with this capability
 */
export async function listAgentsByCapability(capability) {
  const registry = await loadRegistry();
  return Object.entries(registry.agents)
    .filter(([, agent]) => agent.capabilities?.includes(capability))
    .map(([name]) => name);
}

/**
 * Get registry metadata
 *
 * @returns {Promise<Object>} Metadata object
 */
export async function getRegistryMetadata() {
  const registry = await loadRegistry();
  return registry.metadata || {};
}

/**
 * Suggest agent for task based on capabilities/keywords
 *
 * @param {string} task - Task description
 * @returns {Promise<string>} Best matching agent name
 */
export async function suggestAgentForTask(task) {
  const registry = await loadRegistry();
  const taskLower = task.toLowerCase();

  // Keyword mapping to agent types
  const typeKeywords = {
    developer: ['implement', 'write', 'create', 'build', 'add', 'code', 'develop', 'fix'],
    analyst: ['research', 'investigate', 'analyze', 'find', 'search', 'explore', 'understand', 'review'],
    coordinator: ['plan', 'coordinate', 'orchestrate', 'manage', 'deploy', 'release'],
    architect: ['design', 'architecture', 'structure', 'pattern', 'system']
  };

  // Find best matching type
  let bestType = 'developer';
  let bestScore = 0;

  for (const [type, keywords] of Object.entries(typeKeywords)) {
    const score = keywords.filter(k => taskLower.includes(k)).length;
    if (score > bestScore) {
      bestScore = score;
      bestType = type;
    }
  }

  // Find best agent of that type
  const agentsOfType = Object.entries(registry.agents)
    .filter(([, agent]) => agent.type === bestType);

  if (agentsOfType.length === 0) {
    return 'coder'; // Default fallback
  }

  // Score agents by capability match
  let bestAgent = agentsOfType[0][0];
  let bestCapScore = 0;

  for (const [name, agent] of agentsOfType) {
    const caps = agent.capabilities || [];
    const score = caps.filter(c =>
      taskLower.includes(c.replace(/_/g, ' ')) ||
      taskLower.includes(c.replace(/_/g, ''))
    ).length;

    if (score > bestCapScore) {
      bestCapScore = score;
      bestAgent = name;
    }
  }

  return bestAgent;
}

/**
 * Validate registry integrity
 *
 * @returns {Promise<{valid: boolean, errors: string[]}>}
 */
export async function validateRegistry() {
  const registry = await loadRegistry();
  const errors = [];

  const requiredFields = ['file', 'type', 'description'];

  for (const [name, agent] of Object.entries(registry.agents)) {
    for (const field of requiredFields) {
      if (!agent[field]) {
        errors.push(`Agent "${name}" missing required field: ${field}`);
      }
    }

    // Validate tuple_binding if present
    if (agent.tuple_binding) {
      const validSlots = ['Constraints', 'Invariant', 'Strategy', 'Check'];
      const validEffects = ['expand', 'define', 'plan', 'execute', 'verify'];

      if (agent.tuple_binding.slot && !validSlots.includes(agent.tuple_binding.slot)) {
        errors.push(`Agent "${name}" has invalid tuple slot: ${agent.tuple_binding.slot}`);
      }
      if (agent.tuple_binding.effect && !validEffects.includes(agent.tuple_binding.effect)) {
        errors.push(`Agent "${name}" has invalid tuple effect: ${agent.tuple_binding.effect}`);
      }
    }
  }

  return {
    valid: errors.length === 0,
    errors
  };
}

// CLI support
if (process.argv[1] && process.argv[1].endsWith('registry-loader.mjs')) {
  const args = process.argv.slice(2);

  if (args.length === 0 || args[0] === '--help') {
    console.log(`Usage:
  node registry-loader.mjs --list              # List all agents
  node registry-loader.mjs --get <name>        # Get specific agent
  node registry-loader.mjs --type <type>       # List agents by type
  node registry-loader.mjs --slot <slot>       # List agents by tuple slot
  node registry-loader.mjs --principle <name>  # List agents with principle
  node registry-loader.mjs --suggest "<task>"  # Suggest agent for task
  node registry-loader.mjs --validate          # Validate registry
  node registry-loader.mjs --stats             # Show registry statistics
`);
    process.exit(0);
  }

  const command = args[0];
  const arg = args[1];

  try {
    if (command === '--list') {
      const agents = await listAgents();
      console.log(`Found ${agents.length} agents:\n`);
      agents.forEach(a => console.log(`  - ${a}`));
    } else if (command === '--get' && arg) {
      const agent = await getAgentFromRegistry(arg);
      if (agent) {
        console.log(JSON.stringify(agent, null, 2));
      } else {
        console.log(`Agent not found: ${arg}`);
      }
    } else if (command === '--type' && arg) {
      const agents = await listAgentsByType(arg);
      console.log(`Agents of type "${arg}":\n`);
      agents.forEach(a => console.log(`  - ${a}`));
    } else if (command === '--slot' && arg) {
      const agents = await listAgentsByTupleSlot(arg);
      console.log(`Agents with tuple slot "${arg}":\n`);
      agents.forEach(a => console.log(`  - ${a}`));
    } else if (command === '--principle' && arg) {
      const agents = await listAgentsByPrinciple(arg);
      console.log(`Agents with principle "${arg}":\n`);
      agents.forEach(a => console.log(`  - ${a}`));
    } else if (command === '--suggest' && arg) {
      const suggested = await suggestAgentForTask(arg);
      console.log(`Suggested agent for "${arg}": ${suggested}`);
    } else if (command === '--validate') {
      const result = await validateRegistry();
      if (result.valid) {
        console.log('✅ Registry is valid');
      } else {
        console.log('❌ Registry has errors:\n');
        result.errors.forEach(e => console.log(`  - ${e}`));
      }
    } else if (command === '--stats') {
      const metadata = await getRegistryMetadata();
      const agents = await listAgents();
      console.log('Registry Statistics:\n');
      console.log(`  Total agents: ${agents.length}`);
      if (metadata.categories) {
        console.log('\n  By category:');
        for (const [cat, count] of Object.entries(metadata.categories)) {
          console.log(`    ${cat}: ${count}`);
        }
      }
    } else {
      console.log('Unknown command. Use --help for usage.');
    }
  } catch (error) {
    console.error('Error:', error.message);
    process.exit(1);
  }
}
