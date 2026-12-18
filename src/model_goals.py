import sys
import numpy as np
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf
from scipy.stats import poisson

def to_long(df):
    """Un match = 2 lignes : buts de l'equipe a domicile, buts de l'equipe exterieure."""
    home = pd.DataFrame({"team": df["HomeTeam"], "opp": df["AwayTeam"], "home": 1, "goals": df["FTHG"]})
    away = pd.DataFrame({"team": df["AwayTeam"], "opp": df["HomeTeam"], "home": 0, "goals": df["FTAG"]})
    return pd.concat([home, away], ignore_index=True)

def fit(df):
    return smf.glm("goals ~ home + C(team) + C(opp)", data=to_long(df),
                   family=sm.families.Poisson()).fit()

def expected_goals(model, home_team, away_team):
    h = pd.DataFrame({"team": [home_team], "opp": [away_team], "home": [1]})
    a = pd.DataFrame({"team": [away_team], "opp": [home_team], "home": [0]})
    return float(model.predict(h).iloc[0]), float(model.predict(a).iloc[0])

def score_matrix(lh, la, max_goals=10):
    """M[i, j] = probabilite que le score soit i-j (domicile - exterieur)."""
    g = np.arange(max_goals + 1)
    M = np.outer(poisson.pmf(g, lh), poisson.pmf(g, la))
    return M / M.sum()

def markets(M):
    total = np.add.outer(np.arange(M.shape[0]), np.arange(M.shape[1]))
    return {
        "home": np.tril(M, -1).sum(),
        "draw": np.trace(M),
        "away": np.triu(M, 1).sum(),
        "over25": M[total >= 3].sum(),
        "btts": M[1:, 1:].sum(),
    }

if __name__ == "__main__":
    df = pd.read_csv("data/processed/epl.csv", parse_dates=["Date"])
    model = fit(df)
    print("avantage du terrain : x%.2f buts" % np.exp(model.params["home"]))

    if len(sys.argv) == 3:
        home_team, away_team = sys.argv[1], sys.argv[2]
    else:
        last = df.iloc[-1]
        home_team, away_team = last["HomeTeam"], last["AwayTeam"]

    teams = set(df["HomeTeam"]) | set(df["AwayTeam"])
    for t in (home_team, away_team):
        if t not in teams:
            sys.exit("equipe inconnue : %s\nEquipes dispo : %s" % (t, sorted(teams)))

    lh, la = expected_goals(model, home_team, away_team)
    p = markets(score_matrix(lh, la))
    print("\n%s - %s" % (home_team, away_team))
    print("buts attendus : %.2f - %.2f" % (lh, la))
    for name, label in [("home", "victoire dom"), ("draw", "nul"), ("away", "victoire ext"),
                        ("over25", "over 2.5"), ("btts", "les 2 marquent")]:
        print("%-15s %5.1f %%   (cote juste %.2f)" % (label, 100 * p[name], 1 / p[name]))
