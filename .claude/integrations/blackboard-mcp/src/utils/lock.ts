import * as lockfile from "proper-lockfile";
import * as fs from "fs";
import { ensureDir } from "./file-ops.js";

/**
 * Execute a function while holding a file lock on the session directory.
 * Provides mutual exclusion for concurrent agent writes.
 */
export async function withLock<T>(
  sessionDir: string,
  fn: () => T | Promise<T>
): Promise<T> {
  ensureDir(sessionDir);

  // Lock on the directory itself
  const release = await lockfile.lock(sessionDir, {
    retries: { retries: 5, minTimeout: 100, maxTimeout: 1000 },
    stale: 10000,
  });

  try {
    return await fn();
  } finally {
    await release();
  }
}
