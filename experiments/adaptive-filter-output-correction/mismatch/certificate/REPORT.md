# Earlier output check used as the baseline

This is a retrospective extract of the earlier report *Learning and checking LMS mismatch on the same record*.
The [study contract for this extension](../../online/CONTRACT.en.md) links here.
Only the baseline and the context for the new comparison are included.

The earlier `uniform` experiment followed a moving 32-tap system. The path
switched every 2,048 samples. In the last window all 512 systems had true
output RMS error above 0.05. The online certificate raised **zero** alarms.
The older observations were known when the new study began. They do not
contribute to the new test counts.

The new [dynamic comparison](../../online/results/dynamic.json) tests the
same [filter](../deploy/dcs.mjs), [certificate](../deploy/certificate.mjs)
and [score calculation](score.mjs) on fresh groups. See
`rates.motion.true` and `rates.motion.C4096` for the new check.
The complete record for the extension is in [the research report](../../online/REPORT.md).
