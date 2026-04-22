# GPU Benchmark Report: lightonai/LateOn-Code

**Device:** cuda  
**PyTorch:** 2.11.0+cu130  
**CUDA:** 13.0  
**GPU:** NVIDIA GB10  
**Date:** 2026-04-22T10:06:06.071137+00:00  

## Summary

| Metric | Value |
|--------|-------|
| MRR | 0.6761 |
| R@1 | 0.1667 |
| R@5 | 0.6875 |
| R@10 | 0.7847 |
| Latency p50 | 28.8 ms |
| Latency p95 | 125.2 ms |
| Latency p99 | 175.4 ms |
| Mean Latency | 41.9 ms |
| Throughput | 23.89 QPS |

## Per-Query Results

| Query | Repo | MRR | R@1 | R@10 | Latency (ms) |
|-------|------|-----|-----|------|-------------|
| ripgrep-q1 | ripgrep | 1.000 | 0.250 | 1.000 | 135.6 |
| ripgrep-q2 | ripgrep | 1.000 | 0.250 | 1.000 | 50.8 |
| ripgrep-q3 | ripgrep | 1.000 | 0.333 | 1.000 | 44.3 |
| rustlings-q1 | rustlings | 0.500 | 0.000 | 0.250 | 187.3 |
| rustlings-q2 | rustlings | 1.000 | 0.250 | 1.000 | 46.3 |
| rustlings-q3 | rustlings | 0.000 | 0.000 | 0.000 | 53.5 |
| next-plaid-q1 | next-plaid | 0.143 | 0.000 | 0.500 | 66.0 |
| next-plaid-q2 | next-plaid | 1.000 | 0.250 | 0.500 | 51.9 |
| next-plaid-q3 | next-plaid | 0.500 | 0.000 | 0.750 | 41.6 |
| blkq-q1 | build-linux-kernel-qemu | 0.250 | 0.000 | 1.000 | 55.3 |
| blkq-q2 | build-linux-kernel-qemu | 1.000 | 0.500 | 1.000 | 20.0 |
| blkq-q3 | build-linux-kernel-qemu | 1.000 | 0.333 | 0.667 | 16.1 |
| biq-q1 | build-initramfs-qemu | 1.000 | 0.500 | 1.000 | 18.8 |
| biq-q2 | build-initramfs-qemu | 1.000 | 0.500 | 0.500 | 12.1 |
| biq-q3 | build-initramfs-qemu | 1.000 | 0.500 | 1.000 | 12.0 |
| btcc-q1 | build-tcc-qemu | 0.500 | 0.000 | 1.000 | 17.5 |
| btcc-q2 | build-tcc-qemu | 0.500 | 0.000 | 1.000 | 17.7 |
| btcc-q3 | build-tcc-qemu | 0.500 | 0.000 | 1.000 | 24.1 |
| pov-q1 | build-pov-ray | 0.500 | 0.000 | 1.000 | 20.8 |
| pov-q2 | build-pov-ray | 0.500 | 0.000 | 0.500 | 35.5 |
| pov-q3 | build-pov-ray | 1.000 | 0.333 | 0.667 | 33.5 |
| stp-q1 | build-stp | 0.333 | 0.000 | 1.000 | 18.6 |
| stp-q2 | build-stp | 0.500 | 0.000 | 1.000 | 14.0 |
| stp-q3 | build-stp | 0.500 | 0.000 | 0.500 | 11.5 |
