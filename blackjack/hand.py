from __future__ import annotations

from typing import Iterable, Tuple


def card_value(rank: str) -> int:
    r = rank.upper()
    if r == "A":
        return 11  # initially treat Ace as 11
    if r in {"J", "Q", "K"}:
        return 10
    return int(r)


def hand_total(cards: Iterable[str]) -> Tuple[int, bool]:
    """Return best total <= 21 if possible, and whether it is soft.

    - Counts Aces as 11 where possible, downgrading to 1 to avoid bust.
    - Returns (total, is_soft)
    """
    total = 0
    aces = 0
    for c in cards:
        v = card_value(c)
        if c.upper() == "A":
            aces += 1
        total += v
    # Downgrade Aces from 11 to 1 until not bust
    soft = aces > 0
    while total > 21 and aces > 0:
        total -= 10
        aces -= 1
    # If any Ace still counted as 11, it's soft
    soft = aces > 0
    return total, soft


def is_blackjack(cards: Iterable[str]) -> bool:
    cards = list(cards)
    if len(cards) != 2:
        return False
    ranks = {c.upper() for c in cards}
    return ("A" in ranks) and (any(r in ranks for r in ["10", "J", "Q", "K"]))


def is_bust(cards: Iterable[str]) -> bool:
    total, _ = hand_total(cards)
    return total > 21

