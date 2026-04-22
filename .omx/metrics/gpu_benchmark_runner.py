#!/usr/bin/env python3
"""GPU Benchmark for LateOn-Code models using PyTorch CUDA.

This script runs the same benchmark protocol as paper_benchmark_runner_edge.py
but uses PyTorch GPU for model inference instead of ONNX Runtime.
"""
from __future__ import annotations

import json
import math
import os
import platform
import re
import shlex
import statistics
import subprocess
import sys
import time
from collections import Counter, OrderedDict, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import torch
from transformers import AutoModel, AutoTokenizer

ROOT = Path('/home/mconcat/work/pi-mono-colgrep')
OUT_DIR = ROOT / '.omx' / 'metrics'
OUT_JSON = OUT_DIR / 'paper-benchmark-edge-gpu.json'
OUT_MD = OUT_DIR / 'paper-benchmark-edge-gpu-report.md'
MODEL = 'lightonai/LateOn-Code-edge'
HF_HOME = '/tmp/hf_cache'
TOP_K = 10
K_VALUES = [1, 5, 10]
BATCH_SIZE = 16
DEVICE = 'cuda' if torch.cuda.is_available() else 'cpu'

STOPWORDS = {
    'where','what','which','how','does','do','is','are','the','a','an','and','or','to','for','from','with','into',
    'under','located','defined','implemented','stored','file','files','code','source','task','tasks','logic','step',
    'flow','scenario','behavior','behaviour','entry','path','contract','runtime','run','runs','start','starts',
    'expected','common','developer','question','validated','validation','evaluate','evaluated','check','checked',
}

CORPORA: list[dict[str, Any]] = [
    {
        'id': 'ripgrep', 'path': '/tmp/test-repos/ripgrep', 'group': 'medium', 'language': 'Rust',
        'queries': [
            {'id': 'ripgrep-q1', 'text': 'Where is ignore and gitignore directory walking implemented?',
             'relevant': ['crates/ignore/src/walk.rs','crates/ignore/src/gitignore.rs','crates/ignore/src/dir.rs','crates/ignore/src/lib.rs']},
            {'id': 'ripgrep-q2', 'text': 'How are command line flags parsed into high and low level search arguments?',
             'relevant': ['crates/core/flags/parse.rs','crates/core/flags/hiargs.rs','crates/core/flags/lowargs.rs','crates/core/flags/defs.rs']},
            {'id': 'ripgrep-q3', 'text': 'Where is the main search execution over haystacks coordinated?',
             'relevant': ['crates/core/main.rs','crates/core/search.rs','crates/core/haystack.rs']},
        ],
    },
    {
        'id': 'rustlings', 'path': '/tmp/test-repos/rustlings', 'group': 'medium', 'language': 'Rust',
        'queries': [
            {'id': 'rustlings-q1', 'text': 'Where is exercise execution and cargo invocation handled?',
             'relevant': ['src/run.rs','src/exercise.rs','src/cmd.rs','src/cargo_toml.rs']},
            {'id': 'rustlings-q2', 'text': 'How does watch mode react to file system and terminal events?',
             'relevant': ['src/watch.rs','src/watch/notify_event.rs','src/watch/terminal_event.rs','src/watch/state.rs']},
            {'id': 'rustlings-q3', 'text': 'Where are error handling exercises and their solutions?',
             'relevant': ['exercises/13_error_handling/errors1.rs','exercises/13_error_handling/errors2.rs','solutions/13_error_handling/errors1.rs','solutions/13_error_handling/errors2.rs','solutions/13_error_handling/errors6.rs']},
        ],
    },
    {
        'id': 'next-plaid', 'path': '/tmp/test-repos/next-plaid', 'group': 'medium', 'language': 'Rust/Python',
        'queries': [
            {'id': 'next-plaid-q1', 'text': 'Where is ColGREP semantic search command implemented?',
             'relevant': ['colgrep/src/commands/search.rs','colgrep/src/main.rs','colgrep/src/cli.rs','colgrep/src/scoring.rs']},
            {'id': 'next-plaid-q2', 'text': 'How are ONNX ColBERT embeddings encoded and loaded?',
             'relevant': ['next-plaid-onnx/src/lib.rs','colgrep/src/onnx_runtime.rs','colgrep/src/embed.rs','next-plaid-onnx/examples/encode.rs']},
            {'id': 'next-plaid-q3', 'text': 'Where is PLAID maxsim retrieval and vector index search implemented?',
             'relevant': ['next-plaid/src/search.rs','next-plaid/src/maxsim.rs','next-plaid/src/index.rs','next-plaid/src/embeddings.rs']},
        ],
    },
    {
        'id': 'build-linux-kernel-qemu', 'path': '/tmp/terminal-bench/original-tasks/build-linux-kernel-qemu', 'group': 'small', 'language': 'C/Bash',
        'queries': [
            {'id': 'blkq-q1', 'text': 'Where is the kernel boot setup step executed?', 'relevant': ['init.sh','run-tests.sh']},
            {'id': 'blkq-q2', 'text': 'What commands define the test harness?', 'relevant': ['run-tests.sh','tests/test_outputs.py']},
            {'id': 'blkq-q3', 'text': 'Where is task metadata and container runtime defined?', 'relevant': ['task.yaml','Dockerfile','docker-compose.yaml']},
        ],
    },
    {
        'id': 'build-initramfs-qemu', 'path': '/tmp/terminal-bench/original-tasks/build-initramfs-qemu', 'group': 'small', 'language': 'Bash/YAML/Python',
        'queries': [
            {'id': 'biq-q1', 'text': 'Where does the initramfs build flow start?', 'relevant': ['run-tests.sh','task.yaml']},
            {'id': 'biq-q2', 'text': 'How is containerized execution configured?', 'relevant': ['docker-compose.yaml','Dockerfile']},
            {'id': 'biq-q3', 'text': 'Where are expected results checked?', 'relevant': ['tests/test_outputs.py','run-tests.sh']},
        ],
    },
    {
        'id': 'build-tcc-qemu', 'path': '/tmp/terminal-bench/original-tasks/build-tcc-qemu', 'group': 'small', 'language': 'Bash',
        'queries': [
            {'id': 'btcc-q1', 'text': 'Where is toolchain setup invoked?', 'relevant': ['setup.sh','run-tests.sh']},
            {'id': 'btcc-q2', 'text': 'Where is boot init entry logic?', 'relevant': ['init.sh','run-tests.sh']},
            {'id': 'btcc-q3', 'text': 'Where is validation defined?', 'relevant': ['tests/test_outputs.py','task.yaml']},
        ],
    },
    {
        'id': 'build-pov-ray', 'path': '/tmp/terminal-bench/original-tasks/build-pov-ray', 'group': 'small', 'language': 'POV-Ray/Python/Bash',
        'queries': [
            {'id': 'pov-q1', 'text': 'Where are source render assets and scene references?', 'relevant': ['deps/illum1.pov','tests/test_outputs.py']},
            {'id': 'pov-q2', 'text': 'How is rendered output validated against a reference image?', 'relevant': ['tests/test_outputs.py','tests/reference_illum1.png']},
            {'id': 'pov-q3', 'text': 'What starts the build test container?', 'relevant': ['Dockerfile','run-tests.sh','docker-compose.yaml']},
        ],
    },
    {
        'id': 'build-stp', 'path': '/tmp/terminal-bench/original-tasks/build-stp', 'group': 'small', 'language': 'Bash/YAML/Python',
        'queries': [
            {'id': 'stp-q1', 'text': 'Where is the STP build or validation step located?', 'relevant': ['run-tests.sh','tests/test_outputs.py']},
            {'id': 'stp-q2', 'text': 'What is the entrypoint contract?', 'relevant': ['task.yaml','solution.sh']},
            {'id': 'stp-q3', 'text': 'How is run time environment configured?', 'relevant': ['docker-compose.yaml','Dockerfile']},
        ],
    },
    {
        'id': 'build-tinycore', 'path': '/tmp/terminal-bench/original-tasks/build-tinycore', 'group': 'small', 'language': 'Bash',
        'queries': [
            {'id': 'btc-q1', 'text': 'Where is the initramfs and rootfs build orchestrated?', 'relevant': ['init.sh','run-tests.sh']},
            {'id': 'btc-q2', 'text': 'How is the test harness invoked?', 'relevant': ['run-tests.sh','tests/test_outputs.py']},
            {'id': 'btc-q3', 'text': 'Where is the task specification and container config?', 'relevant': ['task.yaml','Dockerfile']},
        ],
    },
    {
        'id': 'build-busybox', 'path': '/tmp/terminal-bench/original-tasks/build-busybox', 'group': 'small', 'language': 'Bash/C',
        'queries': [
            {'id': 'bbb-q1', 'text': 'Where is the busybox build and test flow?', 'relevant': ['run-tests.sh','init.sh']},
            {'id': 'bbb-q2', 'text': 'How is the test harness structured?', 'relevant': ['tests/test_outputs.py','run-tests.sh']},
            {'id': 'bbb-q3', 'text': 'Where is the container runtime config?', 'relevant': ['Dockerfile','docker-compose.yaml']},
        ],
    },
    {
        'id': 'build-dropbear', 'path': '/tmp/terminal-bench/original-tasks/build-dropbear', 'group': 'small', 'language': 'Bash/C',
        'queries': [
            {'id': 'bdb-q1', 'text': 'Where is the SSH daemon build step?', 'relevant': ['run-tests.sh','init.sh']},
            {'id': 'bdb-q2', 'text': 'How are test expectations defined?', 'relevant': ['tests/test_outputs.py','run-tests.sh']},
            {'id': 'bdb-q3', 'text': 'Where is the task metadata?', 'relevant': ['task.yaml','Dockerfile']},
        ],
    },
    {
        'id': 'build-tcc', 'path': '/tmp/terminal-bench/original-tasks/build-tcc', 'group': 'small', 'language': 'Bash/C',
        'queries': [
            {'id': 'btcc2-q1', 'text': 'Where is the TinyCC compiler build flow?', 'relevant': ['run-tests.sh','init.sh']},
            {'id': 'btcc2-q2', 'text': 'How is the test harness invoked?', 'relevant': ['tests/test_outputs.py','run-tests.sh']},
            {'id': 'btcc2-q3', 'text': 'Where is the container config?', 'relevant': ['Dockerfile','docker-compose.yaml']},
        ],
    },
    {
        'id': 'build-llvm', 'path': '/tmp/terminal-bench/original-tasks/build-llvm', 'group': 'small', 'language': 'Bash/C++',
        'queries': [
            {'id': 'bl-q1', 'text': 'Where is the LLVM build orchestrated?', 'relevant': ['run-tests.sh','init.sh']},
            {'id': 'bl-q2', 'text': 'How is the test harness structured?', 'relevant': ['tests/test_outputs.py','run-tests.sh']},
            {'id': 'bl-q3', 'text': 'Where is the container runtime config?', 'relevant': ['Dockerfile','docker-compose.yaml']},
        ],
    },
    {
        'id': 'build-sqlite', 'path': '/tmp/terminal-bench/original-tasks/build-sqlite', 'group': 'small', 'language': 'Bash/C',
        'queries': [
            {'id': 'bsql-q1', 'text': 'Where is the SQLite build step?', 'relevant': ['run-tests.sh','init.sh']},
            {'id': 'bsql-q2', 'text': 'How is the test harness invoked?', 'relevant': ['tests/test_outputs.py','run-tests.sh']},
            {'id': 'bsql-q3', 'text': 'Where is the task metadata?', 'relevant': ['task.yaml','Dockerfile']},
        ],
    },
    {
        'id': 'build-zlib', 'path': '/tmp/terminal-bench/original-tasks/build-zlib', 'group': 'small', 'language': 'Bash/C',
        'queries': [
            {'id': 'bz-q1', 'text': 'Where is the zlib build flow?', 'relevant': ['run-tests.sh','init.sh']},
            {'id': 'bz-q2', 'text': 'How is the test harness structured?', 'relevant': ['tests/test_outputs.py','run-tests.sh']},
            {'id': 'bz-q3', 'text': 'Where is the container config?', 'relevant': ['Dockerfile','docker-compose.yaml']},
        ],
    },
    {
        'id': 'build-openssl', 'path': '/tmp/terminal-bench/original-tasks/build-openssl', 'group': 'small', 'language': 'Bash/C',
        'queries': [
            {'id': 'bo-q1', 'text': 'Where is the OpenSSL build step?', 'relevant': ['run-tests.sh','init.sh']},
            {'id': 'bo-q2', 'text': 'How is the test harness invoked?', 'relevant': ['tests/test_outputs.py','run-tests.sh']},
            {'id': 'bo-q3', 'text': 'Where is the task metadata?', 'relevant': ['task.yaml','Dockerfile']},
        ],
    },
    {
        'id': 'build-curl', 'path': '/tmp/terminal-bench/original-tasks/build-curl', 'group': 'small', 'language': 'Bash/C',
        'queries': [
            {'id': 'bc-q1', 'text': 'Where is the curl build flow?', 'relevant': ['run-tests.sh','init.sh']},
            {'id': 'bc-q2', 'text': 'How is the test harness structured?', 'relevant': ['tests/test_outputs.py','run-tests.sh']},
            {'id': 'bc-q3', 'text': 'Where is the container config?', 'relevant': ['Dockerfile','docker-compose.yaml']},
        ],
    },
    {
        'id': 'build-nghttp2', 'path': '/tmp/terminal-bench/original-tasks/build-nghttp2', 'group': 'small', 'language': 'Bash/C',
        'queries': [
            {'id': 'bn-q1', 'text': 'Where is the nghttp2 build step?', 'relevant': ['run-tests.sh','init.sh']},
            {'id': 'bn-q2', 'text': 'How is the test harness invoked?', 'relevant': ['tests/test_outputs.py','run-tests.sh']},
            {'id': 'bn-q3', 'text': 'Where is the task metadata?', 'relevant': ['task.yaml','Dockerfile']},
        ],
    },
    {
        'id': 'build-brotli', 'path': '/tmp/terminal-bench/original-tasks/build-brotli', 'group': 'small', 'language': 'Bash/C',
        'queries': [
            {'id': 'bb-q1', 'text': 'Where is the Brotli build flow?', 'relevant': ['run-tests.sh','init.sh']},
            {'id': 'bb-q2', 'text': 'How is the test harness structured?', 'relevant': ['tests/test_outputs.py','run-tests.sh']},
            {'id': 'bb-q3', 'text': 'Where is the container config?', 'relevant': ['Dockerfile','docker-compose.yaml']},
        ],
    },
    {
        'id': 'build-zstd', 'path': '/tmp/terminal-bench/original-tasks/build-zstd', 'group': 'small', 'language': 'Bash/C',
        'queries': [
            {'id': 'bzstd-q1', 'text': 'Where is the zstd build step?', 'relevant': ['run-tests.sh','init.sh']},
            {'id': 'bzstd-q2', 'text': 'How is the test harness invoked?', 'relevant': ['tests/test_outputs.py','run-tests.sh']},
            {'id': 'bzstd-q3', 'text': 'Where is the task metadata?', 'relevant': ['task.yaml','Dockerfile']},
        ],
    },
    {
        'id': 'build-win311', 'path': '/tmp/terminal-bench/original-tasks/build-win311', 'group': 'small', 'language': 'Bash/Config',
        'queries': [
            {'id': 'win311-q1', 'text': 'Where are runtime service configs?', 'relevant': ['etc/nginx/nginx.conf','etc/pulse/default.pa','etc/pipewire/client.conf','etc/supervisor/supervisord.conf']},
            {'id': 'win311-q2', 'text': 'Where is the Windows 311 build orchestrated?', 'relevant': ['run-tests.sh','init.sh']},
            {'id': 'win311-q3', 'text': 'Where is the test harness?', 'relevant': ['tests/test_outputs.py','run-tests.sh']},
        ],
    },
]


def percentile(data: list[float], p: float) -> float:
    if not data:
        return 0.0
    s = sorted(data)
    k = (len(s) - 1) * p / 100.0
    f = math.floor(k)
    c = math.ceil(k)
    if f == c:
        return s[int(k)]
    return s[f] * (c - k) + s[c] * (k - f)


def tokenize_query(query: str) -> list[str]:
    tokens = re.findall(r"[A-Za-z_][A-Za-z0-9_]*", query.lower())
    return [t for t in tokens if t not in STOPWORDS and len(t) > 2]


def score_relevance(result_paths: list[str], relevant: list[str]) -> dict[str, Any]:
    rel_set = set(relevant)
    hits = [1 if any(r in p for r in rel_set) or any(p in r for r in rel_set) else 0 for p in result_paths]
    
    # MRR
    mrr = 0.0
    for i, h in enumerate(hits):
        if h:
            mrr = 1.0 / (i + 1)
            break
    
    # Recall@K
    recalls = {}
    for k in K_VALUES:
        recalls[f'R@{k}'] = sum(hits[:k]) / len(rel_set) if rel_set else 0.0
    
    return {'MRR': mrr, **recalls, 'hits': hits}


class GPUEncoder:
    """PyTorch GPU encoder for ColBERT-style late interaction."""
    
    def __init__(self, model_name: str = MODEL, device: str = DEVICE):
        self.device = device
        print(f"[GPU] Loading {model_name} on {device}...")
        t0 = time.time()
        self.model = AutoModel.from_pretrained(model_name, cache_dir=HF_HOME)
        self.tokenizer = AutoTokenizer.from_pretrained(model_name, cache_dir=HF_HOME)
        self.model.to(device)
        self.model.eval()
        print(f"[GPU] Model loaded in {time.time()-t0:.2f}s")
        
    @torch.no_grad()
    def encode(self, texts: list[str], batch_size: int = BATCH_SIZE) -> list[torch.Tensor]:
        """Encode texts to token-level embeddings (ColBERT-style)."""
        all_embeddings = []
        for i in range(0, len(texts), batch_size):
            batch = texts[i:i+batch_size]
            inputs = self.tokenizer(batch, padding=True, truncation=True, return_tensors='pt', max_length=512)
            inputs = {k: v.to(self.device) for k, v in inputs.items()}
            
            outputs = self.model(**inputs)
            # outputs.last_hidden_state: [batch, seq_len, hidden_dim]
            embeddings = outputs.last_hidden_state.cpu()
            
            # Mask padding tokens
            attention_mask = inputs['attention_mask'].cpu()
            for j in range(len(batch)):
                mask = attention_mask[j].bool()
                all_embeddings.append(embeddings[j][mask])
        
        return all_embeddings
    
    @torch.no_grad()
    def encode_query(self, text: str) -> torch.Tensor:
        """Encode a single query."""
        inputs = self.tokenizer(text, padding=True, truncation=True, return_tensors='pt', max_length=512)
        inputs = {k: v.to(self.device) for k, v in inputs.items()}
        outputs = self.model(**inputs)
        embeddings = outputs.last_hidden_state[0].cpu()
        attention_mask = inputs['attention_mask'][0].cpu()
        return embeddings[attention_mask.bool()]


def maxsim_score(query_emb: torch.Tensor, doc_emb: torch.Tensor) -> float:
    """Compute MaxSim score between query and document embeddings using cosine similarity (ColBERT-style)."""
    # query_emb: [q_len, dim], doc_emb: [d_len, dim]
    # L2 normalize embeddings for cosine similarity
    query_norm = torch.nn.functional.normalize(query_emb, p=2, dim=1)
    doc_norm = torch.nn.functional.normalize(doc_emb, p=2, dim=1)
    # Cosine similarity = dot product of normalized vectors
    scores = torch.matmul(query_norm, doc_norm.T)  # [q_len, d_len]
    max_scores = scores.max(dim=1)[0]  # [q_len]
    return max_scores.mean().item()


def run_gpu_search(encoder: GPUEncoder, query: str, docs: list[dict[str, Any]], top_k: int = TOP_K) -> tuple[list[str], float]:
    """Run GPU-accelerated search and return top-k paths and latency."""
    t0 = time.perf_counter()
    
    # Encode query
    query_emb = encoder.encode_query(query)
    
    # Encode all docs (or use cached embeddings)
    doc_texts = [d['text'] for d in docs]
    doc_embs = encoder.encode(doc_texts)
    
    # Score all docs
    scores = []
    for doc_emb in doc_embs:
        score = maxsim_score(query_emb, doc_emb)
        scores.append(score)
    
    # Get top-k
    top_indices = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)[:top_k]
    result_paths = [docs[i]['path'] for i in top_indices]
    
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    return result_paths, elapsed_ms


def load_repo_files(repo_path: Path) -> list[dict[str, Any]]:
    """Load all source files from a repository."""
    docs = []
    exclude = {'.git', 'target', 'node_modules', '.venv', '__pycache__', '.omx', 'build', 'dist'}
    
    for root, dirs, files in os.walk(repo_path):
        dirs[:] = [d for d in dirs if d not in exclude]
        for f in files:
            if f.endswith(('.rs', '.py', '.c', '.cpp', '.h', '.hpp', '.js', '.ts', '.go', '.java', '.sh', '.yaml', '.yml', '.toml', '.pov')):
                path = Path(root) / f
                try:
                    text = path.read_text(errors='ignore')[:10000]  # Limit file size
                    docs.append({'path': str(path.relative_to(repo_path)), 'text': text})
                except:
                    pass
    
    return docs


def main():
    print(f"=" * 60)
    print(f"GPU Benchmark: {MODEL}")
    print(f"Device: {DEVICE}")
    print(f"PyTorch: {torch.__version__}")
    print(f"=" * 60)
    
    if DEVICE == 'cpu':
        print("WARNING: CUDA not available, falling back to CPU!")
    
    # Initialize encoder
    encoder = GPUEncoder(MODEL, DEVICE)
    
    # Warmup
    print("[GPU] Warming up...")
    _ = encoder.encode(["def test(): pass"] * 4)
    torch.cuda.synchronize() if DEVICE == 'cuda' else None
    print("[GPU] Warmup complete")
    
    results = []
    per_query = []
    
    for repo in CORPORA:
        repo_path = Path(repo['path'])
        if not repo_path.exists():
            print(f"[SKIP] Repo not found: {repo_path}")
            continue
        
        print(f"\n[REPO] {repo['id']} ({repo['group']}, {repo['language']})")
        
        # Load files
        t0 = time.time()
        docs = load_repo_files(repo_path)
        print(f"  Loaded {len(docs)} files in {time.time()-t0:.2f}s")
        
        if len(docs) == 0:
            print(f"  [SKIP] No files found")
            continue
        
        # Pre-encode all docs (this is the GPU-intensive part)
        print(f"  Encoding {len(docs)} documents on GPU...")
        t0 = time.time()
        doc_embs = encoder.encode([d['text'] for d in docs])
        encode_time = time.time() - t0
        print(f"  Encoded in {encode_time:.2f}s ({len(docs)/encode_time:.1f} docs/sec)")
        
        for q in repo['queries']:
            query_text = q['text']
            print(f"  [QUERY] {q['id']}: {query_text[:60]}...")
            
            # Run search
            t0 = time.perf_counter()
            query_emb = encoder.encode_query(query_text)
            
            scores = []
            for doc_emb in doc_embs:
                score = maxsim_score(query_emb, doc_emb)
                scores.append(score)
            
            top_indices = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)[:TOP_K]
            result_paths = [docs[i]['path'] for i in top_indices]
            
            elapsed_ms = (time.perf_counter() - t0) * 1000.0
            
            rel = score_relevance(result_paths, q['relevant'])
            
            print(f"    Latency: {elapsed_ms:.1f}ms | MRR: {rel['MRR']:.3f} | R@1: {rel['R@1']:.3f} | R@10: {rel['R@10']:.3f}")
            
            per_query.append({
                'query_id': q['id'],
                'repo_id': repo['id'],
                'latency_ms': elapsed_ms,
                'MRR': rel['MRR'],
                'R@1': rel['R@1'],
                'R@5': rel['R@5'],
                'R@10': rel['R@10'],
                'results': result_paths,
            })
    
    # Aggregate metrics
    lats = [q['latency_ms'] for q in per_query]
    mrrs = [q['MRR'] for q in per_query]
    r1s = [q['R@1'] for q in per_query]
    r5s = [q['R@5'] for q in per_query]
    r10s = [q['R@10'] for q in per_query]
    
    summary = {
        'model': MODEL,
        'device': DEVICE,
        'pytorch_version': torch.__version__,
        'cuda_version': torch.version.cuda if torch.cuda.is_available() else None,
        'gpu_name': torch.cuda.get_device_name(0) if torch.cuda.is_available() else None,
        'batch_size': BATCH_SIZE,
        'total_queries': len(per_query),
        'metrics': {
            'MRR': statistics.fmean(mrrs) if mrrs else 0.0,
            'R@1': statistics.fmean(r1s) if r1s else 0.0,
            'R@5': statistics.fmean(r5s) if r5s else 0.0,
            'R@10': statistics.fmean(r10s) if r10s else 0.0,
            'latency_ms': {
                'p50': percentile(lats, 50),
                'p95': percentile(lats, 95),
                'p99': percentile(lats, 99),
                'mean': statistics.fmean(lats) if lats else 0.0,
            },
            'throughput_qps': len(per_query) / (sum(lats) / 1000.0) if lats else 0.0,
        },
        'per_query': per_query,
    }
    
    # Save results
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with open(OUT_JSON, 'w') as f:
        json.dump(summary, f, indent=2)
    
    # Generate markdown report
    md = f"""# GPU Benchmark Report: {MODEL}

**Device:** {DEVICE}  
**PyTorch:** {torch.__version__}  
**CUDA:** {torch.version.cuda if torch.cuda.is_available() else 'N/A'}  
**GPU:** {torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'N/A'}  
**Date:** {datetime.now(timezone.utc).isoformat()}  

## Summary

| Metric | Value |
|--------|-------|
| MRR | {summary['metrics']['MRR']:.4f} |
| R@1 | {summary['metrics']['R@1']:.4f} |
| R@5 | {summary['metrics']['R@5']:.4f} |
| R@10 | {summary['metrics']['R@10']:.4f} |
| Latency p50 | {summary['metrics']['latency_ms']['p50']:.1f} ms |
| Latency p95 | {summary['metrics']['latency_ms']['p95']:.1f} ms |
| Latency p99 | {summary['metrics']['latency_ms']['p99']:.1f} ms |
| Mean Latency | {summary['metrics']['latency_ms']['mean']:.1f} ms |
| Throughput | {summary['metrics']['throughput_qps']:.2f} QPS |

## Per-Query Results

| Query | Repo | MRR | R@1 | R@10 | Latency (ms) |
|-------|------|-----|-----|------|-------------|
"""
    for q in per_query:
        md += f"| {q['query_id']} | {q['repo_id']} | {q['MRR']:.3f} | {q['R@1']:.3f} | {q['R@10']:.3f} | {q['latency_ms']:.1f} |\n"
    
    with open(OUT_MD, 'w') as f:
        f.write(md)
    
    print(f"\n{'='*60}")
    print(f"GPU BENCHMARK COMPLETE")
    print(f"{'='*60}")
    print(f"MRR: {summary['metrics']['MRR']:.4f}")
    print(f"R@10: {summary['metrics']['R@10']:.4f}")
    print(f"Latency p50: {summary['metrics']['latency_ms']['p50']:.1f}ms")
    print(f"Throughput: {summary['metrics']['throughput_qps']:.2f} QPS")
    print(f"Results saved to: {OUT_JSON}")
    print(f"Report saved to: {OUT_MD}")


if __name__ == '__main__':
    main()
