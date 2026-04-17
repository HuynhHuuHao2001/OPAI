/**
 * jina.test.ts - Unit tests for the Jina AI embedding provider.
 *
 * These tests mock `fetch` so they run offline without touching the real API.
 *
 * Run with: npx vitest run test/jina.test.ts
 */

import { describe, test, expect, beforeEach, afterEach, vi } from "vitest";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { unlinkSync, existsSync } from "node:fs";
import { randomBytes } from "node:crypto";
import {
  JinaEmbedder,
  JinaReranker,
  jinaEmbedderFromEnv,
  jinaRerankerFromEnv,
} from "../src/embedders/jina.js";
import {
  formatQueryForEmbedding,
  formatDocForEmbedding,
  isJinaProvider,
} from "../src/llm.js";
import {
  createStore,
  recordJinaUsage,
  getUsageSnapshot,
  clearJinaUsage,
  getDailyUsage,
  type Store,
} from "../src/store.js";
import { runJinaBench } from "../src/bench/bench-jina.js";

function makeTmpStore(): Store {
  const name = `qmd-jina-test-${randomBytes(6).toString("hex")}.sqlite`;
  return createStore(join(tmpdir(), name));
}

function cleanupStore(store: Store): void {
  try {
    store.close();
  } catch {
    // ignore
  }
  try {
    if (existsSync(store.dbPath)) unlinkSync(store.dbPath);
  } catch {
    // ignore
  }
}

// =============================================================================
// Mock fetch helpers
// =============================================================================

type MockFetchCall = { url: string; init: RequestInit };

function installMockFetch(handler: (call: MockFetchCall) => Response | Promise<Response>) {
  const calls: MockFetchCall[] = [];
  const mock = vi.fn(async (url: string | URL | Request, init?: RequestInit) => {
    const call: MockFetchCall = {
      url: typeof url === "string" ? url : url.toString(),
      init: init ?? {},
    };
    calls.push(call);
    return handler(call);
  });
  vi.stubGlobal("fetch", mock as unknown as typeof fetch);
  return { calls, mock };
}

function jinaResponse(vectors: number[][], model = "jina-embeddings-v3"): Response {
  return new Response(
    JSON.stringify({
      model,
      object: "list",
      usage: { total_tokens: 42, prompt_tokens: 42 },
      data: vectors.map((embedding, index) => ({
        index,
        embedding,
        object: "embedding",
      })),
    }),
    { status: 200, headers: { "content-type": "application/json" } },
  );
}

function jinaRerankResponse(
  scores: number[],
  model = "jina-reranker-v2-base-multilingual",
): Response {
  return new Response(
    JSON.stringify({
      model,
      usage: { total_tokens: 99, prompt_tokens: 99 },
      results: scores.map((relevance_score, index) => ({
        index,
        relevance_score,
      })),
    }),
    { status: 200, headers: { "content-type": "application/json" } },
  );
}

// =============================================================================
// Env var factory
// =============================================================================

describe("jinaEmbedderFromEnv", () => {
  const savedEnv = { ...process.env };
  beforeEach(() => {
    delete process.env.QMD_EMBED_PROVIDER;
    delete process.env.JINA_API_KEY;
    delete process.env.QMD_JINA_API_KEY;
    delete process.env.QMD_JINA_MODEL;
    delete process.env.QMD_JINA_DIMENSION;
  });
  afterEach(() => {
    process.env = { ...savedEnv };
  });

  test("returns null when provider is not jina", () => {
    expect(jinaEmbedderFromEnv()).toBeNull();
    process.env.QMD_EMBED_PROVIDER = "local";
    expect(jinaEmbedderFromEnv()).toBeNull();
  });

  test("throws helpful error when provider=jina but no API key", () => {
    process.env.QMD_EMBED_PROVIDER = "jina";
    expect(() => jinaEmbedderFromEnv()).toThrow(/JINA_API_KEY/);
  });

  test("constructs embedder with defaults", () => {
    process.env.QMD_EMBED_PROVIDER = "jina";
    process.env.JINA_API_KEY = "jina_test_key";
    const e = jinaEmbedderFromEnv();
    expect(e).not.toBeNull();
    expect(e!.model).toBe("jina-embeddings-v3");
    expect(e!.dimensions).toBe(1024);
    expect(e!.modelUri).toBe("jina:jina-embeddings-v3");
  });

  test("honours QMD_JINA_MODEL and QMD_JINA_DIMENSION overrides", () => {
    process.env.QMD_EMBED_PROVIDER = "jina";
    process.env.JINA_API_KEY = "jina_test_key";
    process.env.QMD_JINA_MODEL = "jina-embeddings-v2-base-code";
    process.env.QMD_JINA_DIMENSION = "768";
    const e = jinaEmbedderFromEnv()!;
    expect(e.model).toBe("jina-embeddings-v2-base-code");
    expect(e.dimensions).toBe(768);
    expect(e.modelUri).toBe("jina:jina-embeddings-v2-base-code");
  });

  test("accepts QMD_JINA_API_KEY as an alternative name", () => {
    process.env.QMD_EMBED_PROVIDER = "jina";
    process.env.QMD_JINA_API_KEY = "jina_alt_key";
    expect(jinaEmbedderFromEnv()).not.toBeNull();
  });
});

// =============================================================================
// Embedding calls (mocked fetch)
// =============================================================================

describe("JinaEmbedder.embedBatch", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  test("POSTs to /embeddings with bearer auth and correct payload", async () => {
    const { calls } = installMockFetch(() => jinaResponse([[0.1, 0.2, 0.3]]));
    const embedder = new JinaEmbedder({
      apiKey: "jina_unit_test",
      dimensions: 3,
    });

    const result = await embedder.embedBatch(["hello world"]);
    expect(result).toHaveLength(1);
    expect(result[0]).toEqual([0.1, 0.2, 0.3]);

    expect(calls).toHaveLength(1);
    const call = calls[0]!;
    expect(call.url).toBe("https://api.jina.ai/v1/embeddings");
    expect(call.init.method).toBe("POST");

    const headers = call.init.headers as Record<string, string>;
    expect(headers.Authorization).toBe("Bearer jina_unit_test");
    expect(headers["Content-Type"]).toBe("application/json");

    const body = JSON.parse(call.init.body as string);
    expect(body.model).toBe("jina-embeddings-v3");
    expect(body.task).toBe("retrieval.passage");
    expect(body.dimensions).toBe(3);
    expect(body.input).toEqual(["hello world"]);
  });

  test("uses retrieval.query task when isQuery is set", async () => {
    const { calls } = installMockFetch(() => jinaResponse([[0.1]]));
    const embedder = new JinaEmbedder({ apiKey: "k", dimensions: 1 });
    await embedder.embedBatch(["q"], { isQuery: true });
    const body = JSON.parse(calls[0]!.init.body as string);
    expect(body.task).toBe("retrieval.query");
  });

  test("returns empty array when given empty input", async () => {
    const { calls } = installMockFetch(() => jinaResponse([]));
    const embedder = new JinaEmbedder({ apiKey: "k" });
    const result = await embedder.embedBatch([]);
    expect(result).toEqual([]);
    expect(calls).toHaveLength(0);
  });

  test("splits inputs into batches of batchSize", async () => {
    const { calls } = installMockFetch((call) => {
      const body = JSON.parse(call.init.body as string);
      // Return one vector per input in the batch.
      return jinaResponse(body.input.map(() => [0.5]));
    });
    const embedder = new JinaEmbedder({ apiKey: "k", dimensions: 1, batchSize: 2, concurrency: 1 });
    const result = await embedder.embedBatch(["a", "b", "c", "d", "e"]);
    expect(result).toHaveLength(5);
    expect(result.every((v) => Array.isArray(v))).toBe(true);
    // 5 inputs / batchSize 2 = 3 HTTP calls
    expect(calls).toHaveLength(3);
  });

  test("preserves input order across batches and reordered responses", async () => {
    const { calls } = installMockFetch((call) => {
      const body = JSON.parse(call.init.body as string);
      // Respond with items in reverse index order to verify reordering.
      const items = body.input.map((_: string, i: number) => ({
        index: i,
        embedding: [i],
      }));
      items.reverse();
      return new Response(
        JSON.stringify({ model: "jina-embeddings-v3", object: "list", data: items }),
        { status: 200 },
      );
    });
    const embedder = new JinaEmbedder({ apiKey: "k", dimensions: 1, batchSize: 10 });
    const result = await embedder.embedBatch(["a", "b", "c"]);
    expect(result).toEqual([[0], [1], [2]]);
    expect(calls).toHaveLength(1);
  });

  test("retries on 429 then succeeds", async () => {
    let attempt = 0;
    const { calls } = installMockFetch(() => {
      attempt++;
      if (attempt === 1) {
        return new Response("rate limited", { status: 429, headers: { "retry-after": "0" } });
      }
      return jinaResponse([[1, 2]]);
    });
    const embedder = new JinaEmbedder({
      apiKey: "k",
      dimensions: 2,
      maxRetries: 2,
    });
    const result = await embedder.embedBatch(["hi"]);
    expect(result).toEqual([[1, 2]]);
    expect(calls).toHaveLength(2);
  });

  test("retries on 5xx then succeeds", async () => {
    let attempt = 0;
    installMockFetch(() => {
      attempt++;
      if (attempt < 2) return new Response("boom", { status: 503 });
      return jinaResponse([[9]]);
    });
    const embedder = new JinaEmbedder({ apiKey: "k", dimensions: 1, maxRetries: 3 });
    const result = await embedder.embedBatch(["x"]);
    expect(result).toEqual([[9]]);
    expect(attempt).toBe(2);
  });

  test("leaves slots null when a batch fails permanently", async () => {
    // Batch size 1 + 2 inputs → 2 HTTP calls.
    // First call succeeds, second fails with a non-retryable 400.
    let attempt = 0;
    installMockFetch(() => {
      attempt++;
      if (attempt === 1) return jinaResponse([[1]]);
      return new Response(JSON.stringify({ detail: "bad input" }), { status: 400 });
    });
    const embedder = new JinaEmbedder({
      apiKey: "k",
      dimensions: 1,
      batchSize: 1,
      concurrency: 1,
      maxRetries: 0,
    });
    const result = await embedder.embedBatch(["good", "bad"]);
    expect(result).toEqual([[1], null]);
  });

  test("fails after maxRetries exhausted", async () => {
    installMockFetch(() => new Response("still down", { status: 500 }));
    const embedder = new JinaEmbedder({ apiKey: "k", maxRetries: 1, batchSize: 1 });
    const result = await embedder.embedBatch(["x"]);
    // Batch errors leave slots null — does not throw.
    expect(result).toEqual([null]);
  });
});

// =============================================================================
// Formatter integration
// =============================================================================

describe("format helpers with Jina URI", () => {
  test("isJinaProvider matches jina:* URIs", () => {
    expect(isJinaProvider("jina:jina-embeddings-v3")).toBe(true);
    expect(isJinaProvider("jina:foo")).toBe(true);
    expect(isJinaProvider("hf:ggml-org/embeddinggemma-300M-GGUF/embeddinggemma-300M-Q8_0.gguf")).toBe(false);
    expect(isJinaProvider("")).toBe(false);
  });

  test("formatQueryForEmbedding returns raw text for Jina provider", () => {
    const out = formatQueryForEmbedding("vietnamese food", "jina:jina-embeddings-v3");
    expect(out).toBe("vietnamese food");
  });

  test("formatDocForEmbedding prepends title but skips synthetic prefix for Jina", () => {
    const out = formatDocForEmbedding("content here", "My Title", "jina:jina-embeddings-v3");
    expect(out).toBe("My Title\ncontent here");
    const noTitle = formatDocForEmbedding("just text", undefined, "jina:jina-embeddings-v3");
    expect(noTitle).toBe("just text");
  });

  test("formatQueryForEmbedding still wraps for embeddinggemma", () => {
    const out = formatQueryForEmbedding("hello", "hf:ggml-org/embeddinggemma-300M-GGUF/embeddinggemma-300M-Q8_0.gguf");
    expect(out).toContain("task: search result");
  });
});

// =============================================================================
// JinaReranker
// =============================================================================

describe("jinaRerankerFromEnv", () => {
  const savedEnv = { ...process.env };
  beforeEach(() => {
    delete process.env.QMD_RERANK_PROVIDER;
    delete process.env.JINA_API_KEY;
    delete process.env.QMD_JINA_API_KEY;
    delete process.env.QMD_JINA_RERANK_MODEL;
  });
  afterEach(() => {
    process.env = { ...savedEnv };
  });

  test("returns null when rerank provider is not jina", () => {
    expect(jinaRerankerFromEnv()).toBeNull();
    process.env.QMD_RERANK_PROVIDER = "local";
    expect(jinaRerankerFromEnv()).toBeNull();
  });

  test("throws helpful error when provider=jina but no API key", () => {
    process.env.QMD_RERANK_PROVIDER = "jina";
    expect(() => jinaRerankerFromEnv()).toThrow(/JINA_API_KEY/);
  });

  test("constructs reranker with defaults", () => {
    process.env.QMD_RERANK_PROVIDER = "jina";
    process.env.JINA_API_KEY = "k";
    const r = jinaRerankerFromEnv();
    expect(r).not.toBeNull();
    expect(r!.model).toBe("jina-reranker-v2-base-multilingual");
    expect(r!.modelUri).toBe("jina:jina-reranker-v2-base-multilingual");
  });

  test("honours QMD_JINA_RERANK_MODEL override", () => {
    process.env.QMD_RERANK_PROVIDER = "jina";
    process.env.JINA_API_KEY = "k";
    process.env.QMD_JINA_RERANK_MODEL = "jina-reranker-v2-other";
    const r = jinaRerankerFromEnv()!;
    expect(r.model).toBe("jina-reranker-v2-other");
  });
});

describe("JinaReranker.rerank", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  test("POSTs to /rerank with correct payload", async () => {
    const { calls } = installMockFetch(() => jinaRerankResponse([0.9, 0.4, 0.1]));
    const reranker = new JinaReranker({ apiKey: "k" });

    const docs = ["alpha doc", "beta doc", "gamma doc"];
    const results = await reranker.rerank("alpha query", docs);

    expect(results).toHaveLength(3);
    expect(calls).toHaveLength(1);
    const call = calls[0]!;
    expect(call.url).toBe("https://api.jina.ai/v1/rerank");
    expect(call.init.method).toBe("POST");
    const headers = call.init.headers as Record<string, string>;
    expect(headers.Authorization).toBe("Bearer k");

    const body = JSON.parse(call.init.body as string);
    expect(body.model).toBe("jina-reranker-v2-base-multilingual");
    expect(body.query).toBe("alpha query");
    expect(body.documents).toEqual(docs);
    expect(body.return_documents).toBe(false);
  });

  test("returns results sorted by descending score", async () => {
    // Server returns scores out of order; reranker must re-sort.
    installMockFetch(() =>
      new Response(
        JSON.stringify({
          model: "jina-reranker-v2-base-multilingual",
          usage: { total_tokens: 10 },
          results: [
            { index: 1, relevance_score: 0.5 },
            { index: 0, relevance_score: 0.9 },
            { index: 2, relevance_score: 0.2 },
          ],
        }),
        { status: 200 },
      ),
    );
    const reranker = new JinaReranker({ apiKey: "k" });
    const results = await reranker.rerank("q", ["a", "b", "c"]);

    expect(results.map((r) => r.index)).toEqual([0, 1, 2]);
    expect(results.map((r) => r.score)).toEqual([0.9, 0.5, 0.2]);
  });

  test("returns empty array for empty input", async () => {
    const { calls } = installMockFetch(() => jinaRerankResponse([]));
    const reranker = new JinaReranker({ apiKey: "k" });
    const results = await reranker.rerank("q", []);
    expect(results).toEqual([]);
    expect(calls).toHaveLength(0);
  });

  test("retries on 429", async () => {
    let attempt = 0;
    installMockFetch(() => {
      attempt++;
      if (attempt === 1) return new Response("rate", { status: 429, headers: { "retry-after": "0" } });
      return jinaRerankResponse([0.5]);
    });
    const reranker = new JinaReranker({ apiKey: "k", maxRetries: 2 });
    const results = await reranker.rerank("q", ["only"]);
    expect(results).toEqual([{ index: 0, score: 0.5 }]);
    expect(attempt).toBe(2);
  });

  test("throws after max retries on 5xx", async () => {
    installMockFetch(() => new Response("down", { status: 500 }));
    const reranker = new JinaReranker({ apiKey: "k", maxRetries: 1 });
    await expect(reranker.rerank("q", ["doc"])).rejects.toThrow(/500/);
  });
});

// =============================================================================
// Usage reporter
// =============================================================================

describe("usage reporter callback", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  test("JinaEmbedder reports tokens after successful embed", async () => {
    installMockFetch(() => jinaResponse([[0.1, 0.2]]));
    const events: { operation: string; totalTokens: number }[] = [];
    const embedder = new JinaEmbedder({
      apiKey: "k",
      dimensions: 2,
      usageReporter: (e) =>
        events.push({ operation: e.operation, totalTokens: e.totalTokens }),
    });
    await embedder.embedBatch(["doc"]);
    expect(events).toEqual([{ operation: "embed_passage", totalTokens: 42 }]);
  });

  test("JinaEmbedder reports embed_query for query inputs", async () => {
    installMockFetch(() => jinaResponse([[0.1]]));
    const events: string[] = [];
    const embedder = new JinaEmbedder({
      apiKey: "k",
      dimensions: 1,
      usageReporter: (e) => events.push(e.operation),
    });
    await embedder.embedBatch(["q"], { isQuery: true });
    expect(events).toEqual(["embed_query"]);
  });

  test("JinaReranker reports tokens with operation=rerank", async () => {
    installMockFetch(() => jinaRerankResponse([0.5]));
    const events: { operation: string; totalTokens: number }[] = [];
    const reranker = new JinaReranker({
      apiKey: "k",
      usageReporter: (e) =>
        events.push({ operation: e.operation, totalTokens: e.totalTokens }),
    });
    await reranker.rerank("q", ["doc"]);
    expect(events).toEqual([{ operation: "rerank", totalTokens: 99 }]);
  });

  test("reporter errors do not break the request path", async () => {
    installMockFetch(() => jinaResponse([[1]]));
    const embedder = new JinaEmbedder({
      apiKey: "k",
      dimensions: 1,
      usageReporter: () => {
        throw new Error("reporter explosion");
      },
    });
    const result = await embedder.embedBatch(["x"]);
    expect(result).toEqual([[1]]);
  });

  test("setUsageReporter replaces the reporter after construction", async () => {
    installMockFetch(() => jinaResponse([[1]]));
    const events: number[] = [];
    const embedder = new JinaEmbedder({ apiKey: "k", dimensions: 1 });
    embedder.setUsageReporter((e) => events.push(e.totalTokens));
    await embedder.embedBatch(["x"]);
    expect(events).toEqual([42]);
    embedder.setUsageReporter(null);
    await embedder.embedBatch(["x"]);
    expect(events).toEqual([42]); // unchanged
  });
});

// =============================================================================
// Usage snapshot + quota
// =============================================================================

describe("getUsageSnapshot", () => {
  let store: Store;

  beforeEach(() => {
    store = makeTmpStore();
  });
  afterEach(() => {
    cleanupStore(store);
  });

  /** Seed events using a fixed "now" so window boundaries are deterministic. */
  function seedAt(now: Date, offsets: Array<{ offsetMs: number; operation: string; tokens: number; model?: string }>): void {
    for (const e of offsets) {
      recordJinaUsage(store.db, {
        operation: e.operation,
        model: e.model ?? "jina-embeddings-v3",
        totalTokens: e.tokens,
        at: new Date(now.getTime() - e.offsetMs).toISOString(),
      });
    }
  }

  test("returns zero totals and null quota on empty DB", () => {
    const snap = getUsageSnapshot(store.db);
    expect(snap.totals).toEqual({ last24h: 0, last7d: 0, last30d: 0, allTime: 0 });
    expect(snap.byOperation).toEqual([]);
    expect(snap.quota).toBeNull();
  });

  test("rolling windows classify events correctly", () => {
    const now = new Date("2026-04-08T12:00:00Z");
    seedAt(now, [
      { offsetMs: 2 * 60 * 60 * 1000, operation: "embed_passage", tokens: 100 },      // 2h ago → in 24h
      { offsetMs: 23 * 60 * 60 * 1000, operation: "embed_passage", tokens: 200 },     // 23h ago → in 24h
      { offsetMs: 3 * 24 * 60 * 60 * 1000, operation: "embed_query", tokens: 50 },    // 3d ago → in 7d
      { offsetMs: 15 * 24 * 60 * 60 * 1000, operation: "rerank", tokens: 300 },       // 15d ago → in 30d
      { offsetMs: 60 * 24 * 60 * 60 * 1000, operation: "rerank", tokens: 1000 },      // 60d ago → only all-time
    ]);

    const snap = getUsageSnapshot(store.db, { now });

    expect(snap.totals.last24h).toBe(300);            // 100 + 200
    expect(snap.totals.last7d).toBe(350);             // + 50
    expect(snap.totals.last30d).toBe(650);            // + 300
    expect(snap.totals.allTime).toBe(1650);           // + 1000
  });

  test("by_operation summary is sorted by tokens desc", () => {
    const now = new Date("2026-04-08T12:00:00Z");
    seedAt(now, [
      { offsetMs: 1000, operation: "embed_passage", tokens: 500 },
      { offsetMs: 1000, operation: "rerank", tokens: 100 },
      { offsetMs: 1000, operation: "embed_query", tokens: 50 },
    ]);

    const snap = getUsageSnapshot(store.db, { now });
    expect(snap.byOperation.map((r) => r.operation)).toEqual([
      "embed_passage",
      "rerank",
      "embed_query",
    ]);
    expect(snap.byOperation[0]!.totalTokens).toBe(500);
  });

  test("quota severity transitions: ok → warn → critical → over", () => {
    const now = new Date("2026-04-08T12:00:00Z");

    // Seed exactly 500 tokens in the 30d window.
    seedAt(now, [{ offsetMs: 1000, operation: "embed_passage", tokens: 500 }]);

    const ok = getUsageSnapshot(store.db, { now, quotaLimit: 10_000, quotaWindow: "30d" });
    expect(ok.quota!.severity).toBe("ok");          // 5% used, below 80% warn

    const warn = getUsageSnapshot(store.db, { now, quotaLimit: 600, quotaWindow: "30d" });
    expect(warn.quota!.severity).toBe("warn");      // 83% used

    const critical = getUsageSnapshot(store.db, { now, quotaLimit: 520, quotaWindow: "30d" });
    expect(critical.quota!.severity).toBe("critical"); // 96% used

    const over = getUsageSnapshot(store.db, { now, quotaLimit: 400, quotaWindow: "30d" });
    expect(over.quota!.severity).toBe("over");      // 125% used
    expect(over.quota!.remaining).toBe(-100);
  });

  test("custom warnFraction shifts the warn threshold", () => {
    const now = new Date("2026-04-08T12:00:00Z");
    seedAt(now, [{ offsetMs: 1000, operation: "embed_passage", tokens: 600 }]);

    // 60% usage; default 80% warn → ok
    const defaultWarn = getUsageSnapshot(store.db, { now, quotaLimit: 1000, quotaWindow: "30d" });
    expect(defaultWarn.quota!.severity).toBe("ok");

    // With 50% warn threshold → warn
    const tightWarn = getUsageSnapshot(store.db, {
      now,
      quotaLimit: 1000,
      quotaWindow: "30d",
      warnFraction: 0.5,
    });
    expect(tightWarn.quota!.severity).toBe("warn");
  });

  test("quota window selects the right rolling total", () => {
    const now = new Date("2026-04-08T12:00:00Z");
    seedAt(now, [
      { offsetMs: 12 * 60 * 60 * 1000, operation: "embed_passage", tokens: 100 },   // in 24h
      { offsetMs: 5 * 24 * 60 * 60 * 1000, operation: "embed_passage", tokens: 200 }, // in 7d, not 24h
    ]);

    const snap24h = getUsageSnapshot(store.db, {
      now,
      quotaLimit: 1000,
      quotaWindow: "24h",
    });
    expect(snap24h.quota!.used).toBe(100);

    const snap7d = getUsageSnapshot(store.db, {
      now,
      quotaLimit: 1000,
      quotaWindow: "7d",
    });
    expect(snap7d.quota!.used).toBe(300);
  });

  test("clearJinaUsage removes all events", () => {
    const now = new Date("2026-04-08T12:00:00Z");
    seedAt(now, [
      { offsetMs: 1000, operation: "embed_passage", tokens: 500 },
      { offsetMs: 1000, operation: "rerank", tokens: 100 },
    ]);

    const before = getUsageSnapshot(store.db, { now });
    expect(before.totals.allTime).toBe(600);

    const removed = clearJinaUsage(store.db);
    expect(removed).toBe(2);

    const after = getUsageSnapshot(store.db, { now });
    expect(after.totals.allTime).toBe(0);
  });
});

// =============================================================================
// Bench jina
// =============================================================================

describe("runJinaBench (mocked API)", () => {
  const savedEnv = { ...process.env };

  beforeEach(() => {
    // The bench exercises LlamaCpp.embedBatch which throws under CI mode.
    // We're running entirely against a mocked Jina API, so drop the CI
    // guard for the scope of these tests.
    delete process.env.CI;
    // Mock fetch to return deterministic responses for both endpoints.
    const mock = vi.fn(async (url: string | URL | Request, init?: RequestInit) => {
      const u = url.toString();
      const body = init?.body ? JSON.parse(init.body as string) : {};
      if (u.includes("/embeddings")) {
        const inputs = body.input as string[];
        return new Response(
          JSON.stringify({
            model: body.model,
            object: "list",
            usage: { total_tokens: inputs.length * 50 },
            data: inputs.map((_: string, i: number) => ({
              index: i,
              embedding: new Array(body.dimensions).fill(0.1),
              object: "embedding",
            })),
          }),
          { status: 200 },
        );
      }
      if (u.includes("/rerank")) {
        const docs = body.documents as string[];
        return new Response(
          JSON.stringify({
            model: body.model,
            usage: { total_tokens: docs.length * 25 },
            results: docs.map((_: string, i: number) => ({
              index: i,
              relevance_score: 1 / (i + 1),
            })),
          }),
          { status: 200 },
        );
      }
      return new Response("not found", { status: 404 });
    });
    vi.stubGlobal("fetch", mock as unknown as typeof fetch);
    process.env.JINA_API_KEY = "test_bench_key";
  });

  afterEach(() => {
    vi.unstubAllGlobals();
    process.env = { ...savedEnv };
  });

  test("runs jina-only bench and returns structured report", async () => {
    const report = await runJinaBench({
      size: 5,
      docLen: 100,
      provider: "jina",
      singleSamples: 3,
    });

    expect(report.schema).toBe("qmd.bench.jina.v1");
    expect(report.config).toEqual({
      size: 5,
      docLen: 100,
      singleSamples: 3,
      runs: 1,
      skipRerank: false,
      skipSingle: false,
    });
    expect(report.providers).toHaveLength(1);
    expect(report.providers[0]!.provider).toBe("jina");
    expect(report.providers[0]!.modelUri).toBe("jina:jina-embeddings-v3");
    expect(report.providers[0]!.stages.map((s) => s.stage)).toEqual([
      "embed_single",
      "embed_batch",
      "rerank",
    ]);
    // All stages should report ok with mocked API.
    for (const stage of report.providers[0]!.stages) {
      expect(stage.ok).toBe(true);
      expect(stage.medianMs).toBeGreaterThanOrEqual(0);
    }
  });

  test("skip-rerank and skip-single remove stages from the report", async () => {
    const report = await runJinaBench({
      size: 3,
      docLen: 50,
      provider: "jina",
      skipRerank: true,
      skipSingle: true,
    });
    const stages = report.providers[0]!.stages.map((s) => s.stage);
    expect(stages).toEqual(["embed_batch"]);
  });

  test("jina provider requires API key — throws with clear message", async () => {
    delete process.env.JINA_API_KEY;
    delete process.env.QMD_JINA_API_KEY;
    await expect(
      runJinaBench({ size: 3, provider: "jina", skipSingle: true, skipRerank: true }),
    ).rejects.toThrow(/JINA_API_KEY/);
  });

  test("embed_single throughput is derived from median latency", async () => {
    const report = await runJinaBench({
      size: 2,
      docLen: 20,
      provider: "jina",
      singleSamples: 3,
      skipRerank: true,
    });
    const single = report.providers[0]!.stages.find((s) => s.stage === "embed_single")!;
    // throughput = 1000 / medianMs
    if (single.medianMs > 0) {
      expect(single.throughputPerSec).toBeCloseTo(1000 / single.medianMs, 3);
    }
  });

  test("--runs multiplies batch/rerank samples across runs", async () => {
    const report = await runJinaBench({
      size: 3,
      docLen: 50,
      provider: "jina",
      runs: 4,
      singleSamples: 2,
      skipRerank: false,
      skipSingle: false,
    });

    expect(report.config.runs).toBe(4);

    const single = report.providers[0]!.stages.find((s) => s.stage === "embed_single")!;
    const batch = report.providers[0]!.stages.find((s) => s.stage === "embed_batch")!;
    const rerank = report.providers[0]!.stages.find((s) => s.stage === "rerank")!;

    // embed_single: 2 samples × 4 runs = 8 latencies
    expect(single.latenciesMs).toHaveLength(8);
    expect(single.runs).toBe(4);

    // embed_batch: 1 sample per run = 4 latencies, items = 3 × 4 = 12
    expect(batch.latenciesMs).toHaveLength(4);
    expect(batch.items).toBe(12);

    // rerank: 1 sample per run = 4 latencies
    expect(rerank.latenciesMs).toHaveLength(4);
  });

  test("stddev is computed across samples (multiple runs)", async () => {
    // Inject variable response times via the mock so stddev > 0.
    vi.unstubAllGlobals();
    let callCount = 0;
    vi.stubGlobal(
      "fetch",
      vi.fn(async (url: string | URL | Request, init?: RequestInit) => {
        const body = init?.body ? JSON.parse(init.body as string) : {};
        const inputs = (body.input ?? body.documents) as string[];
        // Vary latency deterministically per call to exercise stddev math.
        callCount++;
        await new Promise((r) => setTimeout(r, callCount % 3 === 0 ? 5 : 1));
        return new Response(
          JSON.stringify(
            body.query !== undefined
              ? {
                  model: body.model,
                  usage: { total_tokens: 10 },
                  results: inputs.map((_, i) => ({ index: i, relevance_score: 0.5 })),
                }
              : {
                  model: body.model,
                  object: "list",
                  usage: { total_tokens: 10 },
                  data: inputs.map((_, i) => ({
                    index: i,
                    embedding: new Array(body.dimensions ?? 1).fill(0.1),
                    object: "embedding",
                  })),
                },
          ),
          { status: 200 },
        );
      }) as unknown as typeof fetch,
    );

    const report = await runJinaBench({
      size: 2,
      docLen: 20,
      provider: "jina",
      runs: 5,
      skipSingle: true,
      skipRerank: true,
    });
    const batch = report.providers[0]!.stages.find((s) => s.stage === "embed_batch")!;
    expect(batch.runs).toBe(5);
    expect(batch.latenciesMs).toHaveLength(5);
    expect(batch.stddevMs).toBeGreaterThan(0);
    // Min <= median <= max sanity check.
    expect(batch.minMs).toBeLessThanOrEqual(batch.medianMs);
    expect(batch.medianMs).toBeLessThanOrEqual(batch.maxMs);
  });
});

// =============================================================================
// Daily usage (histogram data)
// =============================================================================

describe("getDailyUsage", () => {
  let store: Store;

  beforeEach(() => {
    store = makeTmpStore();
  });
  afterEach(() => {
    cleanupStore(store);
  });

  test("returns zero-filled buckets on empty DB", () => {
    const endAt = new Date("2026-04-08T12:00:00Z");
    const buckets = getDailyUsage(store.db, { days: 7, endAt });
    expect(buckets).toHaveLength(7);
    for (const b of buckets) {
      expect(b.totalTokens).toBe(0);
    }
    // Dates should be contiguous, one per UTC day, ending at endAt.
    expect(buckets[6]!.date).toBe("2026-04-08");
    expect(buckets[0]!.date).toBe("2026-04-02");
  });

  test("aggregates tokens by UTC day", () => {
    const endAt = new Date("2026-04-08T12:00:00Z");
    // Two events on 2026-04-07 and one on 2026-04-08.
    recordJinaUsage(store.db, {
      operation: "embed_passage",
      model: "m",
      totalTokens: 100,
      at: "2026-04-07T03:00:00Z",
    });
    recordJinaUsage(store.db, {
      operation: "embed_passage",
      model: "m",
      totalTokens: 250,
      at: "2026-04-07T23:00:00Z",
    });
    recordJinaUsage(store.db, {
      operation: "rerank",
      model: "m",
      totalTokens: 50,
      at: "2026-04-08T01:00:00Z",
    });

    const buckets = getDailyUsage(store.db, { days: 7, endAt });
    const byDate = new Map(buckets.map((b) => [b.date, b.totalTokens]));
    expect(byDate.get("2026-04-07")).toBe(350);
    expect(byDate.get("2026-04-08")).toBe(50);
    // Other days remain zero.
    expect(byDate.get("2026-04-02")).toBe(0);
  });

  test("events outside the window are excluded", () => {
    const endAt = new Date("2026-04-08T12:00:00Z");
    // Event 10 days ago — outside 7-day window.
    recordJinaUsage(store.db, {
      operation: "embed_passage",
      model: "m",
      totalTokens: 999,
      at: "2026-03-29T12:00:00Z",
    });
    const buckets = getDailyUsage(store.db, { days: 7, endAt });
    const total = buckets.reduce((sum, b) => sum + b.totalTokens, 0);
    expect(total).toBe(0);
  });

  test("days parameter controls window width", () => {
    const endAt = new Date("2026-04-08T12:00:00Z");
    expect(getDailyUsage(store.db, { days: 1, endAt })).toHaveLength(1);
    expect(getDailyUsage(store.db, { days: 14, endAt })).toHaveLength(14);
    expect(getDailyUsage(store.db, { days: 30, endAt })).toHaveLength(30);
  });

  test("clamps days to at least 1", () => {
    const endAt = new Date("2026-04-08T12:00:00Z");
    expect(getDailyUsage(store.db, { days: 0, endAt })).toHaveLength(1);
    expect(getDailyUsage(store.db, { days: -5, endAt })).toHaveLength(1);
  });
});
