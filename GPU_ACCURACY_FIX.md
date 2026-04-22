# next-plaid GPU 정확도 해결 방안

## 문제
GPU 모드에서 인덱싱 시 CPU와 달리 정확도가 하락함

## 원인
- CUDA `compress_and_residuals_cuda_batched`와 CPU `compress_and_residuals_cpu`의 floating point 연산 순서 차이
- cuBLAS GEMM의 non-associative 연산으로 인한 미세한 결과 차이
- argmax tie-breaking 불일치

## 해결책 1: 즉시 적용 (추천)
```rust
let config = IndexConfig {
    force_cpu: true,  // 인덱싱은 CPU로 강제
    ..Default::default()
};
```
- 검색 단계는 자동으로 GPU 사용
- 인덱싱 단계만 CPU로 하여 정확도 보장

## 해결책 2: CUDA 구현 수정 (장기)
- CUDA kernel이 CPU와 동일한 연산 순서를 따르도록 수정
- deterministic reduction 사용
- tie-breaking 규칙 통일

## 테스트
```bash
cd /home/mconcat/work/pi-mono-colgrep-harness
python benchmark_runner.py --model edge --gpu
```

## 기대 결과
- CPU: MRR 0.6097, Recall@10 0.7264
- GPU (force_cpu=true): CPU와 동일한 수치
