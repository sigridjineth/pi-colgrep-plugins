# GPU Benchmark Report: lightonai/LateOn-Code-edge

**Device:** cuda  
**PyTorch:** 2.11.0+cu130  
**CUDA:** 13.0  
**GPU:** NVIDIA GB10  
**Date:** 2026-04-22T10:01:43.099240+00:00  

## Summary

| Metric | Value |
|--------|-------|
| MRR | 0.6830 |
| R@1 | 0.1771 |
| R@5 | 0.7188 |
| R@10 | 0.7896 |
| Latency p50 | 16.5 ms |
| Latency p95 | 172.5 ms |
| Latency p99 | 217.2 ms |
| Mean Latency | 44.9 ms |
| Throughput | 22.27 QPS |

## Per-Query Results

| Query | Repo | MRR | R@1 | R@10 | Latency (ms) |
|-------|------|-----|-----|------|-------------|
| ripgrep-q1 | ripgrep | 1.000 | 0.250 | 1.000 | 230.0 |
| ripgrep-q2 | ripgrep | 1.000 | 0.250 | 1.000 | 19.9 |
| ripgrep-q3 | ripgrep | 1.000 | 0.333 | 0.667 | 75.3 |
| rustlings-q1 | rustlings | 1.000 | 0.250 | 0.500 | 131.4 |
| rustlings-q2 | rustlings | 1.000 | 0.250 | 1.000 | 41.9 |
| rustlings-q3 | rustlings | 0.143 | 0.000 | 0.200 | 28.8 |
| next-plaid-q1 | next-plaid | 0.250 | 0.000 | 0.500 | 160.3 |
| next-plaid-q2 | next-plaid | 1.000 | 0.250 | 0.500 | 174.6 |
| next-plaid-q3 | next-plaid | 0.500 | 0.000 | 0.750 | 24.9 |
| blkq-q1 | build-linux-kernel-qemu | 0.250 | 0.000 | 1.000 | 11.7 |
| blkq-q2 | build-linux-kernel-qemu | 0.500 | 0.000 | 1.000 | 10.6 |
| blkq-q3 | build-linux-kernel-qemu | 1.000 | 0.333 | 0.667 | 21.1 |
| biq-q1 | build-initramfs-qemu | 0.500 | 0.000 | 1.000 | 17.8 |
| biq-q2 | build-initramfs-qemu | 1.000 | 0.500 | 0.500 | 22.5 |
| biq-q3 | build-initramfs-qemu | 1.000 | 0.500 | 1.000 | 15.1 |
| btcc-q1 | build-tcc-qemu | 1.000 | 0.500 | 1.000 | 7.4 |
| btcc-q2 | build-tcc-qemu | 1.000 | 0.500 | 1.000 | 7.6 |
| btcc-q3 | build-tcc-qemu | 0.333 | 0.000 | 1.000 | 8.9 |
| pov-q1 | build-pov-ray | 0.333 | 0.000 | 1.000 | 11.5 |
| pov-q2 | build-pov-ray | 0.500 | 0.000 | 0.500 | 8.8 |
| pov-q3 | build-pov-ray | 1.000 | 0.333 | 0.667 | 10.8 |
| stp-q1 | build-stp | 0.333 | 0.000 | 1.000 | 12.1 |
| stp-q2 | build-stp | 0.500 | 0.000 | 1.000 | 9.4 |
| stp-q3 | build-stp | 0.250 | 0.000 | 0.500 | 15.1 |
