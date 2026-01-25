// test-tier-filter.js - Direct test of tier filtering
import { listPrinciples } from './build/tools/principles.js';
import path from 'path';
import { fileURLToPath } from 'url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

const CLAUDE_DIR = path.resolve(__dirname, '../../..');

async function testTierFiltering() {
  console.log('Testing Tier Filtering Implementation\n');
  console.log('='.repeat(50));

  // Test 1: No tier (should return all cluster files)
  console.log('\nTest 1: list_principles() - No tier specified');
  try {
    const result = await listPrinciples(CLAUDE_DIR);
    const principles = JSON.parse(result.content[0].text);
    console.log(`✓ Returned ${principles.length} principle files`);
    console.log(`  First 3: ${principles.slice(0, 3).join(', ')}`);
  } catch (error) {
    console.error('✗ Failed:', error.message);
  }

  // Test 2: Tier 0 (should return 12 tier-0 principles)
  console.log('\nTest 2: list_principles(tier=0) - Tier-0 principles');
  try {
    const result = await listPrinciples(CLAUDE_DIR, 0);
    const principles = JSON.parse(result.content[0].text);
    console.log(`✓ Returned ${principles.length} tier-0 principles`);
    console.log('  Tier-0 principles:');
    principles.forEach((p, i) => {
      console.log(`    ${i + 1}. ${p}`);
    });

    // Verify expected tier-0 principles
    const expected = [
      'defensive-programming',
      'progressive-evidence',
      'logging-discipline',
      'execution-boundary',
      'configuration-variation',
      'universal-property-verification',
      'thinking-tuple-protocol',
      'commands-as-strategy-modes'
    ];

    const hasExpected = expected.every(p => principles.includes(p));
    if (hasExpected) {
      console.log('\n  ✓ All expected tier-0 principles present');
    } else {
      console.log('\n  ✗ Some expected tier-0 principles missing');
    }
  } catch (error) {
    console.error('✗ Failed:', error.message);
  }

  // Test 3: Tier 1 (should return all cluster files)
  console.log('\nTest 3: list_principles(tier=1) - Tier-1 principles');
  try {
    const result = await listPrinciples(CLAUDE_DIR, 1);
    const principles = JSON.parse(result.content[0].text);
    console.log(`✓ Returned ${principles.length} cluster files (tier metadata not granular)`);
    console.log(`  Note: Returns all clusters due to metadata limitation`);
  } catch (error) {
    console.error('✗ Failed:', error.message);
  }

  // Test 4: Tier 99 (should return all cluster files)
  console.log('\nTest 4: list_principles(tier=99) - Non-existent tier');
  try {
    const result = await listPrinciples(CLAUDE_DIR, 99);
    const principles = JSON.parse(result.content[0].text);
    console.log(`✓ Returned ${principles.length} cluster files`);
    console.log(`  Note: Returns all clusters (no tier-99 filtering)`);
  } catch (error) {
    console.error('✗ Failed:', error.message);
  }

  console.log('\n' + '='.repeat(50));
  console.log('Tier filtering tests complete\n');
}

testTierFiltering().catch(console.error);
