import math


def compute_idf(rarity: int, nb_docs: int) -> float:
    return math.log(1 + ((nb_docs - rarity + 0.5) / (rarity + 0.5)))


def compute_token_score(rarity: int, nb_docs: int) -> float:
    return compute_idf(rarity, nb_docs) * (() / ())
