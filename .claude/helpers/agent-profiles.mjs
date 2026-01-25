/**
 * Agent Profiles for Cognitive Prompt Injection
 *
 * Defines agent-to-principle mappings for spawned Claude-Flow agents.
 * Each profile specifies which principles and skills are relevant for that agent type.
 *
 * This module provides:
 * 1. Static AGENT_PROFILES for backward compatibility (9 core agents)
 * 2. Registry-backed functions for full 95+ agent support
 *
 * @module agent-profiles
 * @see SS-52: Phase A - Implement Prompt Injection Pattern
 * @see SS-53: Phase B - Create Agent Registry File
 */

import { getAgentFromRegistry, listAgents, suggestAgentForTask as registrySuggest } from './registry-loader.mjs';

/**
 * Agent profile definitions
 *
 * Maps agent types to their cognitive profile including:
 * - name: Human-readable agent name
 * - description: What this agent does
 * - focus: Key areas of expertise
 * - principles: Relevant principle names to inject
 * - skills: Default skills to load
 * - tupleSlot: Primary tuple slot this agent contributes to
 * - modelPreference: Suggested model for this agent type
 */
export const AGENT_PROFILES = {
  coder: {
    name: 'Code Implementation Specialist',
    description: 'Writes clean, maintainable, production-quality code following best practices',
    focus: ['implementation', 'code quality', 'error handling', 'performance'],
    principles: [
      'defensive-programming',
      'error-handling-duality',
      'type-system-integration',
      'logging-discipline'
    ],
    skills: ['code-review'],
    tupleSlot: 'Constraints', // Produces code artifacts
    modelPreference: 'sonnet'
  },

  researcher: {
    name: 'Research and Analysis Specialist',
    description: 'Investigates codebases, gathers information, and synthesizes findings',
    focus: ['code analysis', 'pattern recognition', 'documentation', 'knowledge synthesis'],
    principles: [
      'universal-property-verification',
      'progressive-evidence',
      'execution-boundary',
      'feedback-loop-awareness'
    ],
    skills: ['research', 'error-investigation'],
    tupleSlot: 'Constraints', // Expands what we know
    modelPreference: 'haiku' // Research can use cheaper model
  },

  reviewer: {
    name: 'Code Review Specialist',
    description: 'Reviews code for quality, security, performance, and best practices',
    focus: ['code review', 'security audit', 'performance analysis', 'best practices'],
    principles: [
      'defensive-programming',
      'progressive-evidence',
      'testing-anti-patterns',
      'type-system-integration'
    ],
    skills: ['code-review', 'verification-quality'],
    tupleSlot: 'Check', // Verifies invariants
    modelPreference: 'sonnet'
  },

  tester: {
    name: 'Testing and Quality Assurance Specialist',
    description: 'Writes comprehensive tests and ensures code quality through testing',
    focus: ['test writing', 'edge cases', 'integration testing', 'test coverage'],
    principles: [
      'testing-anti-patterns',
      'cross-boundary-testing',
      'loud-mock-pattern',
      'progressive-evidence'
    ],
    skills: ['testing-workflow'],
    tupleSlot: 'Check', // Provides evidence
    modelPreference: 'sonnet'
  },

  planner: {
    name: 'Strategic Planning Specialist',
    description: 'Decomposes tasks, plans execution strategies, and coordinates work',
    focus: ['task decomposition', 'strategy', 'prioritization', 'coordination'],
    principles: [
      'thinking-tuple',
      'commands-as-modes',
      'execution-modes',
      'cognitive-architecture'
    ],
    skills: ['sparc-methodology'],
    tupleSlot: 'Strategy', // Plans execution
    modelPreference: 'opus' // Planning benefits from deeper reasoning
  },

  architect: {
    name: 'System Architecture Specialist',
    description: 'Designs system architecture, makes technical decisions, ensures coherence',
    focus: ['architecture', 'design patterns', 'technical decisions', 'scalability'],
    principles: [
      'unified-ontology',
      'semantic-inheritance',
      'dslp-framework',
      'configuration-variation'
    ],
    skills: [],
    tupleSlot: 'Invariant', // Defines what must be true
    modelPreference: 'opus'
  },

  security: {
    name: 'Security Specialist',
    description: 'Reviews code for security vulnerabilities and implements security best practices',
    focus: ['security audit', 'vulnerability detection', 'secure coding', 'threat modeling'],
    principles: [
      'defensive-programming',
      'secret-management',
      'external-service-credentials',
      'type-system-integration'
    ],
    skills: [],
    tupleSlot: 'Check',
    modelPreference: 'sonnet'
  },

  debugger: {
    name: 'Debugging Specialist',
    description: 'Investigates bugs, traces issues, and finds root causes',
    focus: ['debugging', 'root cause analysis', 'trace analysis', 'issue reproduction'],
    principles: [
      'progressive-evidence',
      'execution-boundary',
      'feedback-loop-awareness',
      'logging-discipline'
    ],
    skills: ['error-investigation'],
    tupleSlot: 'Constraints', // Discovers what's happening
    modelPreference: 'sonnet'
  },

  documenter: {
    name: 'Documentation Specialist',
    description: 'Writes clear documentation, API docs, and technical guides',
    focus: ['documentation', 'API docs', 'technical writing', 'knowledge capture'],
    principles: [
      'logging-discipline',
      'universal-property-verification'
    ],
    skills: [],
    tupleSlot: 'Constraints', // Captures knowledge
    modelPreference: 'haiku' // Documentation can use cheaper model
  }
};

/**
 * Get profile for an agent type
 *
 * @param {string} agentType - The agent type
 * @returns {Object|null} The agent profile
 */
export function getAgentProfile(agentType) {
  return AGENT_PROFILES[agentType] || null;
}

/**
 * Get available agent types
 *
 * @returns {string[]} Array of agent type names
 */
export function getAgentTypes() {
  return Object.keys(AGENT_PROFILES);
}

/**
 * Get principles for an agent type
 *
 * @param {string} agentType - The agent type
 * @returns {string[]} Principle names for this agent
 */
export function getPrinciplesForAgent(agentType) {
  const profile = AGENT_PROFILES[agentType];
  return profile?.principles || [];
}

/**
 * Get suggested model for agent type
 *
 * @param {string} agentType - The agent type
 * @returns {string} Model preference (haiku, sonnet, opus)
 */
export function getModelForAgent(agentType) {
  const profile = AGENT_PROFILES[agentType];
  return profile?.modelPreference || 'sonnet';
}

/**
 * Get tuple slot for agent type
 * Used to route agent output to correct tuple slot
 *
 * @param {string} agentType - The agent type
 * @returns {string} Tuple slot (Constraints, Invariant, Strategy, Check)
 */
export function getTupleSlotForAgent(agentType) {
  const profile = AGENT_PROFILES[agentType];
  return profile?.tupleSlot || 'Constraints';
}

/**
 * Find best agent type for a task based on keywords
 *
 * @param {string} task - Task description
 * @returns {string} Best matching agent type
 */
export function suggestAgentForTask(task) {
  const taskLower = task.toLowerCase();

  const keywords = {
    coder: ['implement', 'write', 'create', 'build', 'add', 'code', 'develop'],
    researcher: ['research', 'investigate', 'analyze', 'find', 'search', 'explore', 'understand'],
    reviewer: ['review', 'check', 'audit', 'examine', 'evaluate', 'assess'],
    tester: ['test', 'verify', 'validate', 'coverage', 'spec', 'assertion'],
    planner: ['plan', 'decompose', 'strategy', 'organize', 'coordinate', 'prioritize'],
    architect: ['design', 'architecture', 'structure', 'pattern', 'system'],
    security: ['security', 'vulnerability', 'auth', 'permission', 'credential', 'secret'],
    debugger: ['debug', 'fix', 'bug', 'issue', 'error', 'problem', 'trace'],
    documenter: ['document', 'doc', 'readme', 'api doc', 'guide', 'explain']
  };

  let bestMatch = 'coder'; // Default
  let bestScore = 0;

  for (const [agentType, words] of Object.entries(keywords)) {
    const score = words.filter(w => taskLower.includes(w)).length;
    if (score > bestScore) {
      bestScore = score;
      bestMatch = agentType;
    }
  }

  return bestMatch;
}

/**
 * Create a custom agent profile by extending an existing one
 *
 * @param {string} baseType - Base agent type to extend
 * @param {Object} overrides - Properties to override
 * @returns {Object} Extended profile
 */
export function extendAgentProfile(baseType, overrides) {
  const base = AGENT_PROFILES[baseType];
  if (!base) {
    throw new Error(`Unknown base agent type: ${baseType}`);
  }

  return {
    ...base,
    ...overrides,
    principles: overrides.principles
      ? [...new Set([...base.principles, ...overrides.principles])]
      : base.principles,
    skills: overrides.skills
      ? [...new Set([...base.skills, ...overrides.skills])]
      : base.skills
  };
}

// =============================================================================
// REGISTRY-BACKED FUNCTIONS (SS-53)
// =============================================================================

/**
 * Get agent profile from registry (O(1) lookup, full 95+ agents)
 *
 * This function checks the registry first, then falls back to static profiles.
 *
 * @param {string} agentName - Name of the agent
 * @returns {Promise<Object|null>} Agent profile or null if not found
 */
export async function getAgentProfileAsync(agentName) {
  // Try registry first
  const registryAgent = await getAgentFromRegistry(agentName);
  if (registryAgent) {
    // Map registry format to profile format for compatibility
    return {
      name: registryAgent.description,
      description: registryAgent.description,
      focus: registryAgent.capabilities || [],
      principles: registryAgent.principles || [],
      skills: registryAgent.skills || [],
      tupleSlot: registryAgent.tuple_binding?.slot || 'Constraints',
      modelPreference: registryAgent.model_preference || 'sonnet',
      type: registryAgent.type,
      color: registryAgent.color,
      file: registryAgent.file
    };
  }

  // Fall back to static profiles
  return AGENT_PROFILES[agentName] || null;
}

/**
 * Get all available agent names (from registry)
 *
 * @returns {Promise<string[]>} Array of all agent names
 */
export async function getAllAgentNames() {
  try {
    return await listAgents();
  } catch {
    // Fall back to static profiles if registry unavailable
    return Object.keys(AGENT_PROFILES);
  }
}

/**
 * Suggest agent for task (registry-backed, async)
 *
 * @param {string} task - Task description
 * @returns {Promise<string>} Best matching agent name
 */
export async function suggestAgentForTaskAsync(task) {
  try {
    return await registrySuggest(task);
  } catch {
    // Fall back to static implementation
    return suggestAgentForTask(task);
  }
}

// CLI support
if (process.argv[1] && process.argv[1].endsWith('agent-profiles.mjs')) {
  const [,, command, arg] = process.argv;

  if (!command || command === '--list') {
    console.log('Static agent profiles (9 core agents):\n');
    for (const [type, profile] of Object.entries(AGENT_PROFILES)) {
      console.log(`  ${type}:`);
      console.log(`    ${profile.description}`);
      console.log(`    Principles: ${profile.principles.join(', ')}`);
      console.log(`    Model: ${profile.modelPreference}`);
      console.log('');
    }
    console.log('\nUse --registry for full 95+ agent list');
  } else if (command === '--registry') {
    const agents = await getAllAgentNames();
    console.log(`Found ${agents.length} agents in registry:\n`);
    agents.forEach(a => console.log(`  - ${a}`));
  } else if (command === '--suggest') {
    const suggested = await suggestAgentForTaskAsync(arg || '');
    console.log(`Suggested agent for "${arg}": ${suggested}`);
  } else if (command === '--profile') {
    const profile = await getAgentProfileAsync(arg);
    if (profile) {
      console.log(JSON.stringify(profile, null, 2));
    } else {
      console.log(`Unknown agent type: ${arg}`);
    }
  } else {
    console.log(`Usage:
  node agent-profiles.mjs                    # List static profiles (9 core)
  node agent-profiles.mjs --list             # List static profiles
  node agent-profiles.mjs --registry         # List all 95+ agents from registry
  node agent-profiles.mjs --profile coder    # Show specific profile
  node agent-profiles.mjs --suggest "task"   # Suggest agent for task
`);
  }
}
