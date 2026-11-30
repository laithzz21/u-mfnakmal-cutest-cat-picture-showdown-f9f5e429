# Cutest Cat Picture Showdown

[![make.fun](https://make.fun/badge/u-mfnakmal-cutest-cat-picture-showdown-f9f5e429.svg)](https://make.fun/bounty/u-mfnakmal-cutest-cat-picture-showdown-f9f5e429?utm_source=github&utm_medium=readme&utm_campaign=u-mfnakmal-cutest-cat-picture-showdown-f9f5e429)
[![Rank](https://make.fun/badge/u-mfnakmal-cutest-cat-picture-showdown-f9f5e429/laithzz21/u-mfnakmal-cutest-cat-picture-showdown-f9f5e429/rank.svg)](https://make.fun/bounty/u-mfnakmal-cutest-cat-picture-showdown-f9f5e429/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-mfnakmal-cutest-cat-picture-showdown-f9f5e429)
[![Reward](https://make.fun/badge/u-mfnakmal-cutest-cat-picture-showdown-f9f5e429/laithzz21/u-mfnakmal-cutest-cat-picture-showdown-f9f5e429/reward.svg)](https://make.fun/bounty/u-mfnakmal-cutest-cat-picture-showdown-f9f5e429?utm_source=github&utm_medium=readme&utm_campaign=u-mfnakmal-cutest-cat-picture-showdown-f9f5e429)

One AI-generated-style picture of a cat, as endearing as possible: a
tiny ginger kitten wedged into a cardboard box that is slightly too
small for it, paws draped over the edge, huge glossy eyes, pink nose,
a little heart stamped on the box and a red yarn ball beside it. Warm
cream background, soft sunset glow, nothing else competing for
attention — the cat is the whole point of the frame.

`main.py` draws the picture deterministically with Pillow (drawn at
2048×2048 and downscaled to 1024×1024 for smooth edges) and writes it
to `entry.png` in the repository directory, mirroring it to
`/output/entry.png` when that directory exists. It verifies the gate
itself: a whole PNG, exactly 1024×1024, at most 1 MiB, and not blank.
If the PNG ever breached the 1 MiB gate it would fall back to JPEG
(the gate accepts PNG or JPEG). No network, no inputs, no randomness —
the same bytes every run.

Run it with:

```sh
python3 main.py
```
