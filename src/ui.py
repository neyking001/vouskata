from string import Template

import streamlit as st
from src import auth

ACCENT = "#16A34A"            # couleur principale : change-la ici
FONT = "Plus Jakarta Sans"    # police (Google Fonts)

PALETTES = {
    "dark":  dict(bg="#0F1720", surface="#17212B", text="#E8EEF2", muted="#9AA8B4", border="#26323E"),
    "light": dict(bg="#F6F8FA", surface="#FFFFFF", text="#12202B", muted="#5B6B78", border="#E1E7EC"),
}

CSS = Template("""
<style>
@import url('https://fonts.googleapis.com/css2?family=$font_q:wght@400;500;600;700&display=swap');

.stApp { background: $bg; }
.stApp, .stApp p, .stApp label, .stApp li, .stApp h1, .stApp h2, .stApp h3, .stApp h4,
.stApp button, .stApp input, .stApp textarea, .stApp th, .stApp td,
[data-testid="stMetricValue"], [data-testid="stMetricLabel"] {
    font-family: '$font', sans-serif !important;
}
.stApp, .stApp p, .stApp label, .stApp li, .stApp h1, .stApp h2, .stApp h3, .stApp h4,
[data-testid="stMarkdownContainer"], [data-testid="stMetricValue"], [data-testid="stMetricLabel"],
.stApp th, .stApp td { color: $text !important; }
[data-testid="stCaptionContainer"], [data-testid="stMetricDelta"] { color: $muted !important; }
.stApp h1 { font-weight: 700; letter-spacing: -0.02em; }
.stApp h2, .stApp h3 { font-weight: 600; }
.stApp a { color: $accent; }

[data-testid="stHeader"] { background: transparent; }
[data-testid="stSidebar"] { background: $surface; border-right: 1px solid $border; }

.stApp input[type="text"], .stApp input[type="number"], .stApp textarea,
[data-baseweb="select"] > div, [data-baseweb="input"], [data-baseweb="base-input"] {
    background: $surface !important; color: $text !important;
    border-color: $border !important; border-radius: 10px;
}
[data-baseweb="popover"] ul, [data-baseweb="menu"] { background: $surface !important; }
[data-baseweb="popover"] li { color: $text !important; }

.stApp .stButton > button, .stApp [data-testid="stFormSubmitButton"] > button {
    background: $accent; border: 0; border-radius: 10px; font-weight: 600; padding: .5rem 1rem;
}
.stApp .stButton > button p, .stApp [data-testid="stFormSubmitButton"] > button p { color: #fff !important; }
.stApp .stButton > button:hover, .stApp [data-testid="stFormSubmitButton"] > button:hover { filter: brightness(1.08); }

[data-testid="stMetric"] { background: $surface; border: 1px solid $border; border-radius: 14px; padding: 14px 16px; }
.stApp table { background: $surface; }
.stApp th, .stApp td { border-color: $border !important; }
.block-container { padding-bottom: 4rem; }
.coupon-footer { position: fixed; left: 0; right: 0; bottom: 0; z-index: 99; text-align: center;
    padding: 10px 0; font-size: .85rem; color: $muted; background: $bg; border-top: 1px solid $border; }
@media (max-width: 768px) {
    .block-container { padding: 1rem 0.75rem 4.5rem 0.75rem !important; max-width: 100% !important; }
    h1 { font-size: 1.65rem !important; }
    h2, h3 { font-size: 1.25rem !important; }
    div.stButton > button, div[data-testid="stLinkButton"] > a { width: 100% !important; min-height: 46px !important; font-size: 1rem !important; }
    [data-testid="stMetricValue"] { font-size: 1.35rem !important; }
}
</style>
""")


def _inject_css(theme):
    css = CSS.substitute(PALETTES[theme], accent=ACCENT, font=FONT, font_q=FONT.replace(" ", "+"))
    st.markdown(css, unsafe_allow_html=True)


def _login(user):
    ss = st.session_state
    ss["user"] = user
    st.query_params["u"] = user["email"]
    st.query_params["p"] = user["pseudo"]
    ss["_apply_theme"] = user["theme"]
    for k in ("login_step", "login_email", "login_msg"):
        ss.pop(k, None)
    st.rerun()


def _login_screen():
    ss = st.session_state
    st.title("Coupon")
    st.subheader("Connexion")
    step = ss["login_step"]

    if step == "email":
        with st.form("f_email"):
            email = st.text_input("Ton adresse e-mail")
            go = st.form_submit_button("Recevoir le code")
        if go:
            ok, msg = auth.send_code(email)
            if ok:
                ss["login_email"] = email.strip().lower()
                ss["login_msg"] = msg
                ss["login_step"] = "code"
                st.rerun()
            else:
                st.error(msg)

    elif step == "code":
        st.write("Un code à 6 chiffres a été envoyé à **%s**." % ss["login_email"])
        if ss.get("login_msg"):
            st.info(ss["login_msg"])
        with st.form("f_code"):
            code = st.text_input("Code de vérification", max_chars=6)
            go = st.form_submit_button("Valider")
        if go:
            ok, msg = auth.verify_code(ss["login_email"], code)
            if not ok:
                st.error(msg)
            else:
                u = auth.get_user(ss["login_email"])
                if u:
                    _login(u)
                ss["login_step"] = "pseudo"
                st.rerun()
        c1, c2 = st.columns(2)
        if c1.button("Renvoyer le code"):
            ok, msg = auth.send_code(ss["login_email"])
            if ok:
                ss["login_msg"] = msg
                st.rerun()
            else:
                st.error(msg)
        if c2.button("Changer d'e-mail"):
            ss["login_step"] = "email"
            st.rerun()

    else:  # pseudo
        st.write("Bienvenue ! Choisis ton pseudo.")
        with st.form("f_pseudo"):
            pseudo = st.text_input("Pseudo", max_chars=20)
            go = st.form_submit_button("Créer mon compte")
        if go:
            theme = "dark" if ss.get("dark", True) else "light"
            u, err = auth.create_user(ss["login_email"], pseudo, theme)
            if u:
                _login(u)
            else:
                st.error(err)


def setup(page_title):
    """Style, thème, pied de page et connexion. Retourne l'utilisateur connecté."""
    st.set_page_config(page_title=page_title, page_icon="⚽", layout="centered")
    auth.init_db()
    ss = st.session_state
    ss.setdefault("user", None)
    if not ss["user"] and "u" in st.query_params:
        saved_u = auth.get_user(st.query_params["u"])
        if not saved_u and "p" in st.query_params:
            saved_u = {"email": st.query_params["u"], "pseudo": st.query_params["p"], "theme": "dark"}
        if saved_u:
            ss["user"] = saved_u
            ss["entered_vouskata"] = True
    ss.setdefault("login_step", "email")
    ss.setdefault("login_email", "")
    if "_apply_theme" in ss:
        ss["dark"] = ss.pop("_apply_theme") == "dark"
    ss.setdefault("dark", True)

    with st.sidebar:
        dark = st.toggle("Mode sombre", key="dark")
        user = ss["user"]
        if user:
            st.write("Connecté : **%s**" % user["pseudo"])
            if st.button("Se déconnecter"):
                st.query_params.clear()
                for k in ("user", "login_step", "login_email", "login_msg", "entered_vouskata"):
                    ss.pop(k, None)
                st.rerun()

    theme = "dark" if dark else "light"
    _inject_css(theme)
    st.markdown('<div class="coupon-footer">Développé par Ney</div>', unsafe_allow_html=True)

    if user and user["theme"] != theme:
        auth.set_theme(user["email"], theme)
        user["theme"] = theme

    if not user:
        _login_screen()
        st.stop()
    st.markdown(f"<div style='padding:8px 14px;border-radius:10px;background:rgba(0,150,255,0.12);border:1px solid rgba(0,150,255,0.3);margin-bottom:12px;font-weight:600;'>Salut {user['pseudo']} ! 👋</div>", unsafe_allow_html=True)
    return user
