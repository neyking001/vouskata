import base64
import os
import streamlit as st
import streamlit.components.v1 as components

def _get_isagi_media_html() -> str:
    for ext, mime, tag in [
        ("mp4", "video/mp4", "video"),
        ("webm", "video/webm", "video"),
        ("gif", "image/gif", "img"),
        ("png", "image/png", "img"),
        ("jpg", "image/jpeg", "img"),
        ("jpeg", "image/jpeg", "img"),
    ]:
        if os.path.exists(f"static/isagi.{ext}"):
            src_url = f"/app/static/isagi.{ext}"
            if tag == "video":
                return f'<div class="isagi-corner"><video autoplay loop muted playsinline src="{src_url}"></video></div>'
            return f'<div class="isagi-corner"><img src="{src_url}" alt="Isagi Blue Lock"></div>'
    return ""

def show_welcome_screen() -> bool:
    if st.session_state.get("entered_vouskata", False) or "u" in st.query_params:
        return False

    isagi_html = _get_isagi_media_html()

    st.markdown(f"""
    <style>
        [data-testid="stSidebar"], [data-testid="stHeader"] {{
            display: none !important;
        }}
        .stApp {{
            background: linear-gradient(-45deg, #020b1a, #0a2558, #1049a9, #0077ff);
            background-size: 400% 400%;
            animation: gradientBG 8s ease infinite;
        }}
        @keyframes gradientBG {{
            0% {{ background-position: 0% 50%; }}
            50% {{ background-position: 100% 50%; }}
            100% {{ background-position: 0% 50%; }}
        }}
        @keyframes floatPulse {{
            0%, 100% {{ transform: translateY(0px) scale(1); text-shadow: 0 0 25px rgba(0, 180, 255, 0.7); }}
            50% {{ transform: translateY(-10px) scale(1.04); text-shadow: 0 0 45px rgba(100, 210, 255, 1); }}
        }}
        .vouskata-box {{
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            height: 62vh;
            text-align: center;
            color: #ffffff;
            font-family: 'Segoe UI', Roboto, sans-serif;
        }}
        .vouskata-title {{
            font-size: clamp(3.5rem, 9vw, 6.5rem);
            font-weight: 900;
            letter-spacing: 0.18em;
            margin-bottom: 0.4rem;
            animation: floatPulse 3s ease-in-out infinite;
        }}
        .vouskata-sub {{
            font-size: 1.15rem;
            color: #cce4ff;
            letter-spacing: 0.08em;
            opacity: 0.9;
        }}
        .isagi-corner {{
            position: fixed;
            bottom: 0px;
            right: 0px;
            width: 230px;
            border-radius: 16px 0 0 0;
            border-bottom: none;
            border-right: none;
            overflow: hidden;
            border: 2px solid rgba(0, 195, 255, 0.85);
            box-shadow: 0 0 28px rgba(0, 150, 255, 0.75);
            z-index: 9999;
            pointer-events: none;
        }}
        .isagi-corner video, .isagi-corner img {{
            width: 100%;
            height: auto;
            display: block;
        }}
        div.stButton > button {{
            background: #ffffff !important;
            color: #0a2558 !important;
            font-weight: 800 !important;
            font-size: 1.1rem !important;
            padding: 0.75rem 2.5rem !important;
            border-radius: 50px !important;
            border: none !important;
            box-shadow: 0 10px 25px rgba(0, 0, 0, 0.35) !important;
            transition: transform 0.2s ease !important;
        }}
        div.stButton > button:hover {{
            transform: scale(1.06) !important;
        }}
    </style>

    <div class="vouskata-box">
        <div class="vouskata-title">VOUSKATA</div>
        <div class="vouskata-sub">Appuie sur <b>Entrée ↵</b> pour accéder à la connexion</div>
    </div>
    
    """, unsafe_allow_html=True)

    _, col_btn, _ = st.columns([1.2, 1, 1.2])
    with col_btn:
        if st.button("Entrer ↵", use_container_width=True):
            st.session_state["entered_vouskata"] = True
            st.rerun()

    components.html("""
    <script>
        const doc = window.parent.document;
        doc.addEventListener('keydown', function(e) {
            if (e.key === 'Enter') {
                const btns = doc.querySelectorAll('button');
                for (const b of btns) {
                    if (b.innerText.includes('Entrer')) {
                        b.click();
                        break;
                    }
                }
            }
        }, { once: true });
    </script>
    """, height=0)

    return True
