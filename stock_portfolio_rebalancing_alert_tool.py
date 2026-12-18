"""Stock Portfolio Rebalancing Alert Tool - stdlib only."""
from dataclasses import dataclass, field

@dataclass
class Holding:
    symbol: str
    asset_class: str
    units: float
    price: float
    @property
    def value(self):
        return self.units * self.price

@dataclass
class Portfolio:
    holdings: list = field(default_factory=list)
    targets: dict = field(default_factory=dict)   # asset_class -> target %
    threshold_pct: float = 5.0

    def total(self):
        return sum(h.value for h in self.holdings)

    def by_class(self):
        agg = {}
        for h in self.holdings:
            agg[h.asset_class] = agg.get(h.asset_class, 0.0) + h.value
        return agg

    def drift_report(self):
        total, agg, rows = self.total(), self.by_class(), []
        for cls, target in self.targets.items():
            current_value = agg.get(cls, 0.0)
            current_pct = current_value / total * 100 if total else 0
            drift = current_pct - target
            rows.append({"class": cls, "value": round(current_value, 2),
                         "current_pct": round(current_pct, 1), "target_pct": target,
                         "drift": round(drift, 1), "alert": abs(drift) >= self.threshold_pct,
                         "trade": round(total * target / 100.0 - current_value, 2)})
        return sorted(rows, key=lambda r: -abs(r["drift"]))

    def rebalance_trades(self, min_trade=500):
        trades = []
        for r in self.drift_report():
            if abs(r["trade"]) >= min_trade:
                action = "BUY" if r["trade"] > 0 else "SELL"
                trades.append(f"{action} Rs{abs(r['trade']):,.0f} of {r['class']}")
        return trades

    def with_fresh_money(self, amount):
        """Invest new money into underweight classes first (avoids selling/tax)."""
        total_after = self.total() + amount
        agg, plan, left = self.by_class(), {}, amount
        gaps = {cls: max(0.0, total_after * t / 100.0 - agg.get(cls, 0.0))
                for cls, t in self.targets.items()}
        gap_total = sum(gaps.values()) or 1
        for cls, gap in gaps.items():
            plan[cls] = round(amount * gap / gap_total, 2)
        return plan

def demo():
    p = Portfolio(targets={"equity": 60, "debt": 25, "gold": 10, "cash": 5}, threshold_pct=5)
    for h in [Holding("NIFTYBEES", "equity", 900, 260), Holding("FLEXICAP MF", "equity", 5200, 78),
              Holding("GILT MF", "debt", 4000, 32), Holding("GOLDBEES", "gold", 300, 62),
              Holding("SAVINGS", "cash", 1, 45000)]:
        p.holdings.append(h)
    print(f"Portfolio total: Rs{p.total():,.0f}")
    for r in p.drift_report():
        flag = "  <-- ALERT" if r["alert"] else ""
        print(f"  {r['class']:8s} Rs{r['value']:>10,.0f}  {r['current_pct']:5.1f}% vs target "
              f"{r['target_pct']}%  drift {r['drift']:+.1f}%{flag}")
    print("\nRebalancing trades:")
    for t in p.rebalance_trades():
        print(" ", t)
    print("\nInvesting fresh Rs50,000 (no selling):")
    for cls, amt in p.with_fresh_money(50000).items():
        print(f"  {cls:8s} Rs{amt:,.0f}")
    print("Tip: rebalance with fresh money first to avoid capital-gains tax.")


# --- Extra utilities (usable when importing this module) ---

def format_inr(amount):
    """Format a number in Indian style, e.g. 1234567 -> Rs12,34,567."""
    sign = "-" if amount < 0 else ""
    whole = str(int(abs(round(amount))))
    if len(whole) <= 3:
        grouped = whole
    else:
        head, tail = whole[:-3], whole[-3:]
        parts = []
        while len(head) > 2:
            parts.insert(0, head[-2:])
            head = head[:-2]
        if head:
            parts.insert(0, head)
        grouped = ",".join(parts + [tail])
    return f"{sign}Rs{grouped}"

def pct(part, whole, decimals=1):
    """Safe percentage helper that never divides by zero."""
    if not whole:
        return 0.0
    return round(part / whole * 100, decimals)

def clamp(value, low, high):
    """Keep a value inside an inclusive range."""
    return max(low, min(high, value))

def bar(value, maximum, width=24):
    """Small ASCII bar for terminal reports."""
    if maximum <= 0:
        return ""
    filled = int(clamp(value / maximum, 0, 1) * width)
    return "#" * filled + "-" * (width - filled)

def validate_positive(**values):
    """Raise ValueError listing any non-positive numeric inputs."""
    bad = [name for name, v in values.items() if isinstance(v, (int, float)) and v < 0]
    if bad:
        raise ValueError("Negative values not allowed: " + ", ".join(bad))
    return True

if __name__ == "__main__":
    demo()
