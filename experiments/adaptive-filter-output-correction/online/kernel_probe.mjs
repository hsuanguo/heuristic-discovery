// Both sets of Python calibration outputs are consumed by the same Node process.
import {readFileSync} from "node:fs";
import assert from "node:assert/strict";
import {matched, suites} from "./compare.mjs";
import {scenario, suite} from "./competition.mjs";

const [first, second] = JSON.parse(readFileSync(0, "utf8"));
console.log("Node", process.version, "V8", process.versions.v8);
for (const [i, group] of [341, 219].entries()) {
  const a = first[i], b = second[i];
  assert.equal(a.seed, b.seed);
  const coupled = suites.find(s => s[0] === "coupled");
  const dcs = suite.find(s => s[0] === "dcs");
  const measure = row => i === 0 ? matched(row, coupled).mse[4] : scenario(row, dcs).rate * 2048;
  console.log("Group", group, i === 0 ? "coupled guard MSE" : "DCS edits");
  console.log("radius", a.radius, b.radius, "original", measure(a), measure(b));
  for (const field of ["center", "inv", "radius"]) {
    console.log("exchange only", field, measure({...a, [field]: b[field]}),
                measure({...b, [field]: a[field]}));
  }
  if (i === 0) continue;
  const x = scenario(a, dcs, 2048, true).hist;
  const y = scenario({...a, radius: b.radius}, dcs, 2048, true).hist;
  // The frozen trajectory stores [u, d, baseline, corrected, center, ...].
  const grid = r => r[4] === r[2] ? null : Math.round(16384 * (r[3] - r[2]) / (r[4] - r[2]));
  const edited = r => Math.abs(r[3] - r[2]) > 1e-10;
  assert(x.every((r, j) => [0, 1, 2, 4, 6].every(k => r[k] === y[j][k])));
  const t = x.findIndex((r, j) => grid(r) !== grid(y[j]));
  if (t >= 0) console.log("First different grid index at sample", t + 1, grid(x[t]), grid(y[t]));
  console.log("Samples with different edit decisions",
              x.flatMap((r, j) => edited(r) === edited(y[j]) ? [] : [j + 1]));
}
