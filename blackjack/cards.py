from __future__ import annotations

import random
from typing import List, Sequence

# Card ranks used (no suits needed for Blackjack odds)
RANKS: List[str] = [
    "A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K"
]

TEN_RANKS = {"10", "J", "Q", "K"}


def build_shoe(num_decks: int, rng: random.Random | None = None) -> List[str]:
    rng = rng or random.Random()
    # 4 suits per rank per deck
    shoe: List[str] = []
    for _ in range(num_decks):
        for _suit in range(4):
            shoe.extend(RANKS)
    rng.shuffle(shoe)
    return shoe


def remove_known_cards_from_shoe(shoe: List[str], known_cards: Sequence[str]) -> None:
    """Remove specific known ranks from the shoe (first occurrence per card)."""
    for card in known_cards:
        try:
            shoe.remove(card.upper())
        except ValueError:
            # Card not found (e.g., user-provided more known cards than a shoe holds)
            pass


def draw_card(shoe: List[str]) -> str:
    if not shoe:
        raise RuntimeError("Shoe is empty; cannot draw.")
    return shoe.pop()

