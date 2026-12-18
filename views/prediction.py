import pandas as pd
import streamlit as st
from src.model_goals import fit, expected_goals, score_matrix, markets

user = st.session_state["user"]

@st.cache_data
def load():
    return pd.read_csv("data/processed/epl.csv", parse_dates=["Date"])

@st.cache_resource
def get_model():
    return fit(load())

df = load()
model = get_model()
teams = sorted(set(df["HomeTeam"]) | set(df["AwayTeam"]))

st.title("Prédiction d'un match")
st.caption("Salut %s. Modèle de Poisson entraîné sur %d matchs." % (user["pseudo"], len(df)))

c1, c2 = st.columns(2)
home = c1.selectbox("Équipe à domicile", teams, index=teams.index("Arsenal") if "Arsenal" in teams else 0)
away = c2.selectbox("Équipe extérieure", teams, index=teams.index("Chelsea") if "Chelsea" in teams else 1)

if home == away:
    st.warning("Choisis deux équipes différentes.")
    st.stop()

lh, la = expected_goals(model, home, away)
M = score_matrix(lh, la)
p = markets(M)

st.subheader("%s - %s" % (home, away))
st.write("Buts attendus : **%.2f - %.2f**" % (lh, la))

m1, m2, m3 = st.columns(3)
m1.metric("Victoire " + home, "%.1f %%" % (100 * p["home"]), "cote juste %.2f" % (1 / p["home"]), delta_color="off")
m2.metric("Nul", "%.1f %%" % (100 * p["draw"]), "cote juste %.2f" % (1 / p["draw"]), delta_color="off")
m3.metric("Victoire " + away, "%.1f %%" % (100 * p["away"]), "cote juste %.2f" % (1 / p["away"]), delta_color="off")

m4, m5 = st.columns(2)
m4.metric("Over 2.5 buts", "%.1f %%" % (100 * p["over25"]), "cote juste %.2f" % (1 / p["over25"]), delta_color="off")
m5.metric("Les 2 marquent", "%.1f %%" % (100 * p["btts"]), "cote juste %.2f" % (1 / p["btts"]), delta_color="off")

st.subheader("Scores les plus probables")
scores = sorted(((i, j, M[i, j]) for i in range(6) for j in range(6)), key=lambda x: -x[2])[:6]
st.table(pd.DataFrame({"Score": ["%d-%d" % (i, j) for i, j, _ in scores],
                       "Probabilité": ["%.1f %%" % (100 * v) for _, _, v in scores]}))

st.info("Ces probabilités ne sont pas encore évaluées : le modèle n'a pas été testé sur des matchs qu'il n'a jamais vus.")
