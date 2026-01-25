/**
 * Skill Loader for Cognitive Prompt Injection
 *
 * Loads skills from .claude/skills/ for injection into agent prompts.
 *
 * @module skill-loader
 * @see SS-52: Phase A - Implement Prompt Injection Pattern
 */

import { readFile, readdir } from 'fs/promises';
import { join, dirname } from 'path';
import { fileURLToPath } from 'url';
import { existsSync } from 'fs';

const __dirname = dirname(fileURLToPath(import.meta.url));
const CLAUDE_DIR = join(__dirname, '..');
const SKILLS_DIR = join(CLAUDE_DIR, 'skills');

/**
 * Skill metadata cache
 * @type {Map<string, Object>}
 */
const skillCache = new Map();

/**
 * Parse YAML frontmatter from skill file
 *
 * @param {string} content - File content with frontmatter
 * @returns {{ frontmatter: Object, body: string }} Parsed frontmatter and body
 */
function parseFrontmatter(content) {
  const frontmatterRegex = /^---\n([\s\S]*?)\n---\n([\s\S]*)$/;
  const match = content.match(frontmatterRegex);

  if (!match) {
    return { frontmatter: {}, body: content };
  }

  // Simple YAML parsing for frontmatter
  const frontmatter = {};
  const lines = match[1].split('\n');
  let currentKey = null;
  let currentValue = [];

  for (const line of lines) {
    const keyMatch = line.match(/^(\w+):\s*(.*)$/);
    if (keyMatch) {
      if (currentKey) {
        frontmatter[currentKey] = currentValue.length === 1 ? currentValue[0] : currentValue;
      }
      currentKey = keyMatch[1];
      currentValue = keyMatch[2] ? [keyMatch[2]] : [];
    } else if (line.startsWith('  - ')) {
      currentValue.push(line.substring(4));
    } else if (line.startsWith('  ') && currentKey) {
      currentValue.push(line.trim());
    }
  }

  if (currentKey) {
    frontmatter[currentKey] = currentValue.length === 1 ? currentValue[0] : currentValue;
  }

  return { frontmatter, body: match[2] };
}

/**
 * Find skill file in skills directory
 *
 * Skills can be:
 * - .claude/skills/{name}/README.md
 * - .claude/skills/{name}/checklist.md
 * - .claude/skills/{name}/index.md
 * - .claude/skills/{name}.md (legacy)
 *
 * @param {string} skillName - Name of the skill
 * @returns {Promise<string|null>} Path to skill file
 */
async function findSkillFile(skillName) {
  // Try directory-based skill first
  const skillDir = join(SKILLS_DIR, skillName);
  if (existsSync(skillDir)) {
    // Priority: checklist.md > README.md > index.md
    for (const filename of ['checklist.md', 'README.md', 'index.md']) {
      const filePath = join(skillDir, filename);
      if (existsSync(filePath)) {
        return filePath;
      }
    }
  }

  // Try legacy single-file skill
  const legacyPath = join(SKILLS_DIR, `${skillName}.md`);
  if (existsSync(legacyPath)) {
    return legacyPath;
  }

  return null;
}

/**
 * Load a skill by name
 *
 * @param {string} skillName - Name of the skill to load
 * @param {Object} [options] - Loading options
 * @param {boolean} [options.includeFullContent=false] - Include full skill content
 * @param {boolean} [options.onlyChecklist=true] - Only include checklist sections
 * @returns {Promise<string|null>} Skill content
 */
export async function loadSkill(skillName, options = {}) {
  const { includeFullContent = false, onlyChecklist = true } = options;

  // Check cache
  const cacheKey = `${skillName}:${includeFullContent}:${onlyChecklist}`;
  if (skillCache.has(cacheKey)) {
    return skillCache.get(cacheKey);
  }

  const skillPath = await findSkillFile(skillName);
  if (!skillPath) {
    console.warn(`Skill not found: ${skillName}`);
    return null;
  }

  const content = await readFile(skillPath, 'utf-8');
  const { frontmatter, body } = parseFrontmatter(content);

  let result;

  if (includeFullContent) {
    result = body;
  } else if (onlyChecklist) {
    // Extract only checklist sections
    result = extractChecklists(body, frontmatter.name || skillName);
  } else {
    // Extract key sections: Quick Checklist, Key Points, Summary
    result = extractKeySections(body, frontmatter.name || skillName);
  }

  skillCache.set(cacheKey, result);
  return result;
}

/**
 * Extract checklist sections from skill content
 *
 * @param {string} content - Skill content
 * @param {string} skillName - Name of skill for header
 * @returns {string} Extracted checklists
 */
function extractChecklists(content, skillName) {
  const sections = [];

  // Add skill name header
  sections.push(`### Skill: ${skillName}\n`);

  // Extract markdown checkbox lists
  const checklistRegex = /(?:^|\n)((?:[-*]\s*\[[ x]\].*\n?)+)/gm;
  const matches = content.matchAll(checklistRegex);

  for (const match of matches) {
    sections.push(match[1].trim());
  }

  // If no checklists found, try to extract bullet points
  if (sections.length === 1) {
    const bulletRegex = /(?:^|\n)((?:[-*]\s+(?!\[).*\n?)+)/gm;
    const bulletMatches = content.matchAll(bulletRegex);
    for (const match of bulletMatches) {
      sections.push(match[1].trim());
    }
  }

  return sections.join('\n\n') || `### Skill: ${skillName}\n\n[No checklist found - see full skill for details]`;
}

/**
 * Extract key sections from skill content
 *
 * @param {string} content - Skill content
 * @param {string} skillName - Name of skill
 * @returns {string} Key sections
 */
function extractKeySections(content, skillName) {
  const sections = [`### Skill: ${skillName}\n`];

  // Extract specific section headers
  const keyHeaders = [
    'Quick Checklist',
    'Key Points',
    'Summary',
    'Guidelines',
    'Best Practices',
    'Workflow',
    'Steps'
  ];

  for (const header of keyHeaders) {
    const regex = new RegExp(
      `##\\s*${header}[^#]*?(?=##|$)`,
      'is'
    );
    const match = content.match(regex);
    if (match) {
      sections.push(match[0].trim());
    }
  }

  return sections.join('\n\n') || extractChecklists(content, skillName);
}

/**
 * List all available skills
 *
 * @returns {Promise<string[]>} Array of skill names
 */
export async function listSkills() {
  if (!existsSync(SKILLS_DIR)) {
    return [];
  }

  const entries = await readdir(SKILLS_DIR, { withFileTypes: true });
  const skills = [];

  for (const entry of entries) {
    if (entry.isDirectory()) {
      skills.push(entry.name);
    } else if (entry.isFile() && entry.name.endsWith('.md')) {
      skills.push(entry.name.replace('.md', ''));
    }
  }

  return skills;
}

/**
 * Load multiple skills
 *
 * @param {string[]} skillNames - Names of skills to load
 * @param {Object} [options] - Loading options
 * @returns {Promise<string>} Combined skill content
 */
export async function loadSkills(skillNames, options = {}) {
  const loaded = await Promise.all(
    skillNames.map(name => loadSkill(name, options))
  );

  return loaded.filter(Boolean).join('\n\n---\n\n');
}

/**
 * Get skill for agent type
 * Maps agent types to their relevant skills
 *
 * @param {string} agentType - The agent type
 * @returns {string[]} Relevant skill names
 */
export function getSkillsForAgent(agentType) {
  const agentSkillMap = {
    coder: ['code-review', 'testing-workflow'],
    reviewer: ['code-review', 'verification-quality'],
    tester: ['testing-workflow', 'verification-quality'],
    researcher: ['research', 'error-investigation'],
    planner: ['sparc-methodology']
  };

  return agentSkillMap[agentType] || [];
}

// CLI support
if (process.argv[1] && process.argv[1].endsWith('skill-loader.mjs')) {
  const args = process.argv.slice(2);

  if (args.length === 0 || args[0] === '--list') {
    const skills = await listSkills();
    console.log('Available skills:');
    skills.forEach(s => console.log(`  - ${s}`));
  } else if (args[0] === '--full') {
    const content = await loadSkill(args[1], { includeFullContent: true });
    console.log(content || 'Skill not found');
  } else {
    const content = await loadSkill(args[0]);
    console.log(content || 'Skill not found');
  }
}
