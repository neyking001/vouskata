import math
import pandas as pd

def _poisson_pmf(k: int, lam: float) -> float:
    return (lam ** k) * math.exp(-lam) / math.factorial(k)

def _estimate_xg(p_h: float, p_d: float, p_a: float, league: str) -> tuple[float, float]:
    # Ajuste l'intensité offensive selon la ligue et la probabilité du nul
    high_scoring = any(k in league for k in ["Bundesliga", "Eredivisie", "Saudi", "MLS", "Premier League"])
    low_scoring = any(k in league for k in ["Serie B", "Ligue 2", "LaLiga 2", "Serie A"])

    base_goals = 2.85 if high_scoring else (2.25 if low_scoring else 2.55)
    if p_d > 0.30:
        base_goals -= 0.35
    elif p_d < 0.25:
        base_goals += 0.25

    diff = (p_h - p_a) * 1.65
    lam_h = max(0.30, min(3.4, (base_goals / 2.0) + (diff / 2.0)))
    lam_a = max(0.25, min(3.0, (base_goals / 2.0) - (diff / 2.0)))
    return lam_h, lam_a

def _goal_probs(lam_h: float, lam_a: float) -> dict[str, float]:
    p_o15 = p_o25 = p_u25 = p_u35 = p_btts = 0.0
    for h in range(8):
        ph = _poisson_pmf(h, lam_h)
        for a in range(8):
            p = ph * _poisson_pmf(a, lam_a)
            tot = h + a
            if tot >= 2: p_o15 += p
            if tot >= 3: p_o25 += p
            if tot <= 2: p_u25 += p
            if tot <= 3: p_u35 += p
            if h >= 1 and a >= 1: p_btts += p
    return {
        "Plus de 1.5 buts": p_o15,
        "Plus de 2.5 buts": p_o25,
        "Moins de 2.5 buts": p_u25,
        "Moins de 3.5 buts": p_u35,
        "Les 2 équipes marquent : Oui": p_btts,
        "Les 2 équipes marquent : Non": 1.0 - p_btts,
    }

def build_safe_coupon(
    df: pd.DataFrame,
    target_odd: float = 5.0,
    min_prob: float = 0.62,
    allowed_types: list[str] | None = None,
) -> tuple[pd.DataFrame, float, float]:
    all_candidates = []

    for _, row in df.iterrows():
        match_name = f"{row['HomeTeam']} vs {row['AwayTeam']}"
        league = str(row.get("Div", "N/A"))
        date = str(row.get("Date", ""))

        odd_h, odd_d, odd_a = float(row["Odd_H"]), float(row["Odd_D"]), float(row["Odd_A"])
        inv_h, inv_d, inv_a = 1 / odd_h, 1 / odd_d, 1 / odd_a
        tot = inv_h + inv_d + inv_a
        p_h, p_d, p_a = inv_h / tot, inv_d / tot, inv_a / tot

        lam_h, lam_a = _estimate_xg(p_h, p_d, p_a, league)
        gp = _goal_probs(lam_h, lam_a)

        picks = []

        # 1. Victoire claire
        if p_h >= 0.58 and 1.24 <= odd_h <= 1.72:
            picks.append(("1X2", "1 (Victoire Domicile)", p_h, odd_h))
        elif p_a >= 0.56 and 1.26 <= odd_a <= 1.78:
            picks.append(("1X2", "2 (Victoire Extérieur)", p_a, odd_a))

        # 2. Double Chance sur avantage modéré
        if 0.42 <= p_h < 0.60:
            p_dc = p_h + p_d
            o_dc = round(0.94 / p_dc, 2)
            if 1.18 <= o_dc <= 1.58:
                picks.append(("Double Chance", "1X (Domicile ou Nul)", p_dc, o_dc))
        if 0.40 <= p_a < 0.58:
            p_dc = p_a + p_d
            o_dc = round(0.94 / p_dc, 2)
            if 1.20 <= o_dc <= 1.62:
                picks.append(("Double Chance", "X2 (Extérieur ou Nul)", p_dc, o_dc))

        # 3. Buts & BTTS adaptés au match
        for m_type, label, prob in [
            ("Buts (Over/Under)", "Plus de 1.5 buts", gp["Plus de 1.5 buts"]),
            ("Buts (Over/Under)", "Plus de 2.5 buts", gp["Plus de 2.5 buts"]),
            ("Buts (Over/Under)", "Moins de 2.5 buts", gp["Moins de 2.5 buts"]),
            ("Buts (Over/Under)", "Moins de 3.5 buts", gp["Moins de 3.5 buts"]),
            ("BTTS", "Les 2 équipes marquent : Oui", gp["Les 2 équipes marquent : Oui"]),
            ("BTTS", "Les 2 équipes marquent : Non", gp["Les 2 équipes marquent : Non"]),
        ]:
            odd = round(0.93 / max(0.05, prob), 2)
            if 1.22 <= odd <= 2.05:
                picks.append((m_type, label, prob, odd))

        if allowed_types:
            picks = [p for p in picks if p[0] in allowed_types]

        for m_type, label, prob, odd in picks:
            if prob >= min_prob:
                all_candidates.append({
                    "Date": date,
                    "Ligue": league,
                    "Match": match_name,
                    "Marché": m_type,
                    "Pari": label,
                    "Cote": round(odd, 2),
                    "Confiance (%)": round(prob * 100, 1),
                    "prob": prob,
                })

    if not all_candidates:
        return pd.DataFrame(), 1.0, 0.0

    # Sélection intelligente : un seul pari par match, en équilibrant les marchés du coupon
    chosen = []
    used_matches = set()
    label_counts = {}
    current_odd = 1.0
    combined_prob = 1.0

    while current_odd < target_odd:
        best_item = None
        best_score = -999.0

        for item in all_candidates:
            if item["Match"] in used_matches:
                continue
            # Évite de répéter le même intitulé de pari plus de 2 fois dans le coupon
            rep = label_counts.get(item["Pari"], 0)
            if rep >= 2 and len(all_candidates) > 12:
                penalty = 0.25
            else:
                penalty = rep * 0.07

            score = item["prob"] - penalty
            if score > best_score:
                best_score = score
                best_item = item

        if not best_item:
            break

        chosen.append(best_item)
        used_matches.add(best_item["Match"])
        label_counts[best_item["Pari"]] = label_counts.get(best_item["Pari"], 0) + 1
        current_odd *= best_item["Cote"]
        combined_prob *= best_item["prob"]

    res_df = pd.DataFrame(chosen).drop(columns=["prob"])
    return res_df, round(current_odd, 2), round(combined_prob * 100, 1)
