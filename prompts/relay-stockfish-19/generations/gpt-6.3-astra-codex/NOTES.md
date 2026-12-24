# Relay against Stockfish 19

[Exact prompts](../../prompt.md) · [Direct match checker](source/series_audit.py) · [Ladder checker](source/ladder_replay.py)

## Fifty games at equal time

Relay scored **16/50** with 0 wins, 32 draws and 18 losses. Its score was 11/25 as White and 5/25 as Black. Both players had 60 seconds plus 0.6 seconds per move. A draw counts as half a point.

The first two games began from the ordinary initial position. The remaining 48 began after eight prescribed moves by each side. Both engines played both colors at every start. Keeping the initial pair fixed and resampling the other complete opening pairs gives a 95% interval of 27% to 37% for Relay's score. This reflects the sampled starts and game conditions. It cannot establish a universal rating difference.

The single frozen Relay candidate came from the 2,000,000-update continuation. Its training count of 1,056,928,000 includes repeated positions and puzzles. It used the Leela Chess Zero search engine with a network trained from random initialization. The candidate previously scored 125/256 against the preceding incumbent at a fixed search budget. That result was inconclusive and the incumbent kept its place.

Stockfish 19 played at its highest skill with the strength limiter off, 16 CPU threads and 2 GiB of hash. Neither player had a depth or node limit, pondering, external tablebases or advice during play. The shared machine and finite clock are part of the result. These games do not measure unlimited analysis time.

All 50 results were checked against the transcripts, including 6,969 timed half-moves and 768 assigned half-moves. The direct match checker below reads the exported PGN, validates legal play and recomputes the paired result without consulting an evaluator.

## What the internal ladder measures

The ladder used an earlier Relay incumbent with 256 requested visits per move. Full-skill Stockfish 19 used the 60 + 0.6 clock. Both faced Stockfish 13 at the same three node budgets on the same 50 color-reversed starts. The two subjects had different search budgets. Each table entry is a score out of 100 games.

| Stockfish 13 nodes | Relay incumbent | Stockfish 19 |
|---:|---:|---:|
| 5,000 | 87.5 | 100 |
| 10,000 | 70 | 99.5 |
| 20,000 | 50.5 | 99 |
| **Points out of 300** | **208** | **298.5** |

Stockfish 19 won 297, drew three and lost none. On the project’s assigned anchors of 2,220, 2,470 and 2,700, the fitted values were about 2,647 for Relay and 3,477 for Stockfish 19. The apparent 830-point gap has no finite upper endpoint in the paired 95% interval. Stockfish scored perfectly on 47 of the 50 starts across all levels and both colors, so resampling can produce a perfect score. Stronger opponents are needed to locate the upper end. These figures belong to this benchmark and cannot be treated as human ratings or inferred directly from the 50-game match.

## Checking the arithmetic

Use Python 3.11 or later with python-chess and NumPy. Both programs read local records without launching another engine. They expect the experiment's original headers and opening order. The archive includes the two audit programs and the prompt. It omits game records, raw transcripts, neural weights and private media.

    python source/series_audit.py direct match.pgn
    python source/ladder_replay.py relay-ladder.pgn stockfish-ladder.pgn
