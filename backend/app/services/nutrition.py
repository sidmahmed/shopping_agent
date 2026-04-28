def compute_health_score(
    calories: float | None = None,
    protein_g: float | None = None,
    fat_g: float | None = None,
    fiber_g: float | None = None,
    sugar_g: float | None = None,
    sodium_mg: float | None = None,
) -> float:
    score = 50.0
    if fiber_g and fiber_g > 5:
        score += 20
    if protein_g and protein_g > 10:
        score += 15
    if sugar_g and sugar_g > 15:
        score -= 15
    if sodium_mg and sodium_mg > 600:
        score -= 10
    if fat_g and fat_g > 10:
        score -= 10
    if calories and calories < 150:
        score += 10
    return max(0, min(100, score))
