# GPU algorithm–implementation co-design

Read this reference when GPU execution is itself an objective or constraint of discovery. Do not load it solely because a GPU is used for training or search. The platform's measured bottlenecks should guide the discovery process; no kernel layout, programming language or framework is mandatory.

## 1. Freeze an implementation contract

Extend the experiment contract with:
- Target GPU model/architecture, memory capacity, driver/runtime/compiler versions, supported numeric formats and relevant execution environment. Record power or clock configuration and competing device load when material; do not change machine settings without authorization.
- Workload definition: input sizes/shapes, strides/layout, batch sizes, distributions, sparsity or sequence lengths, data placement, output requirements, warm/cold execution and any online latency requirement.
- Correctness reference and numeric error/tolerance contract, including accumulation precision, allowed approximations, exceptional values, determinism or stochastic behavior. A lower-precision solution must meet the same declared acceptance criteria.
- Comparison boundary: kernel-only or end-to-end (including preprocessing, launches, synchronization, allocations, host/device transfers, or distributed communication as applicable). Declare memory budget, latency/throughput target, permitted libraries, and tuning/search time.

Use the strongest feasible comparable baseline, including established optimized libraries or framework implementations where appropriate, rather than only a naive implementation. Match the input, allowed precision, tuning opportunity and timing boundary. Record actual baseline version and configuration.

## 2. Diagnose, then explore

Measure a baseline before optimization. Profile representative workloads to distinguish compute limits, device-memory bandwidth, memory-access inefficiency, launch/synchronization overhead, load imbalance, register spills, and communication. A roofline model (arithmetic intensity and attainable compute/memory rate) can guide hypotheses but cannot replace timing actual work.

| Observed limitation | Candidate search directions |
|---|---|
| Memory-bandwidth or access inefficiency | Revisit the algorithm's data movement, layouts, coalesced access, tiling and reuse, local/shared memory or cache-friendly traversal; avoid materializing intermediates if safe. |
| Compute-bound execution | Explore a different mathematical decomposition, fewer operations, parallel reductions, vectorization, specialized matrix primitives or mixed precision when allowed; verify the resulting numeric behavior. |
| Many small kernels or synchronization points | Consider fusion, batching, persistent execution or graph capture where appropriate; measure register pressure, lost parallelism and added latency. |
| Occupancy/register pressure or irregular work | Tune launch/workgroup sizes, tiling, work distribution, divergence and scheduling; examine spill traffic and active warps/waves. Occupancy is a diagnostic, not the objective. |
| Host/device transfers or multi-device communication | Keep reusable data resident, restructure transfers, overlap independent compute and communication where permitted, and test end-to-end improvement rather than hiding transfer costs. |
| Scaling or memory-capacity limits | Reconsider storage and computation order, streaming/chunking, recomputation versus storage, sparsity or approximation where accepted. Test varied problem sizes. |

Search both mathematical algorithms and implementations, including library-based, compiler-generated and custom kernels where relevant. Explore structural changes before narrowly tuning launch parameters. A candidate with more arithmetic can outperform one with fewer operations if it reduces memory traffic or synchronization. Do not assume fewer FLOPs automatically means faster execution.

## 3. Validate and measure in a feedback loop

1. **Correctness gate:** compare to the trusted implementation on representative input shapes and difficult cases (such as edge dimensions, tails, strides, extreme values or cancellation, as relevant). Check the declared error tolerance and output semantics. Test for invalid memory accesses, data races, synchronization errors and unintended state reuse; use appropriate sanitizer or diagnostic tooling when available.
2. **Representative benchmark:** fix workload inputs, warmup, trial count, cache/data-residency policy, and measurement boundary. Separate JIT/compilation/autotuning or startup from steady-state latency, reporting both if they matter. Use GPU events with correct stream dependencies or synchronized wall-clock timing; host dispatch time alone is not kernel execution time. Ensure outputs are actually completed and consumed.
3. **Profile a selected set of trials:** use the target platform's profiler and counters to test the predicted bottleneck. Report appropriate counters (e.g. achieved bandwidth, arithmetic intensity, occupancy, register spills, stalls, kernel launch count) and verify that a measured bottleneck improved. Profiler-instrumented timing is not interchangeable with normal benchmark timing.
4. **Search and compare:** use controlled changes and ablations; record compiler options, launch configuration, code revision, dependencies and actual measured results. Retain feasible Pareto alternatives. If the improvement only benefits one tuned shape, test fresh workload regimes before claiming general gains.
5. **Final evaluation:** freeze the chosen implementation and contract, rerun a strong matched baseline and candidate on held-out workloads, and report timing variability. If the GPU is unavailable, use analytical estimates or functional tests transparently and mark speedups unverified.

Do not win through removing required work, changing accuracy or batching silently, precomputing test outputs, excluding necessary transfers/allocations on only one side, or relying on invalid asynchronous timing. Changing the workload or precision contract requires explicit disclosure and rerunning comparators.

## 4. Report quality and system tradeoffs

First state the GPU, workload, precision/accuracy requirement, measurement boundary and strongest matched comparison. Name our candidate separately from external implementations, and report the actual speedup (baseline time / candidate time) or throughput change.

For retained candidates record:
- Accuracy, maximum/representative error, correctness and failed test cases;
- Latency distribution (e.g. median and tail latency where relevant), throughput, and dispersion across repeated measurements; distinguish kernel-only speed from end-to-end speed;
- Peak device memory, allocations and data movement where measured; include workspace, caches and additional resources;
- Achieved hardware counters and the diagnosed bottleneck if profiling was performed;
- Energy/power when measured, and compilation/autotuning/discovery cost separately from runtime.

Use matched units and compare across representative sizes, not only the fastest cell. Stop at the agreed budget, acceptance or saturation criterion. Where different designs win in different regimes, report a dispatch policy only if it is part of the allowed implementation and its selection cost is counted.

Further reading (select the applicable hardware/runtime): [NVIDIA CUDA Best Practices Guide](https://docs.nvidia.com/cuda/cuda-c-best-practices-guide/index.html), [AMD ROCm profiling documentation](https://rocm.docs.amd.com/projects/rocprofiler-sdk/en/latest/).
