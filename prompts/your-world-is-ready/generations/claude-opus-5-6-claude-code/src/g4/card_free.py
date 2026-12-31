"""The graphics card on the second machine: nobody stands in line there (g4/farm.py says how many jobs run). Takes the place of common/card.py in the copy that goes to it; the same calls."""
import contextlib


@contextlib.contextmanager
def card(minutes=9.5, small=False):
    yield


def mine_gb():
    return 0.0


def free_gb():
    return 99.0


def give_back():
    pass
