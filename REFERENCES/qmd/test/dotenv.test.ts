/**
 * dotenv.test.ts - Unit tests for the zero-dep .env loader.
 *
 * We cover parser corner cases (quoted, escaped, comments, export prefix,
 * BOM) and the override / search behaviour.
 */

import { describe, test, expect, beforeEach, afterEach } from "vitest";
import { mkdtempSync, writeFileSync, rmSync, mkdirSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { loadDotenv } from "../src/dotenv.js";

function makeTmpDir(): string {
  return mkdtempSync(join(tmpdir(), "qmd-dotenv-test-"));
}

describe("loadDotenv", () => {
  let tmpDir: string;
  const savedEnv: Record<string, string | undefined> = {};
  const trackedKeys = [
    "FOO",
    "BAR",
    "WITH_QUOTES",
    "WITH_SINGLE",
    "ESCAPED",
    "EXPORTED",
    "WITH_HASH",
    "EMPTY_VALUE",
    "JINA_API_KEY",
    "QMD_EMBED_PROVIDER",
    "QMD_ENV_FILE",
  ];

  beforeEach(() => {
    tmpDir = makeTmpDir();
    for (const k of trackedKeys) {
      savedEnv[k] = process.env[k];
      delete process.env[k];
    }
  });

  afterEach(() => {
    rmSync(tmpDir, { recursive: true, force: true });
    for (const k of trackedKeys) {
      if (savedEnv[k] !== undefined) process.env[k] = savedEnv[k];
      else delete process.env[k];
    }
  });

  test("returns loaded:false when no file is found", () => {
    const result = loadDotenv({ cwd: tmpDir });
    expect(result.loaded).toBe(false);
    expect(result.path).toBeNull();
    expect(result.applied).toBe(0);
  });

  test("loads simple KEY=value pairs", () => {
    writeFileSync(join(tmpDir, ".env"), "FOO=hello\nBAR=world\n");
    const result = loadDotenv({ cwd: tmpDir });
    expect(result.loaded).toBe(true);
    expect(result.applied).toBe(2);
    expect(process.env.FOO).toBe("hello");
    expect(process.env.BAR).toBe("world");
  });

  test("ignores blank lines and # comments", () => {
    writeFileSync(
      join(tmpDir, ".env"),
      [
        "# this is a comment",
        "",
        "FOO=one",
        "    # indented comment",
        "",
        "BAR=two",
      ].join("\n"),
    );
    const result = loadDotenv({ cwd: tmpDir });
    expect(result.applied).toBe(2);
    expect(process.env.FOO).toBe("one");
    expect(process.env.BAR).toBe("two");
  });

  test("strips inline # comments on unquoted values", () => {
    writeFileSync(join(tmpDir, ".env"), "WITH_HASH=hello # trailing comment\n");
    loadDotenv({ cwd: tmpDir });
    expect(process.env.WITH_HASH).toBe("hello");
  });

  test("preserves # inside double-quoted values", () => {
    writeFileSync(join(tmpDir, ".env"), 'WITH_HASH="not # a comment"\n');
    loadDotenv({ cwd: tmpDir });
    expect(process.env.WITH_HASH).toBe("not # a comment");
  });

  test("handles double-quoted values with escape sequences", () => {
    writeFileSync(
      join(tmpDir, ".env"),
      'WITH_QUOTES="hello world"\nESCAPED="line1\\nline2\\t!"\n',
    );
    loadDotenv({ cwd: tmpDir });
    expect(process.env.WITH_QUOTES).toBe("hello world");
    expect(process.env.ESCAPED).toBe("line1\nline2\t!");
  });

  test("handles single-quoted values as raw (no escape interpretation)", () => {
    writeFileSync(join(tmpDir, ".env"), "WITH_SINGLE='raw \\n stays \\n literal'\n");
    loadDotenv({ cwd: tmpDir });
    expect(process.env.WITH_SINGLE).toBe("raw \\n stays \\n literal");
  });

  test("strips the optional `export` prefix", () => {
    writeFileSync(join(tmpDir, ".env"), "export EXPORTED=yes\n");
    loadDotenv({ cwd: tmpDir });
    expect(process.env.EXPORTED).toBe("yes");
  });

  test("accepts empty values", () => {
    writeFileSync(join(tmpDir, ".env"), "EMPTY_VALUE=\n");
    loadDotenv({ cwd: tmpDir });
    expect(process.env.EMPTY_VALUE).toBe("");
  });

  test("rejects lines without a valid identifier", () => {
    writeFileSync(
      join(tmpDir, ".env"),
      ["=no_key", "1STARTS_WITH_DIGIT=bad", "HAS-DASH=bad", "FOO=good"].join("\n"),
    );
    const result = loadDotenv({ cwd: tmpDir });
    expect(result.applied).toBe(1);
    expect(process.env.FOO).toBe("good");
  });

  test("does NOT override existing process.env values by default", () => {
    process.env.FOO = "from_shell";
    writeFileSync(join(tmpDir, ".env"), "FOO=from_file\nBAR=only_in_file\n");
    const result = loadDotenv({ cwd: tmpDir });
    expect(process.env.FOO).toBe("from_shell"); // shell wins
    expect(process.env.BAR).toBe("only_in_file");
    expect(result.applied).toBe(1);
    expect(result.skipped).toBe(1);
  });

  test("override:true replaces existing values", () => {
    process.env.FOO = "from_shell";
    writeFileSync(join(tmpDir, ".env"), "FOO=from_file\n");
    const result = loadDotenv({ cwd: tmpDir, override: true });
    expect(process.env.FOO).toBe("from_file");
    expect(result.applied).toBe(1);
    expect(result.skipped).toBe(0);
  });

  test("QMD_ENV_FILE explicit path takes precedence over walk", () => {
    // Put a decoy .env in the cwd and the real one elsewhere.
    writeFileSync(join(tmpDir, ".env"), "FOO=cwd_file\n");
    const other = join(tmpDir, "custom.env");
    writeFileSync(other, "FOO=explicit_file\n");

    process.env.QMD_ENV_FILE = other;
    const result = loadDotenv({ cwd: tmpDir });
    expect(process.env.FOO).toBe("explicit_file");
    expect(result.path).toBe(other);
  });

  test("walks up the directory tree to find .env", () => {
    writeFileSync(join(tmpDir, ".env"), "FOO=root_file\n");
    const nested = join(tmpDir, "a", "b", "c");
    mkdirSync(nested, { recursive: true });

    const result = loadDotenv({ cwd: nested });
    expect(result.loaded).toBe(true);
    expect(process.env.FOO).toBe("root_file");
  });

  test("stops walking at maxDepth", () => {
    // .env is 6 directories above startDir; default maxDepth is 5 → not found.
    const deep = join(tmpDir, "1", "2", "3", "4", "5", "6", "7");
    mkdirSync(deep, { recursive: true });
    writeFileSync(join(tmpDir, ".env"), "FOO=too_far\n");

    const result = loadDotenv({ cwd: deep, maxDepth: 3 });
    expect(result.loaded).toBe(false);
    expect(process.env.FOO).toBeUndefined();
  });

  test("does not log secrets (loader is quiet on success)", () => {
    writeFileSync(join(tmpDir, ".env"), 'JINA_API_KEY="jina_secretkey123456789abcdef"\n');

    // Capture stderr to verify nothing leaks.
    const writes: string[] = [];
    const originalWrite = process.stderr.write.bind(process.stderr);
    (process.stderr as unknown as { write: unknown }).write = (chunk: unknown) => {
      writes.push(String(chunk));
      return true;
    };

    try {
      const result = loadDotenv({ cwd: tmpDir });
      expect(result.loaded).toBe(true);
      expect(process.env.JINA_API_KEY).toBe("jina_secretkey123456789abcdef");
      // No stderr output at all.
      expect(writes.join("")).toBe("");
    } finally {
      (process.stderr as unknown as { write: typeof originalWrite }).write = originalWrite;
    }
  });

  test("handles BOM at the start of the file", () => {
    writeFileSync(join(tmpDir, ".env"), "\uFEFFFOO=bom_stripped\n");
    loadDotenv({ cwd: tmpDir });
    expect(process.env.FOO).toBe("bom_stripped");
  });

  test("real-world JINA config loads correctly", () => {
    writeFileSync(
      join(tmpDir, ".env"),
      [
        "# My Jina config",
        "QMD_EMBED_PROVIDER=jina",
        "JINA_API_KEY=jina_fakekeyforassertions12345",
        "",
      ].join("\n"),
    );
    loadDotenv({ cwd: tmpDir });
    expect(process.env.QMD_EMBED_PROVIDER).toBe("jina");
    expect(process.env.JINA_API_KEY).toBe("jina_fakekeyforassertions12345");
  });
});
