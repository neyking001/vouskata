import streamlit as st
from src.load_data import load_fixtures
from src.coupon import build_safe_coupon

def render_coupon():
    st.title("Générateur de coupon")

    with st.spinner("Chargement des matchs et des cotes..."):
        df, source = load_fixtures()

    if df.empty:
        st.error("Aucun match disponible pour le moment.")
        return

    st.success(f"{len(df)} matchs chargés — Cotes : **{source}**")

    # 1. Filtres Jour & Ligue
    st.subheader("1. Choisir le jour et la ligue")
    f1, f2 = st.columns(2)
    with f1:
        jours_dispos = ["Tous les jours"] + list(dict.fromkeys(df["Jour"].tolist()))
        choix_jour = st.selectbox("Jour du match", jours_dispos)
    with f2:
        ligues_dispos = ["Toutes les ligues"] + sorted(df["Div"].unique().tolist())
        choix_ligue = st.selectbox("Ligue / Compétition", ligues_dispos)

    df_filtre = df.copy()
    if choix_jour != "Tous les jours":
        df_filtre = df_filtre[df_filtre["Jour"] == choix_jour]
    if choix_ligue != "Toutes les ligues":
        df_filtre = df_filtre[df_filtre["Div"] == choix_ligue]

    # Option pour choisir des matchs précis dans la liste filtrée
    df_filtre["Affiche"] = df_filtre["HomeTeam"] + " vs " + df_filtre["AwayTeam"] + " (" + df_filtre["Div"] + ")"
    matchs_choisis = st.multiselect(
        "Filtrer des matchs précis (laisser vide pour utiliser tous les matchs filtrés ci-dessous)",
        options=df_filtre["Affiche"].tolist()
    )
    if matchs_choisis:
        df_filtre = df_filtre[df_filtre["Affiche"].isin(matchs_choisis)]

    # 2. Paramètres de cote et génération
    st.subheader("2. Définir la cote du coupon")
    c1, c2 = st.columns(2)
    with c1:
        target_odd = st.number_input("Cote totale souhaitée", min_value=1.2, max_value=200.0, value=5.0, step=0.5)
    with c2:
        min_conf = st.slider("Sécurité minimale par match (%)", min_value=50, max_value=85, value=64, step=2)

    marches = st.multiselect(
        "Types de paris autorisés",
        options=["1X2", "Double Chance", "Buts (Over/Under)", "BTTS"],
        default=["1X2", "Double Chance", "Buts (Over/Under)", "BTTS"]
    )

    if st.button("Générer le coupon", type="primary", use_container_width=True):
        coupon_df, total_odd, win_prob = build_safe_coupon(df_filtre, target_odd=target_odd, min_prob=min_conf / 100, allowed_types=marches)

        if coupon_df.empty:
            st.warning("Aucun match ne correspond à ce niveau de sécurité. Baisse légèrement le curseur de sécurité ou élargis les ligues.")
        else:
            st.subheader("Ticket généré")
            m1, m2, m3 = st.columns(3)
            m1.metric("Cote Totale", f"{total_odd}")
            m2.metric("Matchs", f"{len(coupon_df)}")
            m3.metric("Confiance estimée", f"{win_prob}%")
            st.dataframe(coupon_df, use_container_width=True, hide_index=True)
            st.session_state["last_coupon"] = coupon_df

    if "last_coupon" in st.session_state and not st.session_state["last_coupon"].empty:
        b1, b2 = st.columns(2)
        with b1:
            st.link_button("Ouvrir betPawa Bénin ↗", "https://betpawa.bj", use_container_width=True)
        with b2:
            st.link_button("Ouvrir 1xBet ↗", "https://1xbet.com", use_container_width=True)

    # 3. Tableau complet des matchs et cotes
    st.subheader(f"3. Matchs et cotes disponibles ({len(df_filtre)})")
    st.dataframe(
        df_filtre[["Jour", "Date", "Div", "HomeTeam", "AwayTeam", "Odd_H", "Odd_D", "Odd_A"]],
        use_container_width=True,
        hide_index=True
    )

if __name__ == "__main__":
    render_coupon()
