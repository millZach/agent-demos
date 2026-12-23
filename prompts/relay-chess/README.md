# Relay learns chess

**Category:** `coding-reasoning`

**Summary:** Train a chess network from scratch, measure its progress and film the games against Stockfish.

## Films and evidence

[Relay learns chess](https://raw.githubusercontent.com/millZach/agent-demos/ddedbd1b9f8d2ee0c5fa2c6ea56854a8cdcdebf7/prompts/relay-chess/generations/gpt-6.3-astra-codex/final.mp4) follows a network from its first move to a complete game against Stockfish 19. The film runs 5 minutes and 22 seconds.

[Three pawns, one square](https://raw.githubusercontent.com/millZach/agent-demos/ddedbd1b9f8d2ee0c5fa2c6ea56854a8cdcdebf7/prompts/relay-chess/generations/gpt-6.3-astra-codex/Relay-win.mp4) shows a separate win over Stockfish 13 at a fixed search limit. It was Relay’s only win in 100 games at that setting.

[Results, limits, captions and game records](generations/gpt-6.3-astra-codex/NOTES.md) cover 691 games. Stockfish 19 won all seven games played against it.

## Prompt

Read the [original questions and follow-up instructions](prompt.md). The last training decision was to start from random weights.

## Generations

<!-- GENERATIONS:START -->
| Model / Run | Harness | Reasoning Effort | Date | Live / Artifacts | Notes |
|---|---|---|---|---|---|
| [GPT-6.3 Astra (Codex)](generations/gpt-6.3-astra-codex/) | `codex` | `persistent` | 2026-12-23 | [Folder](generations/gpt-6.3-astra-codex/) · [Notes](generations/gpt-6.3-astra-codex/NOTES.md) | Relay learned from random weights. The film follows a bishop mistake through training and a complete game against Stockfish 19. A separate replay shows its only win in 100 games against Stockfish 13 at the stated limit. |
<!-- GENERATIONS:END -->
