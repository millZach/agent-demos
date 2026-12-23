# Relay learns chess

[Download the 5:22 film](https://raw.githubusercontent.com/millZach/agent-demos/ddedbd1b9f8d2ee0c5fa2c6ea56854a8cdcdebf7/prompts/relay-chess/generations/gpt-6.3-astra-codex/final.mp4) · [Download the 2:56 win](https://raw.githubusercontent.com/millZach/agent-demos/ddedbd1b9f8d2ee0c5fa2c6ea56854a8cdcdebf7/prompts/relay-chess/generations/gpt-6.3-astra-codex/Relay-win.mp4) · [Read the original prompts](https://raw.githubusercontent.com/millZach/agent-demos/ddedbd1b9f8d2ee0c5fa2c6ea56854a8cdcdebf7/prompts/relay-chess/prompt.md)

In its first game, Relay played 4.c4 and lost a bishop. At the end of the film, we put the starting network and the trained one back in the position after 3...c6. With the same request for 1,800 search nodes, the starting model repeated 4.c4. The trained model played 4.Be2. This last scene is a controlled position test. The result of the first game stands.

The public record includes two films and 691 games. The two featured games also have their own files for convenient playback. They count once each.

## Watch the games

- **Relay learns chess.** The complete game starts at 1:21.57. The network at 198.4 million training examples played White from the normal starting position. Stockfish 19 gave mate with 69...Qf6#. Each engine had a fixed search request per move, 1,800 nodes for Relay and 350,000 for Stockfish. The players had no clock. [Game](https://raw.githubusercontent.com/millZach/agent-demos/ddedbd1b9f8d2ee0c5fa2c6ea56854a8cdcdebf7/prompts/relay-chess/generations/gpt-6.3-astra-codex/Relay-game.pgn) · [Move list](https://raw.githubusercontent.com/millZach/agent-demos/ddedbd1b9f8d2ee0c5fa2c6ea56854a8cdcdebf7/prompts/relay-chess/generations/gpt-6.3-astra-codex/Relay-game.txt) · [Film captions](https://raw.githubusercontent.com/millZach/agent-demos/ddedbd1b9f8d2ee0c5fa2c6ea56854a8cdcdebf7/prompts/relay-chess/generations/gpt-6.3-astra-codex/final.vtt) · [Chapters](https://raw.githubusercontent.com/millZach/agent-demos/ddedbd1b9f8d2ee0c5fa2c6ea56854a8cdcdebf7/prompts/relay-chess/generations/gpt-6.3-astra-codex/Relay-chapters.txt)
- **Three pawns, one square.** The 103.36 million version of Relay played Stockfish 13. The game began with eight prescribed moves per side. Relay requested 256 nodes and Stockfish 20,000 per move. Three different white pawns reached b4. The second captured en passant. The third promoted and delivered mate on move 53. This was the only win in the 100 games at this limit. [Game](https://raw.githubusercontent.com/millZach/agent-demos/ddedbd1b9f8d2ee0c5fa2c6ea56854a8cdcdebf7/prompts/relay-chess/generations/gpt-6.3-astra-codex/Relay-win.pgn) · [Move list](https://raw.githubusercontent.com/millZach/agent-demos/ddedbd1b9f8d2ee0c5fa2c6ea56854a8cdcdebf7/prompts/relay-chess/generations/gpt-6.3-astra-codex/Relay-win.txt) · [Captions](https://raw.githubusercontent.com/millZach/agent-demos/ddedbd1b9f8d2ee0c5fa2c6ea56854a8cdcdebf7/prompts/relay-chess/generations/gpt-6.3-astra-codex/Relay-win.vtt)

The feature uses the later Relay network. The bonus game uses an older Stockfish release with a specific search cap. The engines count nodes differently, and these games cannot establish equal-time strength. Stockfish 19 won all seven of the [development games](https://raw.githubusercontent.com/millZach/agent-demos/ddedbd1b9f8d2ee0c5fa2c6ea56854a8cdcdebf7/prompts/relay-chess/generations/gpt-6.3-astra-codex/Relay-Stockfish19-all-seven.pgn), one per checkpoint. Game length varies even among stronger engines.

## What was trained

The chess network started with random weights, seed 15092026. It has 3,716,051 trainable parameters, ten residual blocks, 128 channels, squeeze-and-excitation, and move and win/draw/loss outputs. We trained it with PyTorch on public self-play records and later added tactical puzzles. [Leela Chess Zero](https://github.com/LeelaChessZero/lc0/releases/tag/v0.33.0-rc0) provided the network format, inference, rules and search. Stockfish was an opponent and a post-game analyst. The early proposal to fine-tune public weights was dropped. No pretrained weights initialized Relay.

The final featured model saw 198,400,000 training examples, including repeats, from 50,516,385 distinct records. On validation data, before search, its first move matched the recorded teacher choice on 19,448 of 40,767 game positions, up from 4.98% to 47.71%. It chose the first solution move in 12,816 of 18,349 puzzles, up from 4.85% to 69.85%. These figures measure one decision per position. Model selection used this validation data.

## Playing strength

In the [256-game comparison](https://raw.githubusercontent.com/millZach/agent-demos/ddedbd1b9f8d2ee0c5fa2c6ea56854a8cdcdebf7/prompts/relay-chess/generations/gpt-6.3-astra-codex/Relay-learning-256.pgn), each pair of versions played 32 openings twice with colors reversed. Both sides requested 256 nodes per move. Scores are from the newer version's perspective.

| Training examples, newer vs. earlier | Wins | Draws | Losses | Points out of 64 |
|---|---:|---:|---:|---:|
| 524,288 vs. initialization | 63 | 0 | 1 | 63 |
| 4,194,304 vs. 524,288 | 60 | 0 | 4 | 60 |
| 34,816,000 vs. 4,194,304 | 61 | 2 | 1 | 62 |
| 103,360,000 vs. 34,816,000 | 35 | 20 | 9 | 45 |

In the [300-game benchmark](https://raw.githubusercontent.com/millZach/agent-demos/ddedbd1b9f8d2ee0c5fa2c6ea56854a8cdcdebf7/prompts/relay-chess/generations/gpt-6.3-astra-codex/Relay-rating-103M.pgn), the 103.36 million network at 256 nodes played Stockfish 13 from 50 openings with both colors at each limit. It scored 37 wins, 33 draws and 30 losses against 5,000 nodes. At 10,000 nodes it scored 19 wins, 23 draws and 58 losses. At 20,000 nodes it scored one win, 21 draws and 78 losses. These matches do not rate the 198.4 million model.

## Did the math help?

We tested whether to sharpen the prior move probabilities. The fitted setting improved a prediction metric but scored only 31 wins, 55 draws and 42 losses against the ordinary setting in [128 games](https://raw.githubusercontent.com/millZach/agent-demos/ddedbd1b9f8d2ee0c5fa2c6ea56854a8cdcdebf7/prompts/relay-chess/generations/gpt-6.3-astra-codex/Relay-temperature.pgn). The ordinary setting stayed in place.

When three training stages disagreed on the first move, a position was more likely to contain a move getting little support from the teacher. Among 4,076 flagged positions, 866 met that definition versus about 529 expected by chance. Letting the weighted vote choose the move itself fixed 936 teacher mismatches and introduced 1,015. A separate replay of retained search logs at 103.36 million examples found no consistent advantage to allocating more calculation by disagreement. This is a lead for selecting positions to study. No playing-strength gain was established.

## Production and limits

GPT-6.3 Astra ran in Codex with persistent reasoning on 2026-12-23. One shared RTX 5090 at a time carried out training. CPU tools rebuilt the replays from PGNs and generated original chess artwork, motion, music and effects. The videos are 1920 × 1080 at 30 fps with stereo audio. We checked all 64 squares at every move landing in both films against legal play. The edit compresses thinking time. No engine had access to the opponent's analysis while playing.

The rental ended during another training phase. The feature uses the best validation result among fully evaluated, preserved stages. The separate sealed evaluation, a direct 198.4 million versus 103.36 million match and the proposed timed tournament were never completed. The archived results contain no win over Stockfish 19.

## Sources and credits

- The [Leela Chess Zero training data](https://storage.lczero.org/files/training_data/cleanvisits-bt4tf13g-v7op1/) come from the project and its contributors under the [Open Database License](https://opendatacommons.org/licenses/odbl/1-0/) and [Database Contents License](https://opendatacommons.org/licenses/dbcl/1-0/).
- [Lichess puzzles](https://database.lichess.org/#puzzles) are available under CC0. The matches use [Stockfish opening books](https://github.com/official-stockfish/books/tree/37751b08db745aa02babfa74056dd1168b9da803).
- Official releases of [Stockfish 19](https://github.com/official-stockfish/Stockfish/releases/tag/sf_19) and [Stockfish 13](https://github.com/official-stockfish/Stockfish/releases/tag/sf_13) served different purposes in the experiment.
- The film uses Instrument Serif, DM Sans and IBM Plex Mono under the SIL Open Font License.
