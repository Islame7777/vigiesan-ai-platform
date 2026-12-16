"""Translations for the assistant interface; Automatic mode uses French."""

LANGUAGES = (
    "Automatique", "Français", "English", "العربية",
    "Darija (alarmes et historique)", "Español (expérimental)",
)

TEXT = {
    "Français": {
        "language": "Langue de réponse", "suggestions": "Questions suggérées",
        "question": "Votre question", "placeholder": "Exemple : Que signifie l’alarme AL-01 ?",
        "photo": "Ajouter une photo du panneau (facultatif)", "camera": "Prendre une photo du panneau",
        "microphone": "Enregistrer une question vocale", "voice_note": "NON TESTÉ : la transcription vocale locale n’est pas installée.",
        "send": "Analyser ma demande", "empty": "Veuillez saisir une question.",
        "loading": "VigieSAN analyse votre demande…", "sources": "Sources de la réponse",
        "feedback": "Cette réponse vous a-t-elle aidé ?", "positive": "Oui, utile",
        "negative": "Non, à améliorer", "experimental": False,
        "source_viewer": "Ouvrir un extrait cité", "source_excerpt": "Extrait de la source",
    },
    "English": {
        "language": "Response language", "suggestions": "Suggested questions",
        "question": "Your question", "placeholder": "Example: What does alarm AL-01 mean?",
        "photo": "Add a panel photo (optional)", "camera": "Take a panel photo",
        "microphone": "Record a voice question", "voice_note": "NOT TESTED: local speech transcription is not installed.",
        "send": "Analyze my request", "empty": "Please enter a question.",
        "loading": "VigieSAN is analyzing your request…", "sources": "Answer sources",
        "feedback": "Was this answer helpful?", "positive": "Yes, helpful",
        "negative": "No, needs improvement", "experimental": False,
        "source_viewer": "Open a cited excerpt", "source_excerpt": "Source excerpt",
    },
    "العربية": {
        "language": "لغة الإجابة", "suggestions": "أسئلة مقترحة",
        "question": "سؤالك", "placeholder": "مثال: ماذا يعني الإنذار AL-01؟",
        "photo": "أضف صورة للوحة (اختياري)", "camera": "التقط صورة للوحة",
        "microphone": "سجّل سؤالاً صوتياً", "voice_note": "غير مختبر: لم يتم تثبيت تحويل الصوت إلى نص محلياً.",
        "send": "حلّل طلبي", "empty": "يرجى كتابة سؤال.",
        "loading": "يجري VigieSAN تحليل طلبك…", "sources": "مصادر الإجابة",
        "feedback": "هل كانت هذه الإجابة مفيدة؟", "positive": "نعم، مفيدة",
        "negative": "لا، تحتاج إلى تحسين", "experimental": False,
        "source_viewer": "افتح المقتطف المستشهد به", "source_excerpt": "مقتطف المصدر",
    },
    "Darija (alarmes et historique)": {
        "language": "Logha dyal ljawab", "suggestions": "Sou2alat lmou9tara7a",
        "question": "Sou2alek", "placeholder": "Matal: chno kay3ni AL-01?",
        "photo": "Zid tswira dyal panneau (ikhtiyari)", "camera": "Swwer panneau",
        "microphone": "Sjel sou2al b-sout", "voice_note": "MA TTESTACH: transcription dyal sout ma mjarbach.",
        "send": "7allel talab dyali", "empty": "3afak kteb sou2al.",
        "loading": "VigieSAN kay7allel talab dyalek…", "sources": "Masadir ljawab",
        "feedback": "Wash had ljawab 3awnk?", "positive": "Iyeh, mzyan",
        "negative": "La, khaso yt7essen", "experimental": False,
        "source_viewer": "7ell l-extrait li tsta3mel", "source_excerpt": "Extrait men source",
    },
    "Español (expérimental)": {
        "language": "Idioma de respuesta", "suggestions": "Preguntas sugeridas",
        "question": "Tu pregunta", "placeholder": "Ejemplo: ¿Qué significa la alarma AL-01?",
        "photo": "Añadir una foto del panel (opcional)", "camera": "Tomar una foto del panel",
        "microphone": "Grabar una pregunta de voz", "voice_note": "NO PROBADO: no está instalada la transcripción local.",
        "send": "Analizar mi solicitud", "empty": "Escribe una pregunta.",
        "loading": "VigieSAN está analizando tu solicitud…", "sources": "Fuentes de la respuesta",
        "feedback": "¿Te ha ayudado esta respuesta?", "positive": "Sí, útil",
        "negative": "No, se puede mejorar", "experimental": True,
        "source_viewer": "Abrir un extracto citado", "source_excerpt": "Extracto de la fuente",
    },
}

EXTRA = {
    "Français": {"eyebrow": "ASSISTANT DE MAINTENANCE", "title": "Comment puis-je vous aider ?", "description": "Posez votre question. VigieSAN recherchera dans la documentation technique.", "request": "Votre demande", "photo_attached": "Photo jointe", "vision_note": "L’Agent 3 analysera les éléments visibles.", "model": "Modèle de langage", "enabled": "activé", "disabled": "désactivé", "group": "Groupe", "answer": "Réponse de VigieSAN", "answered": "Réponse documentaire disponible.", "clarification": "Des précisions sont nécessaires.", "visual": "Analyse visuelle — Agent 3", "visual_error": "Erreur de l’Agent 3 : ", "uncertainty": "Incertitude : ", "fidelity": "Fidélité documentaire par affirmation", "technical": "Mode technique", "telegram": "Ouvrir VigieSAN sur Telegram"},
    "English": {"eyebrow": "MAINTENANCE ASSISTANT", "title": "How can I help you?", "description": "Ask a question. VigieSAN will search the technical documentation.", "request": "Your request", "photo_attached": "Photo attached", "vision_note": "Agent 3 will analyze visible elements.", "model": "Language model", "enabled": "enabled", "disabled": "disabled", "group": "Group", "answer": "VigieSAN answer", "answered": "Documented answer available.", "clarification": "More details are needed.", "visual": "Visual analysis — Agent 3", "visual_error": "Agent 3 error: ", "uncertainty": "Uncertainty: ", "fidelity": "Document support by claim", "technical": "Technical mode", "telegram": "Open VigieSAN on Telegram"},
    "العربية": {"eyebrow": "مساعد الصيانة", "title": "كيف يمكنني مساعدتك؟", "description": "اكتب سؤالك وسيبحث VigieSAN في الوثائق التقنية.", "request": "طلبك", "photo_attached": "الصورة مرفقة", "vision_note": "سيحلل الوكيل 3 العناصر الظاهرة.", "model": "نموذج اللغة", "enabled": "مفعّل", "disabled": "معطّل", "group": "المجموعة", "answer": "إجابة VigieSAN", "answered": "تتوفر إجابة موثقة.", "clarification": "نحتاج إلى مزيد من التفاصيل.", "visual": "التحليل المرئي — الوكيل 3", "visual_error": "خطأ الوكيل 3: ", "uncertainty": "عدم يقين: ", "fidelity": "دعم العبارات بالمصادر", "technical": "الوضع التقني", "telegram": "افتح VigieSAN على Telegram"},
    "Darija (alarmes et historique)": {"eyebrow": "MOSA3ID S-SIYANA", "title": "Kifach n9der n3awnek?", "description": "Sowel sou2alek. VigieSAN ghadi y9elleb f-watha2i9 ta9niya.", "request": "Talab dyalek", "photo_attached": "Tswiira mrfo9a", "vision_note": "L’Agent 3 ghadi y7allel l7wayej li baynin.", "model": "Nmodaj logha", "enabled": "khddam", "disabled": "mwa9ef", "group": "Majmou3a", "answer": "Jawab VigieSAN", "answered": "Kayn jawab f-watha2i9.", "clarification": "Khasna tafasil kter.", "visual": "T7lil basari — Agent 3", "visual_error": "Mochkil f-Agent 3: ", "uncertainty": "Ma mte2kdinch: ", "fidelity": "D3m dyal kol joumla b-lmasadir", "technical": "Mode ta9ni", "telegram": "7ell VigieSAN f-Telegram"},
    "Español (expérimental)": {"eyebrow": "ASISTENTE DE MANTENIMIENTO", "title": "¿Cómo puedo ayudarte?", "description": "Haz una pregunta. VigieSAN buscará en la documentación técnica.", "request": "Tu solicitud", "photo_attached": "Foto adjunta", "vision_note": "El agente 3 analizará los elementos visibles.", "model": "Modelo de lenguaje", "enabled": "activado", "disabled": "desactivado", "group": "Grupo", "answer": "Respuesta de VigieSAN", "answered": "Respuesta documentada disponible.", "clarification": "Se necesitan más detalles.", "visual": "Análisis visual — Agente 3", "visual_error": "Error del agente 3: ", "uncertainty": "Incertidumbre: ", "fidelity": "Respaldo documental por afirmación", "technical": "Modo técnico", "telegram": "Abrir VigieSAN en Telegram"},
}

PAGE_COPY = {
    "Français": {"status": "Statut", "manual_fallback": "Extrait du manuel — réponse de repli directe.", "mcp_calls": "Appels MCP", "draft_heading": "Brouillon de ticket", "approval_required": "Ce ticket n’est pas créé. Une approbation humaine est obligatoire.", "ticket_title": "Titre du ticket", "ticket_description": "Description du ticket", "approval_note": "L’approbation est liée à votre identifiant et au contenu affiché."},
    "English": {"status": "Status", "manual_fallback": "Manual excerpt — direct fallback answer.", "mcp_calls": "MCP calls", "draft_heading": "Ticket draft", "approval_required": "This ticket has not been created. Human approval is required.", "ticket_title": "Ticket title", "ticket_description": "Ticket description", "approval_note": "Approval is tied to your user ID and the displayed content."},
    "العربية": {"status": "الحالة", "manual_fallback": "مقتطف من الدليل — إجابة احتياطية مباشرة.", "mcp_calls": "استدعاءات MCP", "draft_heading": "مسودة التذكرة", "approval_required": "لم تُنشأ هذه التذكرة. موافقة بشرية مطلوبة.", "ticket_title": "عنوان التذكرة", "ticket_description": "وصف التذكرة", "approval_note": "ترتبط الموافقة بمعرّف المستخدم والمحتوى المعروض."},
    "Darija (alarmes et historique)": {"status": "L7ala", "manual_fallback": "Extrait men l-manuel — jawab direct i7tiyati.", "mcp_calls": "Appels MCP", "draft_heading": "Brouillon dyal ticket", "approval_required": "Had ticket mazal ma tsayebch. Khas approbation dyal chi insan.", "ticket_title": "3onwan ticket", "ticket_description": "Wasf ticket", "approval_note": "L-approbation mrabota b-identifiant dyalek w b-lma3loumat li bayna."},
    "Español (expérimental)": {"status": "Estado", "manual_fallback": "Extracto del manual — respuesta de reserva directa.", "mcp_calls": "Llamadas MCP", "draft_heading": "Borrador del ticket", "approval_required": "Este ticket no se ha creado. Se requiere aprobación humana.", "ticket_title": "Título del ticket", "ticket_description": "Descripción del ticket", "approval_note": "La aprobación está vinculada a su usuario y al contenido mostrado."},
}


def get_text(language: str | None = None) -> dict[str, str | bool]:
    selected = language if language in TEXT else "Français"
    return {**TEXT[selected], **EXTRA[selected], **PAGE_COPY[selected]}
