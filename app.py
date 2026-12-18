import streamlit as st
from src.welcome import show_welcome_screen
if show_welcome_screen():
    st.stop()




import streamlit as st
from src.ui import setup

setup("Coupon")   # style, thème et connexion, une seule fois pour toutes les pages

pg = st.navigation([
    st.Page("views/coupon.py", title="Coupon", icon=":material/receipt_long:", default=True),
    st.Page("views/prediction.py", title="Prédiction", icon=":material/sports_soccer:"),
])
pg.run()



