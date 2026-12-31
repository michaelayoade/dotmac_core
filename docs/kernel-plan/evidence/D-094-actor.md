# D-094, K11a: the small world of `actor.py`

Planted one at a time in a copy of `src/`, the world test alone, on Python 3.12.15 and 3.13.16. A fault
counts only if the test failed by an `AssertionError` in its call. The world passes without a fault.
The 3600 runs of the fault check and `tools/faults.py` itself were not run.

| Kind | What was tried | Planted | Noticed |
|---|---|---:|---:|
| The review's survivors | middle pair not compared, live/live/withdrawn, directory and time remembered, inactive, untrusted and withdrawn program | 7 | 7 |
| Position in the answer | only first, last or two pairs judged, compared, counted or checked for form | 16 | 16 |
| Remembered | answer, refusal, verifier, activity, directory and clock kept over a failure or a change | 7 | 7 |
| Side by side | directory, issuer or mark shared | 4 | 4 |
| Order | directory asked early, clock read twice, reasons in another order | 5 | 5 |
| Time | the ends of the interval | 3 | 3 |
| Answer | kind taken from the evidence, session ID kept | 2 | 2 |
| **Total** | | **44** | **44** |

Time on this Mac: 0.3 s. Outside the world: see [K11a](../../K11a-actor.md#the-small-world).
