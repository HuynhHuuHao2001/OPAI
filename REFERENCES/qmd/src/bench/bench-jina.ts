/**
 * bench-jina.ts - Latency + throughput benchmark for Jina vs local embedding.
 *
 * Runs a reproducible workload against the currently-configured embed and
 * rerank backends and prints a comparison. Designed to answer:
 *
 *   "Is switching to Jina actually faster *for my machine and my network*?"
 *
 * Usage from the CLI:
 *
 *   qmd bench jina                              # both providers, 50 docs
 *   qmd bench jina --size 200                   # more docs
 *   qmd bench jina --provider jina              # remote only
 *   qmd bench jina --provider local             # local only
 *   qmd bench jina --skip-rerank                # skip rerank stage
 *   qmd bench jina --json                       # machine-readable output
 *
 * IMPORTANT: the Jina path calls the real API and consumes tokens. The
 * default workload is kept small (~50 docs × ~500 chars ≈ 8k-10k tokens)
 * so a dry run costs well under a cent on typical plans.
 */

import { LlamaCpp, type RerankDocument } from "../llm.js";

// =============================================================================
// Types
// =============================================================================

export type BenchProviderChoice = "local" | "jina" | "both";

export type BenchJinaOptions = {
  /** Number of synthetic documents to embed / rerank. Default: 50. */
  size?: number;
  /** Approximate characters per document. Default: 500. */
  docLen?: number;
  /** Which provider(s) to test. Default: 'both'. */
  provider?: BenchProviderChoice;
  /** Skip the rerank stage. Default: false. */
  skipRerank?: boolean;
  /** Skip single-embed latency measurement. Default: false. */
  skipSingle?: boolean;
  /** Number of single-embed samples to compute median latency. Default: 5. */
  singleSamples?: number;
  /**
   * Repeat the full workload this many times to reduce noise. Each stage's
   * samples are accumulated across runs before computing median/stddev.
   * Default: 1.
   */
  runs?: number;
  /** Emit JSON instead of a human-readable table. Default: false. */
  json?: boolean;
  /** Jina API key (used only when provider includes 'jina'). Required if env var isn't set. */
  jinaApiKey?: string;
};

export type BenchStageResult = {
  stage: "embed_single" | "embed_batch" | "rerank";
  /** All samples in milliseconds, flattened across `runs`. */
  latenciesMs: number[];
  medianMs: number;
  /** Arithmetic mean across all samples. */
  meanMs: number;
  /** Sample standard deviation (n-1 denominator). 0 when < 2 samples. */
  stddevMs: number;
  p50Ms: number;
  p95Ms: number;
  /** Minimum observed latency. */
  minMs: number;
  /** Maximum observed latency. */
  maxMs: number;
  /** Total wall-clock time across all samples (ms). */
  totalMs: number;
  /**
   * Estimated throughput (items/second).
   *  - embed_single: 1000 / median
   *  - embed_batch / rerank: total_items_processed / (total_elapsed / 1000)
   */
  throughputPerSec: number;
  /** Total items processed across all runs. */
  items: number;
  /** Number of runs contributing samples to this stage. */
  runs: number;
  /** Whether the stage completed successfully. */
  ok: boolean;
  /** Error message if the stage failed. */
  error?: string;
};

export type BenchProviderReport = {
  provider: "local" | "jina";
  /** Human label (e.g. "local (embeddinggemma)" or "jina (jina-embeddings-v3)"). */
  label: string;
  modelUri: string;
  stages: BenchStageResult[];
  /** Total wall-clock for the full run (ms). */
  totalMs: number;
};

export type BenchReport = {
  schema: "qmd.bench.jina.v1";
  generatedAt: string;
  config: {
    size: number;
    docLen: number;
    singleSamples: number;
    runs: number;
    skipRerank: boolean;
    skipSingle: boolean;
  };
  providers: BenchProviderReport[];
  /** Null when only one provider ran. */
  comparison?: {
    stage: BenchStageResult["stage"];
    localMs: number;
    jinaMs: number;
    speedup: number; // local / jina (>1 means jina is faster)
    winner: "local" | "jina" | "tie";
  }[];
};

// =============================================================================
// Synthetic workload generator
// =============================================================================

/**
 * Generate a deterministic synthetic document set. Mix of English prose,
 * technical jargon, code-like tokens, and some punctuation so the tokenizer
 * has a realistic distribution. Not random — same inputs produce same
 * outputs across runs so comparisons are reproducible.
 */
function generateDocs(size: number, docLen: number): RerankDocument[] {
  const vocab = [
    // Short common English
    "the quick brown fox jumps over the lazy dog",
    "search algorithms can be optimised using better data structures",
    "embedding models map text to dense vector representations",
    "hybrid retrieval combines lexical and semantic signals",
    "reranking cross-encoder models deliver precision at top-k",
    // Technical
    "async function fetchData(url) { return await fetch(url); }",
    "CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT NOT NULL)",
    "docker run -it --rm -v $(pwd):/workspace alpine sh",
    "const result = arr.filter(x => x > 0).map(x => x * 2).reduce((a, b) => a + b, 0)",
    // Vietnamese
    "tìm kiếm ngữ nghĩa kết hợp với từ khóa giúp tăng chất lượng kết quả",
    "embedding là cách biểu diễn văn bản dưới dạng véc tơ có nhiều chiều",
    "cơ sở dữ liệu véc tơ cho phép truy vấn tương đồng theo khoảng cách cosine",
  ];

  const docs: RerankDocument[] = [];
  for (let i = 0; i < size; i++) {
    // Build a doc of roughly docLen characters by repeating / interleaving vocab.
    const parts: string[] = [];
    let total = 0;
    let cursor = i;
    while (total < docLen) {
      const line = vocab[cursor % vocab.length]!;
      parts.push(line);
      total += line.length + 1;
      cursor++;
    }
    const text = parts.join(" ").slice(0, docLen);
    docs.push({
      file: `synth/doc-${String(i).padStart(4, "0")}.md`,
      title: `Synthetic Doc ${i}`,
      text,
    });
  }
  return docs;
}

// =============================================================================
// Timing helpers
// =============================================================================

function percentile(sorted: number[], p: number): number {
  if (sorted.length === 0) return 0;
  if (sorted.length === 1) return sorted[0]!;
  const idx = Math.min(sorted.length - 1, Math.floor((p / 100) * sorted.length));
  return sorted[idx]!;
}

/** Sample standard deviation (n-1). Returns 0 when < 2 samples. */
function stddev(samples: number[]): number {
  if (samples.length < 2) return 0;
  const mean = samples.reduce((a, b) => a + b, 0) / samples.length;
  const variance =
    samples.reduce((acc, x) => acc + (x - mean) ** 2, 0) / (samples.length - 1);
  return Math.sqrt(variance);
}

/**
 * Aggregate a set of latency samples (collected across `runs` iterations)
 * into a single stage result. For single-embed the throughput is computed
 * from the median; for batch/rerank it's items/sec across total wall time.
 */
function summariseSamples(
  samplesMs: number[],
  totalItems: number,
  runs: number,
  stage: BenchStageResult["stage"],
): BenchStageResult {
  const sorted = [...samplesMs].sort((a, b) => a - b);
  const total = samplesMs.reduce((a, b) => a + b, 0);
  const mean = samplesMs.length > 0 ? total / samplesMs.length : 0;
  const median = percentile(sorted, 50);
  const throughputPerSec =
    stage === "embed_single"
      ? median > 0 ? 1000 / median : 0
      : total > 0 ? (totalItems * 1000) / total : 0;
  return {
    stage,
    latenciesMs: samplesMs,
    medianMs: median,
    meanMs: mean,
    stddevMs: stddev(samplesMs),
    p50Ms: median,
    p95Ms: percentile(sorted, 95),
    minMs: sorted.length > 0 ? sorted[0]! : 0,
    maxMs: sorted.length > 0 ? sorted[sorted.length - 1]! : 0,
    totalMs: total,
    throughputPerSec,
    items: totalItems,
    runs,
    ok: true,
  };
}

function failedStage(
  stage: BenchStageResult["stage"],
  items: number,
  runs: number,
  error: string,
): BenchStageResult {
  return {
    stage,
    latenciesMs: [],
    medianMs: 0,
    meanMs: 0,
    stddevMs: 0,
    p50Ms: 0,
    p95Ms: 0,
    minMs: 0,
    maxMs: 0,
    totalMs: 0,
    throughputPerSec: 0,
    items,
    runs,
    ok: false,
    error,
  };
}

// =============================================================================
// Single-provider runner
// =============================================================================

async function runSingleProvider(
  provider: "local" | "jina",
  llm: LlamaCpp,
  docs: RerankDocument[],
  options: Required<Pick<BenchJinaOptions, "singleSamples" | "skipRerank" | "skipSingle" | "runs">>,
): Promise<BenchProviderReport> {
  const label = provider === "jina" ? `jina (${llm.embedModelName.replace(/^jina:/, "")})` : "local (node-llama-cpp)";
  const startWall = Date.now();

  // Warm up the backend once so model loading / connection setup cost doesn't
  // pollute the first measurement. Reused across all runs.
  try {
    await llm.embed("warmup: this is a short priming call");
  } catch {
    // If warmup fails the stage below will capture the error.
  }

  // Accumulators for each stage. Samples collected across all runs are
  // flattened into a single distribution for summary statistics.
  const singleSamples: number[] = [];
  let singleError: string | null = null;

  const batchSamples: number[] = [];
  let batchItems = 0;
  let batchError: string | null = null;

  const rerankSamples: number[] = [];
  let rerankItems = 0;
  let rerankError: string | null = null;

  const singleDoc = docs[0]?.text ?? "short priming text";
  const query = "How do hybrid retrieval systems combine lexical and semantic signals?";

  for (let runIdx = 0; runIdx < options.runs; runIdx++) {
    // Stage 1: single-embed latency — N samples per run
    if (!options.skipSingle && !singleError) {
      for (let i = 0; i < options.singleSamples; i++) {
        const t0 = performance.now();
        try {
          const res = await llm.embed(singleDoc);
          if (!res) {
            singleError = "embed returned null";
            break;
          }
          singleSamples.push(performance.now() - t0);
        } catch (err) {
          singleError = err instanceof Error ? err.message : String(err);
          break;
        }
      }
    }

    // Stage 2: batch-embed — 1 sample per run (all docs in one call)
    if (!batchError) {
      const texts = docs.map((d) => d.text);
      const t0 = performance.now();
      try {
        const results = await llm.embedBatch(texts);
        const elapsed = performance.now() - t0;
        const successes = results.filter((r) => r !== null).length;
        if (successes === 0) {
          batchError = "all batch items returned null";
        } else {
          batchSamples.push(elapsed);
          batchItems += successes;
        }
      } catch (err) {
        batchError = err instanceof Error ? err.message : String(err);
      }
    }

    // Stage 3: rerank — 1 sample per run
    if (!options.skipRerank && !rerankError) {
      const t0 = performance.now();
      try {
        const res = await llm.rerank(query, docs);
        const elapsed = performance.now() - t0;
        rerankSamples.push(elapsed);
        rerankItems += res.results.length;
      } catch (err) {
        rerankError = err instanceof Error ? err.message : String(err);
      }
    }
  }

  const stages: BenchStageResult[] = [];

  if (!options.skipSingle) {
    stages.push(
      singleError
        ? failedStage("embed_single", 1, options.runs, singleError)
        : summariseSamples(singleSamples, singleSamples.length, options.runs, "embed_single"),
    );
  }

  stages.push(
    batchError && batchSamples.length === 0
      ? failedStage("embed_batch", docs.length, options.runs, batchError)
      : summariseSamples(batchSamples, batchItems, options.runs, "embed_batch"),
  );

  if (!options.skipRerank) {
    stages.push(
      rerankError && rerankSamples.length === 0
        ? failedStage("rerank", docs.length, options.runs, rerankError)
        : summariseSamples(rerankSamples, rerankItems, options.runs, "rerank"),
    );
  }

  return {
    provider,
    label,
    modelUri: llm.embedModelName,
    stages,
    totalMs: Date.now() - startWall,
  };
}

// =============================================================================
// Entry point
// =============================================================================

/**
 * Run the Jina bench and return the structured report. Does NOT print output —
 * the CLI layer chooses between table and JSON rendering.
 *
 * Implementation notes:
 *   - We construct each provider's LlamaCpp instance explicitly rather than
 *     reusing the global default. This lets us benchmark both providers in
 *     the same run without singleton stomping.
 *   - For the Jina provider we construct a fresh instance with the remote
 *     backend forced via env-var inheritance. The caller is responsible for
 *     exporting JINA_API_KEY before invoking the CLI.
 *   - The local provider inherits from the system default (QMD_EMBED_MODEL
 *     env var is still respected).
 */
export async function runJinaBench(options: BenchJinaOptions = {}): Promise<BenchReport> {
  const size = options.size ?? 50;
  const docLen = options.docLen ?? 500;
  const singleSamples = options.singleSamples ?? 5;
  const runs = Math.max(1, options.runs ?? 1);
  const skipRerank = options.skipRerank ?? false;
  const skipSingle = options.skipSingle ?? false;
  const provider: BenchProviderChoice = options.provider ?? "both";

  const docs = generateDocs(size, docLen);
  const reports: BenchProviderReport[] = [];

  // Track provider instances so we can dispose them cleanly afterwards.
  const toDispose: LlamaCpp[] = [];

  try {
    if (provider === "local" || provider === "both") {
      // Force local: wipe remote env vars for this instance scope.
      // We construct with explicit nulls so any env-based auto-detect is ignored.
      const savedEmbed = process.env.QMD_EMBED_PROVIDER;
      const savedRerank = process.env.QMD_RERANK_PROVIDER;
      delete process.env.QMD_EMBED_PROVIDER;
      delete process.env.QMD_RERANK_PROVIDER;
      try {
        const local = new LlamaCpp({
          // Keep default local model selection; don't force a URI here so the
          // benchmark reflects what the user would actually use.
          inactivityTimeoutMs: 0, // disable idle unload during bench
        });
        toDispose.push(local);
        reports.push(await runSingleProvider("local", local, docs, { singleSamples, runs, skipRerank, skipSingle }));
      } finally {
        if (savedEmbed !== undefined) process.env.QMD_EMBED_PROVIDER = savedEmbed;
        if (savedRerank !== undefined) process.env.QMD_RERANK_PROVIDER = savedRerank;
      }
    }

    if (provider === "jina" || provider === "both") {
      // Ensure JINA_API_KEY is present — fail fast with a clear message.
      const apiKey = options.jinaApiKey ?? process.env.JINA_API_KEY ?? process.env.QMD_JINA_API_KEY;
      if (!apiKey) {
        throw new Error(
          "Jina bench requires JINA_API_KEY (or pass --provider local to skip remote).",
        );
      }
      // Force remote by setting env vars for the construction scope.
      const savedEmbed = process.env.QMD_EMBED_PROVIDER;
      const savedRerank = process.env.QMD_RERANK_PROVIDER;
      const savedKey = process.env.JINA_API_KEY;
      process.env.QMD_EMBED_PROVIDER = "jina";
      process.env.QMD_RERANK_PROVIDER = "jina";
      process.env.JINA_API_KEY = apiKey;
      try {
        const jina = new LlamaCpp({
          inactivityTimeoutMs: 0,
        });
        toDispose.push(jina);
        reports.push(await runSingleProvider("jina", jina, docs, { singleSamples, runs, skipRerank, skipSingle }));
      } finally {
        if (savedEmbed === undefined) delete process.env.QMD_EMBED_PROVIDER;
        else process.env.QMD_EMBED_PROVIDER = savedEmbed;
        if (savedRerank === undefined) delete process.env.QMD_RERANK_PROVIDER;
        else process.env.QMD_RERANK_PROVIDER = savedRerank;
        if (savedKey === undefined) delete process.env.JINA_API_KEY;
        else process.env.JINA_API_KEY = savedKey;
      }
    }
  } finally {
    // Dispose local LlamaCpp instances; Jina instances have no models to free.
    for (const llm of toDispose) {
      try {
        await llm.dispose();
      } catch {
        // Ignore disposal errors — they shouldn't invalidate the bench result.
      }
    }
  }

  const report: BenchReport = {
    schema: "qmd.bench.jina.v1",
    generatedAt: new Date().toISOString(),
    config: { size, docLen, singleSamples, runs, skipRerank, skipSingle },
    providers: reports,
  };

  // Build a comparison section when both providers ran, aligned by stage name.
  if (reports.length === 2) {
    const local = reports.find((r) => r.provider === "local")!;
    const jina = reports.find((r) => r.provider === "jina")!;
    const comparison: NonNullable<BenchReport["comparison"]> = [];
    for (const localStage of local.stages) {
      const jinaStage = jina.stages.find((s) => s.stage === localStage.stage);
      if (!jinaStage || !localStage.ok || !jinaStage.ok) continue;
      const localMs = localStage.medianMs;
      const jinaMs = jinaStage.medianMs;
      const speedup = jinaMs > 0 ? localMs / jinaMs : 0;
      let winner: "local" | "jina" | "tie" = "tie";
      if (speedup > 1.1) winner = "jina";
      else if (speedup < 0.9) winner = "local";
      comparison.push({
        stage: localStage.stage,
        localMs,
        jinaMs,
        speedup,
        winner,
      });
    }
    report.comparison = comparison;
  }

  return report;
}
