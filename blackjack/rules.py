from dataclasses import dataclass


@dataclass(frozen=True)
class TableRules:
    """Configurable Blackjack table rules.

    Defaults: 6 decks, S17, 3:2 BJ, peek, double on any two, no splits/surrender.
    """

    num_decks: int = 6
    dealer_hits_soft_17: bool = False  # False means S17
    blackjack_payout: float = 1.5      # 3:2
    dealer_peeks: bool = True
    allow_double: bool = True
    allow_double_after_hit: bool = False  # Standard: double only on first two cards
    allow_split: bool = True
    allow_resplit: bool = False  # keep simple: single split by default
    double_after_split: bool = True  # DAS
    allow_surrender: bool = True  # late surrender

    def __post_init__(self) -> None:
        if self.num_decks <= 0:
            raise ValueError("num_decks must be positive")
        if self.blackjack_payout <= 0:
            raise ValueError("blackjack_payout must be positive")

