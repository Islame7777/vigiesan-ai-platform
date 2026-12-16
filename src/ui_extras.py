"""Localized assistant question suggestions."""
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
                ("القرص B03 · السجل", "هل للقرص B03 سجل سابق؟")],
    "Darija (alarmes et historique)": [("AL-01 · chno kay3ni", "chno kay3ni AL-01?"),
                ("capacite · alarme", "achmen alarme 3la capacite?"),
                ("B03 · historique", "wach disque B03 3ando historique?")],
    "Español (expérimental)": [("AL-01 · Significado", "¿Qué significa AL-01?"),
                ("Capacidad · Alerta", "¿Qué alerta afecta a la capacidad?"),
                ("Disco B03 · Historial", "¿Ha tenido el disco B03 incidentes anteriores?")],
}
SUG["Automatique"] = SUG["Français"]


def render_suggestions(on_click, title=None):
    lang = st.session_state.get("response_language", "Automatique")
    items = SUG.get(lang, SUG["Automatique"])
    st.caption(title or "Questions suggérées")
    for col, (index, (label, question)) in zip(st.columns(3), enumerate(items)):
        with col:
            st.button(label, key=f"suggest_{index}", width="stretch",
                      on_click=on_click, args=(question,))
