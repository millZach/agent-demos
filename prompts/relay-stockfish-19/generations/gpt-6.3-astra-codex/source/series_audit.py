"""Check the public format of a Relay match without consulting another engine.

Python 3.11+, python-chess and NumPy. Input is a PGN, never model weights.
Usage: python series_audit.py direct games.pgn
       python series_audit.py incumbent games.pgn
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

import chess
import chess.pgn
import numpy as np


def require(ok: bool, message: str) -> None:
    if not ok:
        raise ValueError(message)


def games(stream):
    while True:
        game = chess.pgn.read_game(stream)
        if game is None:
            return
        require(not game.errors, "PGN parser reported a problem")
        yield game


def score(result: str, white: bool) -> int:
    """A win is two half-points."""
    require(result in ("1-0", "0-1", "1/2-1/2"), "Unfinished or unknown result")
    white_score = {"1-0": 2, "0-1": 0, "1/2-1/2": 1}[result]
    return white_score if white else 2 - white_score


def check_end(board, result):
    if board.is_checkmate():
        expected = "0-1" if board.turn == chess.WHITE else "1-0"
        require(result == expected, "Result disagrees with checkmate")
        return "mate"
    require(result == "1/2-1/2", "Decisive result lacks a checkmate")
    for condition, name in (
        (board.is_stalemate, "stalemate"),
        (board.is_insufficient_material, "insufficient material"),
        (board.is_fifty_moves, "fifty-move rule"),
        (lambda: board.is_repetition(3), "threefold repetition"),
    ):
        if condition():
            return name
    raise ValueError("No supported rule draw at final position")


@dataclass(frozen=True)
class Record:
    white: bool
    start: str
    book: tuple[str, ...]
    points: int
    ending: str
    moves: int


def replay(game, white, book_size, *, timed=False):
    """The referee in this experiment adjudicates after completed moves.

    A flag or an interruption needs the original engine log and fails closed
    here. Check movetime arithmetic only where both sides have equal clocks.
    """
    require(game.board() == chess.Board(), "Expected a movelist from move one")
    board = game.board()
    clocks = {chess.WHITE: 60.0, chess.BLACK: 60.0}
    book = []
    start = board.board_fen()
    for i, node in enumerate(game.mainline(), 1):
        require(node.move in board.legal_moves, f"Illegal move at ply {i}")
        if i <= book_size:
            book.append(node.move.uci())
        elif timed:
            left, used = node.clock(), node.emt()
            require(left is not None and used is not None, f"Missing clock at ply {i}")
            require(0 <= used <= clocks[board.turn] + .002, "Clock expired or negative")
            expected = clocks[board.turn] - used + .6
            # The PGN serializes three separate values at millisecond precision.
            require(abs(left - expected) < .0021, f"Clock mismatch at ply {i}")
            clocks[board.turn] = left
        board.push(node.move)
        if i == book_size:
            start = board.board_fen()
    played = board.ply() - book_size
    require(played > 0, "No moves after assigned start")
    if "PlyCount" in game.headers:
        require(board.ply() == int(game.headers["PlyCount"]), "Wrong ply count")
    result = game.headers["Result"]
    end = check_end(board, result)
    return Record(white, start, tuple(book), score(result, white), end, played)


def summary(rows):
    counts = Counter(row.points for row in rows)
    return dict(games=len(rows), wins=counts[2], draws=counts[1], losses=counts[0],
                points=counts[2] + counts[1] / 2)


def pairs(rows):
    require(len(rows) % 2 == 0 and len(rows) > 0, "Incomplete pairs")
    starts = set()
    for first, second in zip(rows[::2], rows[1::2], strict=True):
        require(first.white != second.white, "No color reversal")
        require(first.start == second.start and first.book == second.book, "Changed opening")
        require(first.start not in starts, "Repeated starting piece placement")
        starts.add(first.start)
        yield (first.points + second.points) / 2


def interval(totals, seed, fixed=None):
    """Resample opening pairs, with the optional first pair always present."""
    size = len(totals)
    rng = np.random.default_rng(seed)
    sample = np.asarray(totals)[rng.integers(0, size, (20_000, size))].sum(1)
    games = 2 * size
    if fixed is not None:
        sample += fixed
        games += 2
    return np.quantile(sample / games, [.025, .975]).tolist()


def audit(stream, direct):
    rows = []
    players = None
    for i, game in enumerate(games(stream), 1):
        h = game.headers
        require(int(h["Round"]) == i and int(h["Pair"]) == (i+1)//2, "Round or pair order")
        book_size = 0 if direct and i <= 2 else 16
        require(int(h["BookPlies"]) == book_size, "Unexpected book length")
        if direct:
            require(h["TimeControl"] == "60+0.6", "Different clock")
            require((h["White"] == "Stockfish 19") != (h["Black"] == "Stockfish 19"),
                    "Expected Stockfish 19 on exactly one side")
            white = h["Black"] == "Stockfish 19"
            require(h["White" if white else "Black"].startswith("Relay "), "Wrong opponent")
        else:
            require(h["NodeBudgets"] == "Both Lc0 engines 256", "Different search budget")
            require((h["White"] == "Relay phase 11") != (h["Black"] == "Relay phase 11"),
                    "Expected exactly one incumbent")
            white = h["Black"] == "Relay phase 11"
        ids = (h["RelaySHA256"], h["ControlSHA256"], h["White" if white else "Black"])
        if players is None:
            players = ids
        require(ids == players and ids[0] != ids[1], "Player changed within match")
        rows.append(replay(game, white, book_size, timed=direct))
    size = len(rows)
    require(size in ((2, 18, 34, 50) if direct else (256,)), "Unexpected match length")
    totals = list(pairs(rows))
    report = dict(total=summary(rows), moves=sum(r.moves for r in rows),
                  endings=dict(Counter(r.ending for r in rows)),
                  white=summary([r for r in rows if r.white]),
                  black=summary([r for r in rows if not r.white]))
    if direct:
        report.update(complete=size == 50, initial=summary(rows[:2]), book=summary(rows[2:]))
        if size == 50:
            report["paired_95"] = {
                "book": interval(totals[1:], 67120478),
                "with_fixed_initial_pair": interval(totals[1:], 67120478, totals[0]),
            }
    else:
        low, high = interval(totals, 67120472)
        report.update(paired_95=[low, high],
                      gain=bool(sum(totals) / size >= .51 and low > .5))
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("direct", "incumbent"))
    parser.add_argument("pgn", type=Path)
    args = parser.parse_args()
    with args.pgn.open(encoding="utf8") as stream:
        print(json.dumps(audit(stream, args.mode == "direct"), indent=2))
