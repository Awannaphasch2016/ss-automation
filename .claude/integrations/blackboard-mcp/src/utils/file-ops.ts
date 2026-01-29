import * as fs from "fs";
import * as path from "path";
import YAML from "yaml";

export function ensureDir(dirPath: string): void {
  fs.mkdirSync(dirPath, { recursive: true });
}

export function readYaml<T>(filePath: string, defaultValue: T): T {
  if (!fs.existsSync(filePath)) {
    return defaultValue;
  }
  const content = fs.readFileSync(filePath, "utf-8");
  const parsed = YAML.parse(content);
  return parsed ?? defaultValue;
}

export function writeYaml(filePath: string, data: unknown): void {
  ensureDir(path.dirname(filePath));
  fs.writeFileSync(filePath, YAML.stringify(data, { sortMapEntries: false }));
}
