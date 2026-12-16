"""Code calculated capacity trend using visibly simulated sample data."""

SIMULATED_CAPACITY = [
    {"day": 0, "used_pct": 62},
    {"day": 30, "used_pct": 64},
    {"day": 60, "used_pct": 67},
    {"day": 90, "used_pct": 69},
]


def forecast_capacity(points: list[dict] = SIMULATED_CAPACITY) -> dict:
    """Fit a line and report an interval from observed adjacent slopes."""
    if len(points) < 2:
        return {"slope_pct_per_day": 0.0, "days_to_90": None,
                "days_to_90_interval": None, "hypotheses": [],
                "confidence": "faible", "cause": "Cause non établie"}
    xs = [float(item["day"]) for item in points]
    ys = [float(item["used_pct"]) for item in points]
    mean_x, mean_y = sum(xs) / len(xs), sum(ys) / len(ys)
    denom = sum((x - mean_x) ** 2 for x in xs)
    slope = sum((x - mean_x) * (y - mean_y) for x, y in zip(xs, ys)) / denom if denom else 0
    days = (90 - ys[-1]) / slope if slope > 0 else None
    adjacent_slopes = [
        (ys[i] - ys[i - 1]) / (xs[i] - xs[i - 1])
        for i in range(1, len(xs)) if xs[i] > xs[i - 1]
    ]
    positive_slopes = [value for value in adjacent_slopes if value > 0]
    interval = None
    if positive_slopes and ys[-1] < 90:
        remaining = 90 - ys[-1]
        interval = [round(remaining / max(positive_slopes)),
                    round(remaining / min(positive_slopes))]
    confidence = "faible" if len(points) < 6 else "modérée"
    return {"slope_pct_per_day": round(slope, 4),
            "days_to_90": round(days) if days is not None and days > 0 else None,
            "days_to_90_interval": interval,
            "hypotheses": [{
                "rang": 1,
                "hypothese": "Hausse linéaire de la capacité utilisée (données simulées)",
                "preuves": ["SIMULATED_CAPACITY", f"{len(points)} points entre jour {xs[0]:g} et jour {xs[-1]:g}"],
                "confiance": confidence,
            }],
            "confidence": confidence,
            "cause": "Cause non établie : les données simulées ne contiennent pas de preuve de cause."}
