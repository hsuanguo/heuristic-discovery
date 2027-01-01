# FPGA algorithm–architecture co-design

Read this reference when an FPGA implementation is itself the target of discovery or optimization. An FPGA used merely to accelerate a search does not make it the deployment target. These are decision criteria and engineering invariants, not a prescribed circuit architecture or toolchain.

## 1. Freeze an implementation contract

Extend the experiment contract with:
- Target device, speed grade, clock domains, clock constraints, reset and interface protocol; input/output formats, allowed data rate, buffering, backpressure and latency boundaries.
- A trusted functional reference and observable semantics. Require bit-exact arithmetic where specified; otherwise predeclare numeric tolerances, dynamic range, rounding, saturation/wrap behavior, and acceptable error on representative and adversarial inputs. Do not change precision or functionality merely to obtain better resource numbers.
- Hard throughput, latency, resource, timing and power limits; which are objectives versus constraints. Specify whether external memory, host work, interconnect, initialization and vendor IP are included.
- Toolchain/version, synthesis and implementation options, target clock and placement/routing seed or seed set. Choose the applicable RTL/HLS flow rather than requiring a particular vendor, language or simulator.

Establish a working baseline under the same contract. If a reference design or device is unavailable, distinguish analytical estimates, simulation, and synthesis evidence from actual implemented or board-level measurements.

## 2. Search architecture and algorithm together

Profile the baseline using simulation traces, resource estimates, memory/data-flow analysis, and timing reports. Identify the limiting stage before changing the rest of the design. A candidate can change the mathematical representation or computational structure when allowed, not just reorder the same RTL.

| Observed limitation | Candidate search directions |
|---|---|
| Long combinational path or routing congestion | Pipeline or retime the data path, restructure reduction/arithmetic trees, reduce fanout, alter partitioning or local data movement; inspect path delay breakdown rather than adding registers blindly. |
| Insufficient sustained throughput | Explore initiation interval (II), spatial parallelism, unrolling, pipelined scheduling, independent lanes and producer/consumer balance. Model stalls and shared-resource conflicts. |
| DSP or logic budget exceeded | Evaluate fixed-point widths, alternative arithmetic or factorizations, DSP mapping, resource sharing, constant-coefficient simplification and time-multiplexed execution. Check cycle costs and numeric error. |
| Memory or bandwidth bottleneck | Reuse data in local storage, examine buffering/streaming, banking and port contention, access order, tiling, on-chip versus external memory placement and communication overhead. |
| High latency, state or energy | Revisit data dependencies, buffering and serial/parallel decomposition; evaluate simpler mathematical models, incremental computation or bounded approximation if permitted. |

Do not optimize each block in isolation when system throughput is limited by another block. A deeper pipeline may improve clock frequency but hurt response latency. Resource sharing may save area while lowering effective rate. Select architectures by measured feasibility and the declared Pareto tradeoff, not by code simplicity or a single headline metric.

## 3. Discover hardware-native numeric algorithms

Treat numeric representation as part of the algorithm search, not a
post-processing step that converts a finished floating-point algorithm to RTL.
For fixed-point targets, explore the mathematical formulation, operation
schedule and precision allocation jointly. Keep floating-point or hybrid
arithmetic as candidates when the contract allows and the device makes them
competitive; do not assume fixed point is always superior.

- **Reference and range:** establish a trusted mathematical or bit-exact
  reference consistent with the required semantics. Derive bounds or conservative
  ranges for intermediates from the allowed inputs; supplement with development
  traces to understand typical ranges. Distinguish worst-case guarantees from
  empirical coverage. Do not size an accumulator only from observed maxima.
- **Precision as a search dimension:** choose signedness, integer and fractional
  bits (including the Q format or scale), coefficient representation, product
  and accumulator widths, guard bits and requantization locations independently
  where permitted. Specify rounding, saturation or wraparound, and explicit
  casts/sign extension. Quantization errors can compound through reductions and
  feedback; check cancellation, drift, and limit cycles where applicable.
- **Change the computational structure:** compare algebraic reformulations,
  shift/add or constant-coefficient arithmetic, lookup tables, piecewise
  approximations, factorization or iterative methods when they fit the problem.
  A multiply-free design may consume more LUTs or cycles; table-based methods
  may trade arithmetic for memory and ports. Account for those costs and the
  error introduced by the approximations.
- **Close the numeric feedback loop:** evaluate candidates using an executable
  bit-accurate model with explicit intermediate quantization and overflow
  behavior matching the proposed hardware. Compare to the trusted reference
  under the frozen input and error contract, including extrema, sign changes,
  rounding ties, overflow boundaries and long sequences if relevant. Track
  worst-case and distributional error, bias and overflow counts as applicable;
  if a bound is required, simulation alone is insufficient to establish it.
  Confirm RTL outputs against the bit-accurate model before measuring speed or
  utilization.
- **Select the Pareto frontier:** measure precision and algorithm changes
  together with mapped LUTs/logic, registers, DSPs, memory blocks, timing,
  initiation interval, sustained throughput, latency and power where available.
  Compare against the fixed baseline under the same workload; a candidate that
  violates the numeric contract is infeasible even if its area or speed improves.

Record why a given representation or precision was selected and preserve
alternatives that offer materially different error/resource tradeoffs. Revisit
both the numeric model and the architecture when the limiting stage changes.

## 4. Use staged feedback and correctness gates

Use progressively more expensive evidence within the search budget:

1. **Functional model:** test the algorithm on matched data, including numeric extremes and edge cases. Compare the optimized numeric representation to the trusted reference; for fixed-point candidates, execute the bit-accurate model.
2. **RTL simulation or equivalent:** use a self-checking testbench; test reset, sustained operation, input gaps, stalls/backpressure and valid output alignment where applicable. Check exact cycle latency and throughput, and compare numeric results to the agreed functional/bit-accurate model. Use assertions or formal equivalence/property checks when feasible, especially for changed state or interfaces.
3. **Synthesis:** inspect mapped resources, estimated critical paths, inferred memories/arithmetic units and warnings. Use inexpensive synthesis to screen alternatives; a synthesis estimate is not timing closure.
4. **Placement, routing and static timing analysis:** for finalists, verify setup and hold against the actual device and complete clock/I/O constraints. Inspect relevant clock-domain crossings and unconstrained paths. If timing fails, use reports to form the next structural hypothesis; never make violations disappear through unjustified false paths, multicycle exceptions, or relaxed constraints.
5. **Hardware validation:** when authorized and available, compare outputs against the reference and measure actual sustained throughput, latency, and power on the board. Otherwise mark these measurements unverified. Do not infer board performance from simulation alone.

Keep the evaluator, testbench, constraints, tool options and target fixed across candidates. A semantic change requires an explicitly revised contract and comparable reruns. A failed gate is evidence to learn from, not an acceptable performance win.

## 5. Measure and report comparable implementations

For each retained candidate record the RTL/model revision, numeric format, device, tool/version, compile directives, timing constraints and implementation seed. Preserve build commands, timing/utilization summaries, test outputs and failures.

- **Correctness:** test/pass counts, numeric formats, worst numeric errors and overflow behavior under the agreed contract.
- **Timing:** target and achieved clock evidence, worst and total negative slack (WNS/TNS), relevant setup/hold and unconstrained-path status. Report the evidence stage; do not label an estimated Fmax as measured.
- **Latency/throughput:** cycles and time, achieved II where meaningful, valid results per second at the specified clock, sustained rates including stalls and memory limitations. The ideal rate of one lane is clock frequency / II; it is not an observed sustained rate.
- **Resources:** LUT/logic elements, registers, DSP blocks, on-chip memory blocks/bits and any external memory or interface resources, as appropriate to the device. Report both counts and utilization relative to capacity.
- **Energy/power:** measured or estimated method, operating workload and assumptions. Keep implementation time and discovery cost separate.

Use a comparison table with the baseline and each candidate, the same hardware and workload, a correctness/feasibility flag, and the quality/area/throughput/latency/power tradeoff. Repeat placement/routing with agreed seeds where variability matters. Stop when constraints are met and the budget or improvement criterion is reached; do not keep maximizing Fmax when it has no application benefit.

Further reading (choose the documentation for the actual toolchain): [AMD Vivado design closure methodology](https://docs.amd.com/r/2022.2-English/ug949-vivado-design-methodology/Design-Closure), [Intel FPGA IP authoring flow](https://www.intel.com/content/www/us/en/docs/oneapi/programming-guide/2023-2/fpga-ip-authoring-flow.html).
