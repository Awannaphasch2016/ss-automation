/**
 * Cognitive Prompt Injection Pattern
 *
 * Injects Agent Kernel cognitive context into Claude-Flow agent prompts.
 * This enables spawned agents to leverage principles, thinking tuples, and skills.
 *
 * @module cognitive-prompt
 * @see SS-52: Phase A - Implement Prompt Injection Pattern
 */

import { loadPrinciples, loadPrincipleCluster } from './principle-loader.mjs';
import { loadSkill } from './skill-loader.mjs';
import { getAgentProfile, getAgentProfileAsync, AGENT_PROFILES } from './agent-profiles.mjs';

/**
 * Format a cognitive prompt with Agent Kernel context injected
 *
 * @param {Object} options - Configuration options
 * @param {string} options.task - The task description for the agent
 * @param {string} options.agentType - Agent type (coder, researcher, reviewer, tester, planner)
 * @param {Object} [options.tuple] - Thinking Tuple context
 * @param {string} [options.tuple.constraints] - Current constraints/state
 * @param {string} [options.tuple.invariant] - What must be true at end
 * @param {string[]} [options.additionalPrinciples] - Extra principles to include
 * @param {string[]} [options.skills] - Skills to load
 * @param {boolean} [options.includeOutputFormat=true] - Include tuple-compatible output format
 * @returns {Promise<string>} The formatted cognitive prompt
 */
export async function formatCognitivePrompt(options) {
  const {
    task,
    agentType,
    tuple = {},
    additionalPrinciples = [],
    skills = [],
    includeOutputFormat = true
  } = options;

  // Get agent profile with mapped principles (try registry first for 95+ agents)
  let profile = await getAgentProfileAsync(agentType);
  if (!profile) {
    // Fall back to static profiles
    profile = getAgentProfile(agentType);
  }
  if (!profile) {
    throw new Error(`Unknown agent type: ${agentType}. Available: ${Object.keys(AGENT_PROFILES).join(', ')} (or check registry for 95+ agents)`);
  }

  // Combine profile principles with additional ones
  const allPrinciples = [...new Set([...profile.principles, ...additionalPrinciples])];

  // Load principles content
  const principlesContent = await loadPrinciples(allPrinciples);

  // Load skills if specified
  let skillsContent = '';
  if (skills.length > 0) {
    const loadedSkills = await Promise.all(skills.map(s => loadSkill(s)));
    skillsContent = loadedSkills.filter(Boolean).join('\n\n---\n\n');
  }

  // Build the cognitive prompt
  const sections = [];

  // 1. Cognitive Profile Section
  sections.push(`## Cognitive Profile: ${profile.name}

**Role**: ${profile.description}
**Focus**: ${profile.focus.join(', ')}
`);

  // 2. Principles Section
  if (principlesContent) {
    sections.push(`## Active Principles

These principles guide your reasoning and decisions:

${principlesContent}`);
  }

  // 3. Thinking Tuple Section
  if (tuple.constraints || tuple.invariant) {
    sections.push(`## Thinking Tuple Context

${tuple.constraints ? `**Constraints** (what we know/have):
${tuple.constraints}
` : ''}
${tuple.invariant ? `**Invariant** (what must be true at end):
${tuple.invariant}
` : ''}`);
  }

  // 4. Skills Section
  if (skillsContent) {
    sections.push(`## Available Skills

${skillsContent}`);
  }

  // 5. Output Format Section
  if (includeOutputFormat) {
    sections.push(`## Output Format

Structure your response for Thinking Tuple integration:

\`\`\`yaml
# Your findings/results
findings:
  summary: "Brief summary of what you accomplished"
  details: []  # Specific findings or deliverables

# Updates to tuple state
tuple_updates:
  constraints_discovered: []  # New constraints discovered
  invariant_progress: ""      # Progress toward invariant
  evidence_layer: 1-4         # Strongest evidence layer reached

# Coordination
handoff:
  next_agent: ""              # Suggested next agent (if any)
  context: ""                 # Context for handoff
\`\`\`
`);
  }

  // 6. Task Section
  sections.push(`## Task

${task}`);

  return sections.join('\n\n---\n\n');
}

/**
 * Quick cognitive prompt for common scenarios
 *
 * @param {string} agentType - Agent type
 * @param {string} task - Task description
 * @returns {Promise<string>} Formatted prompt
 */
export async function quickCognitivePrompt(agentType, task) {
  return formatCognitivePrompt({ task, agentType });
}

/**
 * Cognitive prompt with tuple context
 *
 * @param {string} agentType - Agent type
 * @param {string} task - Task description
 * @param {string} constraints - Current constraints
 * @param {string} invariant - Goal invariant
 * @returns {Promise<string>} Formatted prompt
 */
export async function tupleAwareCognitivePrompt(agentType, task, constraints, invariant) {
  return formatCognitivePrompt({
    task,
    agentType,
    tuple: { constraints, invariant }
  });
}

/**
 * Estimate token count for a cognitive prompt
 * Useful for measuring overhead vs baseline
 *
 * @param {string} prompt - The formatted prompt
 * @returns {number} Estimated token count (rough: ~4 chars per token)
 */
export function estimateTokens(prompt) {
  return Math.ceil(prompt.length / 4);
}

// CLI support
if (process.argv[1] && process.argv[1].endsWith('cognitive-prompt.mjs')) {
  const [,, agentType, task] = process.argv;

  if (!agentType || !task) {
    console.log(`Usage: node cognitive-prompt.mjs <agentType> "<task>"

Available agent types: ${Object.keys(AGENT_PROFILES).join(', ')}

Example:
  node cognitive-prompt.mjs coder "Implement rate limiting for the API"
  node cognitive-prompt.mjs researcher "Analyze authentication patterns in codebase"
`);
    process.exit(1);
  }

  try {
    const prompt = await quickCognitivePrompt(agentType, task);
    console.log(prompt);
    console.log('\n---\nEstimated tokens:', estimateTokens(prompt));
  } catch (error) {
    console.error('Error:', error.message);
    process.exit(1);
  }
}
