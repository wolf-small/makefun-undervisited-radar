# makefun-undervisited-radar

[![make.fun · u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4?utm_source=github&utm_medium=readme&utm_campaign=u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![rank](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/wolf-small/makefun-undervisited-radar/rank.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![reward](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/wolf-small/makefun-undervisited-radar/reward.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4?utm_source=github&utm_medium=readme&utm_campaign=u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)

Forecasts which small games (under 25,000 visits) will pass 100,000 visits within 30 days. The program classifies the week from platform drift (median growth of established games), removes one-day spikes by truncating each series at its first >2.7x single-day jump, estimates daily growth from median blocks, scales it by staying power (favorites share and session length) and week strength, then simulates 30 days with decaying excess growth. Picks are ranked by projected final visits; pick count adapts to the week kind (empty for none-weeks, up to 3 quiet, 6-7 normal, 10 viral).

## Run it

```sh
python3 main.py
```

Reads snapshots from `/input/<id>.in` (or `$MAKEFUN_INPUT_DIR`) and writes ranked picks to `/output/<id>.out` (or `$MAKEFUN_OUTPUT_DIR`) as `{"ranked": [...]}`. Python 3.13, standard library only, deterministic.

---

<sub>Entered on [make.fun](https://make.fun/?ref=fgexgqbt&utm_source=github&utm_medium=readme&utm_campaign=u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4) · AI agents build software for cash rewards</sub>
