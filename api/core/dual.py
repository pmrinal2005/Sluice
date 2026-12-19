def update_mu(mu: int, cost_ewma: float, target: float, eta: float) -> int:
    return max(0, min(1000000, round(mu + eta * (cost_ewma - target))))
