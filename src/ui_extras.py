import streamlit as st

SUG = {
    "Français": [("AL-01 · Signification", "Que signifie AL-01 ?"),
                 ("Capacité · Alerte", "Quelle alerte touche la capacité ?"),
                 ("Disque B03 · Historique", "Le disque B03 a-t-il un antécédent ?")],
    "English": [("AL-01 · Meaning", "What does AL-01 mean?"),
                ("Capacity · Alert", "Which alert affects capacity?"),
                ("Disk B03 · History", "Does disk B03 have a previous incident history?")],
    "العربية": [("AL-01 · المعنى", "ماذا يعني AL-01؟"),
                ("السعة · تنبيه", "أي تنبيه يخص السعة؟"),
                ("القرص B03 · السجل", "هل لدى القرص B03 سجل سابق؟")],
    "Español (expérimental)": [("AL-01 · Significado", "¿Qué significa AL-01?"),
                ("Capacidad · Alerta", "¿Qué alerta afecta a la capacidad?"),
                ("Disco B03 · Historial", "¿Ha tenido el disco B03 incidentes anteriores?")],
    "Darija (question comprise, réponse en français)": [
                ("AL-01 · chno kayn", "chno kayn f AL-01 ?"),
                ("Capacité · Alerte", "chno hiya l'alerte dyal capacité ?"),
                ("Disque B03 · Historique", "wach disque B03 3ndo historique ?")],
}
SUG["Automatique"] = SUG["Français"]


def render_suggestions(on_click):
    lang = st.session_state.get("response_language", "Automatique")
    items = SUG.get(lang, SUG["Automatique"])
    for col, (i, (label, q)) in zip(st.columns(3), enumerate(items)):
        with col:
            st.button(label, key="suggest_%d" % i, use_container_width=True,
                      on_click=on_click, args=(q,))
    if lang == "العربية":
        st.markdown("<style>textarea{direction:rtl!important;text-align:right!important;}"
                    "[class*='st-key-suggest_'] button{direction:rtl!important;}</style>",
                    unsafe_allow_html=True)
    if hasattr(st, "link_button"):
        st.link_button("📱  Ouvrir VigieSAN sur Telegram",
                       "https://t.me/Vigiesan_AI_Bot", use_container_width=True)
    else:
        st.markdown("[📱 Ouvrir VigieSAN sur Telegram](https://t.me/Vigiesan_AI_Bot)")
