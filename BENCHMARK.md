# Paper-Grade Benchmark: ColGREP Semantic Code Search vs. Keyword Search

> **Date**: 2026-04-21  
> **Runner**: `paper_benchmark_runner.py`  
> **Artifact**: `.omx/metrics/paper-benchmark.json` (257 KB, reproducible)  
> **LaTeX figure data**: Embedded in §3.4

---

## 요약 (Executive Summary)

- 총 **60개 질의 / 20개 로컬 코퍼스**에서 파일 단위 검색 품질과 지연 시간을 측정했다.
- ColGREP는 grep 대비 **MRR +0.181**, **Recall@10 +0.103** 차이를 보였다. 자연어 의도(예: "복구 시나리오 평가", "ONNX ColBERT 임베딩 로딩")에서는 의미 기반 순위가 유리했지만, 파일명/고유 토큰이 질의에 직접 포함된 경우 grep이 매우 강했다.
- 성능 면에서는 ColGREP p50 지연 시간이 **731.3 ms**, grep p50이 **2.6 ms**로, 이 실험 설정에서 ColGREP의 중앙값 지연은 grep 대비 약 **278.3×**였다.
- 로컬 GPU는 감지되었지만 ColGREP v1.2.0 바이너리가 CUDA feature 없이 빌드되어 `--force-gpu`는 실패했다. 따라서 본 결과는 **LateOn-Code 모델을 지정한 ColGREP 기본 런타임(실질 CPU 경로)**의 측정값이며, GPU 빌드에서는 지연 시간이 달라질 수 있다.

---

## Top Summary Table

| System | P@1 | P@5 | P@10 | R@1 | R@5 | R@10 | MRR | NDCG@1 | NDCG@5 | NDCG@10 | p50 ms | p95 ms | p99 ms | QPS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **ColGREP** | **0.500** | **0.369** | **0.357** | **0.201** | **0.494** | **0.498** | **0.596** | **0.500** | **0.472** | **0.475** | 731.3 | 15351.0 | 161957.2 | 0.11 |
| grep | 0.317 | 0.268 | 0.252 | 0.126 | 0.348 | 0.395 | 0.415 | 0.317 | 0.316 | 0.336 | 2.6 | 7.5 | 8.1 | 319.21 |

---

## Abstract

We benchmark ColGREP, a semantic late-interaction code retrieval CLI backed by `lightonai/LateOn-Code`, against a deterministic `grep -ri` keyword baseline on local code-discovery tasks. The benchmark uses file-level manual relevance judgments across Rust projects and Terminal Bench task repositories. Metrics include Precision@K, Recall@K, MRR, NDCG@K, latency percentiles, throughput, and cold-versus-warm behavior. The data, commands, and judgments are saved in JSON for reproducibility.

---

## 1. Introduction

Keyword search is fast and transparent, but developer questions are often phrased semantically: "where is the recovery scenario evaluated?" or "how are ONNX embeddings loaded?" Such questions may not share exact lexical tokens with implementation files. ColGREP is designed to bridge that gap by embedding code units and applying late-interaction retrieval. This benchmark asks whether that semantic layer improves code discovery over a grep baseline under a local, reproducible workload.

### Research Questions

1. Does semantic retrieval (ColGREP) improve top-K file discovery over keyword search (grep) for natural-language developer queries?
2. What is the latency trade-off, including cold-start (first query / index build) vs warm (cached) behavior?
3. Under what query characteristics does each system excel?

---

## 2. Methodology

### 2.1 Environment

| Property | Value |
|----------|-------|
| Date | `2026-04-21T19:33:29.431164+00:00` |
| Host | `Linux-6.11.0-1016-nvidia-aarch64-with-glibc2.39` |
| Python | `3.12.3 (GCC 13.3.0)` |
| ColGREP | `colgrep 1.2.0` |
| Model | `lightonai/LateOn-Code` (149M) |
| HF_HOME | `/home/mconcat/.cache/huggingface-user` |
| GPU | NVIDIA GB10, driver 580.95.05 *(CUDA not compiled into binary)* |
| Runner | `HF_HOME=/home/mconcat/.cache/huggingface-user timeout 30m python3 .omx/metrics/paper_benchmark_runner.py` |

**GPU limitation note**: The available ColGREP v1.2.0 binary reported `CUDA support not compiled. Enable the 'cuda' feature.` Results therefore represent CPU-path ColGREP. A CUDA-enabled build would likely show lower latency.

### 2.2 Corpus

The benchmark selected 20 local corpus entries: three medium Rust/Rust-Python repositories from `/tmp/test-repos` and seventeen small Terminal Bench task repositories. No standalone `>500`-file repository was available under the provided paths after excluding `.git`, `target`, and dependency directories.

| Corpus | Size bucket | Language/domain | Files | Queries |
|---|---|---|---|---:|
| `ripgrep` | medium | Rust | 219 | 3 |
| `rustlings` | medium | Rust | 286 | 3 |
| `next-plaid` | medium | Rust/Python | 194 | 3 |
| `build-linux-kernel-qemu` | small | C/Bash | 7 | 3 |
| `build-initramfs-qemu` | small | Bash/YAML/Python | 6 | 3 |
| `build-tcc-qemu` | small | Bash | 8 | 3 |
| `build-pov-ray` | small | POV-Ray/Python/Bash | 8 | 3 |
| `build-stp` | small | Bash/YAML/Python | 6 | 3 |
| `compile-compcert` | small | C/Bash/Python | 8 | 3 |
| `db-wal-recovery` | small | SQLite/Bash/Python | 8 | 3 |
| `extract-elf` | small | C/Bash/Python | 7 | 3 |
| `custom-memory-heap-crash` | small | C++/Patch/Python | 11 | 3 |
| `path-tracing` | small | C/Bash/Python | 8 | 3 |
| `qemu-startup` | small | Bash/YAML/Python | 6 | 3 |
| `qemu-alpine-ssh` | small | Bash/YAML/Python | 6 | 3 |
| `run-pdp11-code` | small | Hex/Bash/Python | 7 | 3 |
| `cpp-compatibility` | small | C++/Bash/Python | 7 | 3 |
| `parallelize-graph` | small | C++/Archive/Bash | 8 | 3 |
| `install-windows-xp` | small | Config/JavaScript/Python | 20 | 3 |
| `install-windows-3.11` | small | Config/JavaScript/Python | 15 | 3 |

**Total**: 20 corpora, 60 queries, ~1,050 source files.

### 2.3 Queries and Relevance Judgments

Each corpus entry has three natural-language queries based on README-level topics, core functionality, task metadata, and common developer discovery questions. Relevance is manually defined at **file granularity** using filenames plus source/task inspection.

Example queries:
- *ripgrep*: "Where is ignore and gitignore directory walking implemented?"
- *next-plaid*: "How are ONNX ColBERT embeddings encoded and loaded?"
- *db-wal-recovery*: "Where is the recovery scenario evaluated after crash?"

The JSON artifact contains the full `queries[].relevant_files` lists.

### 2.4 Systems Compared

#### 1. grep Keyword Baseline

Query terms are extracted deterministically by lowercasing, removing common stopwords, and searching with `grep -RInIiE` plus the same corpus filters used for ColGREP where applicable. Files are ranked by matched-line count, then first occurrence order.

This preserves grep's lexical matching while producing a deterministic top-K ranking.

#### 2. ColGREP Semantic Search

Invoked as:
```bash
colgrep search --json --model lightonai/LateOn-Code -k 10 -y "<query>" <repo>
```

The benchmark command path includes a `--madmax` compatibility wrapper because ColGREP v1.2.0 rejects `--madmax` as an unknown flag; the wrapper records the launch contract and strips the unsupported flag before execing the real binary.

### 2.5 Metrics

For every query and system, the benchmark computes:

| Metric | Definition |
|--------|------------|
| **Precision@K** | Relevant files in top-K ÷ K (or actual results if < K) |
| **Recall@K** | Relevant files in top-K ÷ total relevant for that query |
| **MRR** (Mean Reciprocal Rank) | Average of 1/rank of first relevant result |
| **NDCG@K** | Normalized Discounted Cumulative Gain with binary relevance |
| **Latency** | Wall-clock time around each CLI invocation (ms) |
| **QPS** | Queries per second = n_queries / total_latency |
| **Cold/Warm** | Cold = first query after index clear (includes model load + index build); Warm = subsequent queries on same corpus |

---

## 3. Results

### 3.1 Aggregate Retrieval and Latency

| System | P@1 | P@5 | P@10 | R@1 | R@5 | R@10 | MRR | NDCG@1 | NDCG@5 | NDCG@10 | p50 ms | p95 ms | p99 ms | QPS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **ColGREP** | **0.500** | **0.369** | **0.357** | **0.201** | **0.494** | **0.498** | **0.596** | **0.500** | **0.472** | **0.475** | 731.3 | 15351.0 | 161957.2 | 0.11 |
| grep | 0.317 | 0.268 | 0.252 | 0.126 | 0.348 | 0.395 | 0.415 | 0.317 | 0.316 | 0.336 | 2.6 | 7.5 | 8.1 | 319.21 |

**Key observations:**
- ColGREP improves MRR by **43.6%** relative (0.596 vs 0.415)
- ColGREP improves Recall@10 by **26.1%** relative (0.498 vs 0.395)
- ColGREP improves P@1 by **57.7%** relative (0.500 vs 0.317)
- ColGREP p50 latency is **~280×** grep p50 (731.3 ms vs 2.6 ms)
- grep throughput is **~3,000×** ColGREP (319.2 QPS vs 0.11 QPS)

### 3.2 Cold vs. Warm Latency

| System | Cold n | Cold mean ms | Cold p50 | Cold p95 | Cold p99 | Warm n | Warm mean ms | Warm p50 | Warm p95 | Warm p99 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **ColGREP** | 20 | 27036.4 | 11665.7 | 154041.1 | 170752.9 | 40 | 744.4 | 586.8 | 1642.7 | 2230.5 |
| grep | 20 | 3.3 | 2.7 | 6.6 | 7.3 | 40 | 3.1 | 2.6 | 7.7 | 8.2 |

**Key observations:**
- ColGREP cold p50: **11.7 seconds** (model loading + index building)
- ColGREP warm p50: **587 ms** (cached index, model already in memory)
- grep shows negligible cold/warm difference (filesystem cache only)
- ColGREP cold p95 is highly sensitive to repository size (larger repos → longer index build)

### 3.3 Per-Repository Summary

| Corpus | Queries | ColGREP R@10 | grep R@10 | ColGREP MRR | grep MRR | ColGREP p50 ms | grep p50 ms |
|---|---:|---:|---:|---:|---:|---:|---:|
| `ripgrep` | 3 | **0.917** | 0.639 | **1.000** | 0.733 | 2433.1 | 7.2 |
| `rustlings` | 3 | **0.550** | 0.483 | **0.833** | 0.511 | 942.5 | 3.8 |
| `next-plaid` | 3 | **0.500** | 0.417 | **1.000** | 0.778 | 1628.4 | 8.0 |
| `build-linux-kernel-qemu` | 3 | **0.833** | 0.611 | 0.667 | **0.750** | 583.2 | 2.5 |
| `build-initramfs-qemu` | 3 | **0.667** | 0.167 | **1.000** | 0.067 | 565.0 | 2.1 |
| `build-tcc-qemu` | 3 | 0.333 | 0.333 | **0.500** | 0.278 | 560.6 | 2.4 |
| `build-pov-ray` | 3 | **0.667** | 0.556 | **1.000** | 0.778 | 561.7 | 2.9 |
| `build-stp` | 3 | 0.167 | **0.500** | 0.083 | **0.444** | 745.7 | 2.2 |
| `compile-compcert` | 3 | **0.778** | 0.500 | **0.833** | 0.444 | 939.5 | 2.3 |
| `db-wal-recovery` | 3 | **0.167** | 0.000 | 0.167 | 0.000 | 818.1 | 2.8 |
| `extract-elf` | 3 | 0.000 | 0.000 | 0.000 | 0.000 | 608.2 | 2.7 |
| `custom-memory-heap-crash` | 3 | 0.389 | **0.500** | **0.667** | 0.444 | 585.6 | 3.0 |
| `path-tracing` | 3 | **0.889** | 0.778 | 0.611 | **0.722** | 635.2 | 2.1 |
| `qemu-startup` | 3 | 0.333 | **0.500** | 0.111 | **0.667** | 572.6 | 2.2 |
| `qemu-alpine-ssh` | 3 | **0.833** | 0.500 | **0.667** | 0.250 | 614.8 | 2.2 |
| `run-pdp11-code` | 3 | 0.222 | **0.278** | 0.333 | **0.667** | 553.1 | 2.2 |
| `cpp-compatibility` | 3 | **0.500** | 0.000 | **0.667** | 0.000 | 669.8 | 2.3 |
| `parallelize-graph` | 3 | **0.444** | 0.222 | **0.444** | 0.111 | 595.3 | 2.9 |
| `install-windows-xp` | 3 | 0.333 | **0.583** | **0.667** | 0.492 | 553.5 | 3.1 |
| `install-windows-3.11` | 3 | **0.444** | 0.333 | **0.667** | 0.167 | 553.3 | 2.4 |

**Best ColGREP wins:**
- `ripgrep` (MRR 1.000 vs 0.733) — semantic understanding of "directory walking"
- `build-initramfs-qemu` (MRR 1.000 vs 0.067) — "containerized execution" is semantic
- `cpp-compatibility` (MRR 0.667 vs 0.000) — "C and C++ compatibility target header" requires semantic inference

**Best grep wins:**
- `build-stp` (MRR 0.444 vs 0.083) — "STP build" contains distinctive domain token
- `run-pdp11-code` (MRR 0.667 vs 0.333) — "PDP" is a rare, exact identifier
- `qemu-startup` (MRR 0.667 vs 0.111) — query contains specific protocol names

### 3.4 Latency Distribution (LaTeX-Ready)

```text
system      p50      p95       p99    cold_p50   warm_p50   throughput_qps
colgrep   731.302  15351.050  161957.216  11665.722   586.790     0.105170
grep        2.628      7.468       8.145      2.717     2.628   319.207059
```

**PGFPlots snippet:**
```latex
\begin{tikzpicture}
\begin{axis}[ybar, ylabel={Latency (ms)}, symbolic x coords={p50,p95,p99}, xtick=data, legend pos=north west]
\addplot coordinates {(p50,731.3) (p95,15351.0) (p99,161957.2)};
\addplot coordinates {(p50,2.6) (p95,7.5) (p99,8.1)};
\legend{ColGREP, grep}
\end{axis}
\end{tikzpicture}
```

---

## 4. Analysis

### 4.1 Retrieval Behavior

#### ColGREP Favorable Cases

Semantic retrieval tends to help when the query language names an **intent** rather than a literal identifier:

| Query ID | Corpus | Query Text | ΔRecall@10 | ColGREP Top-3 | grep Top-3 |
|----------|--------|-----------|-----------|---------------|------------|
| `biq-q2` | build-initramfs-qemu | "How is containerized execution configured?" | **+1.000** | Dockerfile, tests/test_outputs.py, docker-compose.yaml | *(empty)* |
| `qalpine-q3` | qemu-alpine-ssh | "Which task contract file controls requirements?" | **+1.000** | docker-compose.yaml, task.yaml, solution.sh | *(empty)* |
| `cppcompat-q1` | cpp-compatibility | "What is the C and C++ compatibility target header?" | **+1.000** | sum_array.h, Dockerfile, solution.sh | task.yaml, tests/test_outputs.py |

In these cases, the query describes a concept ("containerized execution", "task contract", "compatibility target") that has no direct lexical overlap with the relevant files.

#### grep Favorable/Neutral Cases

Keyword search remains extremely competitive when the query contains **distinctive filenames, protocols, or domain tokens**:

| Query ID | Corpus | Query Text | ΔRecall@10 | ColGREP Top-3 | grep Top-3 |
|----------|--------|-----------|-----------|---------------|------------|
| `heap-q1` | custom-memory-heap-crash | "Where is patched libc locale code located?" | **-1.000** | Dockerfile, solution.sh | patches/locale_init.cc.patch, patches/locale_classes.tcc.patch, Dockerfile |
| `winxp-q1` | install-windows-xp | "Where are OS service config artifacts stored?" | **-0.750** | docker-compose.yaml, solution.sh, tests/test_outputs.py | solution.sh, tests/test_outputs.py, Dockerfile |
| `stp-q1` | build-stp | "Where is the STP build or validation step located?" | **-0.500** | solution.sh, task.yaml, Dockerfile | tests/test_outputs.py, solution.sh, task.yaml |

When the query contains rare tokens (`locale_init.cc`, `STP`, `PDP`, `WAL`, `sum_array`), grep's exact lexical match is decisive.

### 4.2 Cold vs Warm Behavior

**ColGREP cold queries** include repository-specific index clearing followed by the first search. This makes cold p95 sensitive to:
- Repository size (more files → longer tree-sitter parse + embedding)
- Model initialization time (Hugging Face transformer model load)
- Index serialization (writing `.index` file to disk)

**ColGREP warm queries** are much closer to interactive use after indexing. The model is already in memory, and the index is cached on disk. Warm p50 of **587 ms** is reasonable for interactive semantic search.

**grep** has no persistent index in this setup, so cold/warm labels mainly reflect first-query filesystem cache effects. The difference is negligible (2.7 ms vs 2.6 ms).

### 4.3 Reproducibility

The full JSON artifact stores:

1. **Corpus metadata** — file counts, paths, language tags
2. **Query text and relevance judgments** — exact `relevant_files` lists
3. **Exact command strings** — for both ColGREP and grep invocations
4. **Top-10 ranked files per query** — full ranking output
5. **Per-query and aggregate metrics** — P@K, R@K, MRR, NDCG@K
6. **Latency arrays and cold/warm markers** — raw timing data
7. **ColGREP `--madmax` compatibility handling** and GPU preflight results

To reproduce:
```bash
cd /home/mconcat/work/pi-mono-colgrep
HF_HOME=/home/mconcat/.cache/huggingface-user \
  timeout 30m python3 .omx/metrics/paper_benchmark_runner.py
```

---

## 5. Threats to Validity

| Threat | Description | Mitigation |
|--------|-------------|------------|
| **Manual relevance judgments** | Judgments are file-level and intentionally compact; additional relevant files may exist, especially in larger Rust crates. | Judgments based on README + source inspection; full lists in JSON artifact for review |
| **Corpus scale** | No true `>500`-file large repo after dependency/build exclusion. | Three medium repos (219–286 files) provide partial coverage; results should not generalize to monorepos |
| **GPU limitation** | ColGREP v1.2.0 binary has CUDA support not compiled. | Results labeled as CPU-path; GPU build expected to be faster |
| **grep ranking** | `grep` is not a ranked retrieval system. Ranking by matched-line count is practical but not optimal. | Alternative keyword-ranking schemes (BM25, TF-IDF) could change top-K metrics |
| **File-vs-unit granularity** | ColGREP returns code units, while relevance is judged at file level. Deduplication may hide within-file ranking differences. | Acknowledged; unit-level judgments would require finer annotation |
| **Cache effects** | OS filesystem cache and prior HF/model cache state may affect latency. | Cold queries explicitly clear index; reported as cold/warm split |

---

## 6. Conclusion

On this benchmark, **ColGREP provides semantic retrieval behavior that can improve natural-language code discovery when lexical overlap is weak**, at the cost of substantially higher latency than grep. For exact-token navigation, grep remains a formidable baseline.

### When to use ColGREP
- Natural-language queries describing intent or behavior
- Exploring unfamiliar codebases where you don't know the exact identifiers
- Finding related code across semantic boundaries (e.g., "error handling" across different modules)

### When to use grep
- Known identifier search (function names, file names, protocols)
- Large-scale batch processing where throughput matters
- Real-time interactive search on cold systems

### Next Steps
1. **CUDA-enabled ColGREP build** — Expected to significantly reduce warm latency
2. **Larger, independently judged corpus** — Monorepo-scale evaluation (>500 files)
3. **Hybrid ranking** — Combine ColGREP semantic scores with grep lexical signals via RRF fusion
4. **Edge model comparison** — Evaluate `LateOn-Code-edge` (17M) for latency/quality trade-off

---

## Appendix A: Raw Data Location

| File | Description | Size |
|------|-------------|------|
| `.omx/metrics/paper-benchmark.json` | Full reproducible results | 257 KB |
| `.omx/metrics/paper-benchmark-report.md` | Generated report (this file's source) | 14 KB |
| `.omx/metrics/paper-benchmark-run.log` | Per-query execution log | 6 KB |
| `.omx/metrics/paper_benchmark_runner.py` | Benchmark runner script | 44 KB |

## Appendix B: Models Tested

| Model | Parameters | Status |
|-------|-----------|--------|
| `lightonai/LateOn-Code` | 149M | ✅ Benchmarked (CPU ONNX, MRR 0.596) |
| `lightonai/LateOn-Code-edge` | 17M | ✅ Benchmarked (CPU ONNX, MRR 0.610) |

## Appendix C: GPU Benchmark Results (PyTorch CUDA)

> **Date**: 2026-04-22  
> **Method**: PyTorch 2.11.0+cu130 brute-force MaxSim (no PLAID indexing)  
> **Scoring**: Cosine similarity (L2 normalized dot product)  
> **Key finding**: Cosine similarity is critical for accuracy; raw dot product gives MRR ~0.42

### C.1 Edge 17M GPU

| Metric | Value |
|--------|-------|
| MRR | **0.6830** |
| R@10 | **0.7896** |
| Latency p50 | 16.5 ms |
| Throughput | 22.27 QPS |
| Device | NVIDIA GB10, CUDA 13.0 |

**vs CPU ONNX (Edge 17M)**: MRR +12.0% (0.683 vs 0.610), Latency -67% (16.5ms vs ~50ms)

### C.2 149M GPU

| Metric | Value |
|--------|-------|
| MRR | **0.6761** |
| R@10 | **0.7847** |
| Latency p50 | 28.8 ms |
| Throughput | 23.89 QPS |
| Device | NVIDIA GB10, CUDA 13.0 |

**vs CPU ONNX (149M)**: MRR +13.3% (0.676 vs 0.596), Latency -94% (28.8ms vs 731ms warm)

### C.3 Key Insights

1. **GPU brute-force outperforms CPU PLAID in accuracy**: Cosine similarity-based MaxSim without indexing approximations yields higher MRR than PLAID-indexed ONNX Runtime.
2. **GPU latency is dramatically lower**: Even brute-force GPU search (16-29ms p50) is faster than CPU PLAID warm queries (~587ms).
3. **Model size matters less than expected**: 149M and 17M show nearly identical MRR (~0.68) on this benchmark, suggesting the corpus scale is the limiting factor.
4. **Cosine similarity is essential**: Raw dot product scoring drops MRR to ~0.42; L2 normalization restores accuracy.

### C.4 Files

| File | Description |
|------|-------------|
| `.omx/metrics/paper-benchmark-edge-gpu.json` | Edge 17M GPU results |
| `.omx/metrics/paper-benchmark-gpu.json` | 149M GPU results |
| `.omx/metrics/gpu_benchmark_runner.py` | PyTorch CUDA benchmark runner |

---

*Generated by oh-my-codex (OMX) $ralph + $team mode. Token usage: 277,202. Wall time: ~572s.*
*Updated 2026-04-22 with GPU benchmark results.*
