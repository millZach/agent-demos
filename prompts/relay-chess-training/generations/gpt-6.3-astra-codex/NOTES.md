# Relay’s learning curve

[Original prompts](../../prompt.md) · GPT-6.3 Astra · Codex · persistent reasoning · December 24, 2026

Relay started with random neural network weights. It learned to predict moves and game outcomes from chess data. [Lc0](https://github.com/LeelaChessZero/lc0/releases/tag/v0.33.0-rc0) searched with Relay’s network. The training count includes repeat presentations and puzzles. Parallel experiments are kept out of the count for the measured player.

## How the player changed

From 103.36 million to 1,006.24 million examples, Relay gained **358 points** on a fixed computer benchmark. The paired 95% range for the gain was +298 to +420. Its last step was smaller, about +45 with a range of −3 to +92. The latest score was 57 points above a projection using the earlier gain per doubling. The range for the difference was −15 to +125. That leaves the question of faster learning open.

| Examples | Benchmark Elo | 95% opening range | Measurement |
| ---: | ---: | ---: | --- |
| 0 | 546.9 | 82.1 to 785.5 | Linked estimate |
| 524,288 | 1,197.6 | 831.2 to 1,395.7 | Linked estimate |
| 4,194,304 | 1,649.0 | 1,363.9 to 1,786.8 | Linked estimate |
| 34,816,000 | 2,208.2 | 2,159.6 to 2,254.4 | Stockfish 13 |
| 103,360,000 | 2,289.1 | 2,243.6 to 2,332.2 | Stockfish 13 |
| 198,400,000 | 2,349.9 | 2,307.6 to 2,390.8 | Stockfish 13 |
| 309,280,000 | 2,387.7 | 2,348.3 to 2,426.2 | Stockfish 13 |
| 483,520,000 | 2,493.3 | 2,456.8 to 2,528.5 | Stockfish 13 |
| 610,240,000 | 2,543.9 | 2,510.1 to 2,578.3 | Stockfish 13 |
| 768,640,000 | 2,576.8 | 2,534.6 to 2,618.6 | Stockfish 13 |
| 847,840,000 | 2,602.3 | 2,564.2 to 2,638.5 | Stockfish 13 |
| 1,006,240,000 | 2,646.9 | 2,603.9 to 2,688.9 | Stockfish 13 |

For each direct point, Relay played both colors from the same 50 openings at each of three [Stockfish 13](https://github.com/official-stockfish/Stockfish/tree/sf_13) settings. The engine received 5,000, 10,000 or 20,000 requested nodes per move. Relay received 256 search visits. These budgets have different meanings in the two engines. The latest player scored 87.5, 70 and 50.5 points respectively out of 100. A win earns one point and a draw earns half.

The scale uses historical engine anchors of 2,220, 2,470 and 2,700 for the three budgets. It fits the rating whose mean expected score matches the observed score. The earliest three ratings link back from the first direct measurement through games against earlier versions. They carry much more uncertainty. The interval calculation resamples 10,000 sets of whole openings while keeping colors, budgets and versions together. It leaves anchor uncertainty and training randomness out. These figures have no direct conversion to a human rating.

Replaying the moves verified all 3,148 game records. There were 2,700 against limited Stockfish 13 and 448 between Relay versions. The fixed benchmark treats games beyond 300 half-moves as draws. Eleven records crossed that mark and one result changed for scoring. The played moves remain intact.

## Why count both time and search visits?

Two networks started with the same knowledge and trained on the same 79.2 million additional examples, reaching 847.84 million apiece. The expansion from 25,420,051 to 46,769,811 parameters preserved the top move on 2,048 test positions before training. The larger version took roughly twice as long to train. Here are its results against the smaller version.

| Budget | Wins | Draws | Losses | Points | Paired 95% range |
| --- | ---: | ---: | ---: | ---: | ---: |
| 256 visits per move | 83 | 112 | 61 | 54.30% | 50.39–58.20% |
| 8 seconds plus 0.08 seconds per move | 2 | 53 | 9 | 44.53% | 40.63–48.44% |

The smaller network searched faster from all 32 shared starting positions on the clock. All 11 decisive timed games ended in checkmate. The two matches used different opening sets and search settings, so the reversal does not isolate a single cause. Only nine timed opening pairs broke the tie.

## Independent checks

One experiment used pairs of legal positions where a small change reversed the preferred move. The joint loss puts more pressure on a mistake in one position even when the other is solved. The main treatment reduced puzzle accuracy by 0.67 percentage points, beyond the 0.5-point limit set in advance. The experiment provides no evidence of an Elo gain from that loss.

A separate test compared three ways to predict which version would win. One measured agreement with Stockfish, another used exact chess problems and the third used short matches. Nine players produced 36 pairings. Each prediction was checked on 40 new openings with colors reversed. The three methods picked players that scored 49.62%, 49.83% and 49.39%, respectively. No method led clearly.

The one-billion player also faced [Stockfish 19](https://github.com/official-stockfish/Stockfish/tree/sf_19) at full skill with 16 threads and 2 GiB of hash. Each player got 60 seconds plus 0.6 seconds per move. There was no node or depth cap, pondering or tablebase assistance. From the ordinary start Relay drew with White and lost with Black. On eight other openings with both colors it drew eight and lost eight. There was no win over Stockfish 19 in either match.

## Running the code

These programs cover the growth operation, a loss experiment and two independent result checks. The training project is [Relay](https://github.com/millZach/Relay). This archive covers one measurement date. The public player may be a different checkpoint.

- [growth.py](source/growth.py) requires PyTorch. Run `python source/growth.py --full` for the original tower sizes or leave off `--full` for a small CPU check. It compares probabilities before the legal move mask on seeded inputs.
- [pair_loss.py](source/pair_loss.py) requires PyTorch. Run `python source/pair_loss.py` to check gradients and move margins on six cases.
- [paired_rating_audit.py](source/paired_rating_audit.py) requires NumPy. Run it without arguments for the built-in numerical tests. With two original ladder ZIP files, it compares results on matched opening pairs.
- [read_games.py](source/read_games.py) requires NumPy and optionally python-chess. Run `python source/read_games.py FOLDER --replay` with the original learning record. It checks the PGN and recomputes the ratings and intervals. The record’s PGN has SHA-256 `04767cd2840f7508d97a68f5978003d4c74ab7f403bf6f12f14061fb3bb9af93`.

Only the source and prompt accompany these notes. The private match archives, weights and preview media are excluded. The CPU checks run without the original games. The full rating checks require those inputs.

The training data included [Lc0 self-play](https://storage.lczero.org/files/training_data/cleanvisits-bt4tf13g-v7op1/) and [Lichess puzzles](https://database.lichess.org/#puzzles). Openings came from the [Stockfish books](https://github.com/official-stockfish/books/tree/37751b08db745aa02babfa74056dd1168b9da803). The expansion follows the function-preserving idea in [Net2Net](https://arxiv.org/abs/1511.05641). The later games ran on a single NVIDIA RTX PRO 6000.
