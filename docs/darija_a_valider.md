# Phrases Darija à relire

Ces formulations sont expérimentales. **Validée par l’utilisatrice : non** pour toutes les lignes. Les codes, états, actions et références proviennent du tableau d’alarmes du manuel, page 5 ; les formulations en Darija sont rédigées dans le code et doivent être relues par une locutrice native.

| Clé | Phrase Darija (latin) | Source | Validée par l’utilisatrice |
|---|---|---|---|
| AL-00 | Had l-alarme AL-00 kat3ni l7ala l-m3lna normal. L'etat howa Vert. F-manuel kayn: ma kaynach chi khotwa wi9a2iya daroriya. | Manuel, p. 5, P05-TAB01-L05 | non |
| AL-01 | Had l-alarme AL-01 kat3ni masar FC wlla mdeghd. L'etat howa Orange. F-manuel kayn: chouf DIAG-FC-01 w FIG-02. | Manuel, p. 5, P05-TAB01-L01 | non |
| AL-02 | Had l-alarme AL-02 kat3ni disque f-l'alerte l-awliya. L'etat howa Orange. F-manuel kayn: chouf FIG-03 w DISC-02. | Manuel, p. 5, P05-TAB01-L02 | non |
| AL-03 | Had l-alarme AL-03 kat3ni volume ma b9ach kaykhdem. L'etat howa Rouge. F-manuel kayn: selle l-mas2oul SAN b-sor3a. | Manuel, p. 5, P05-TAB01-L03 | non |
| AL-04 | Had l-alarme AL-04 kat3ni l-capacite li ba9ya wllat 9lila. L'etat howa Orange. F-manuel kayn: chouf trends w politique dyal capacite. | Manuel, p. 5, P05-TAB01-L04 | non |
| B03_followup | Ila katsewel 3la sabab INC-117, n9der n9ol lik ghir belli kayn f-historique. Ma kaynach 3andi dalil bach n2akked sabab. | MCP B03 + historique INC-117 (runtime); suivi de l?intention dans `structured_answers.py` | non |
| manual_context | N9der nwerik l-ma3louma kif jat f-manuel: `{extrait}`. Hadi ghi n9l l-masdar, machi tashkhis. | Extrait RAG du manuel (runtime), identifiant d??l?ment cit? | non |
| B03 | B-nisba l-disque B03, l-historique kaybayan INC-117. Hadchi ghi historique dyal les tickets; sabab ma t2akkedch. | Manual ticket history; seeded MCP data | non |
| open_tickets | Les tickets li maftou7in daba: {tickets}. | MCP ticket list (runtime) | non |
| no_open_tickets | Ma kayn 7ta ticket maftou7 daba. | MCP ticket list (runtime) | non |
| greeting | Salam! Sowelni 3la alarmes, capacite, w historique B03. | Code-authored UI phrase | non |
| refusal | Ma 3andich dalil kafi bach njaweb 3la had sou2al. | Code-authored safety phrase | non |
| error | Ma qdertch nkmel l-tahlil daba. 3awed men ba3d. | Code-authored error phrase | non |
| cause_unknown | Had l-ma3loumat bou7dha ma katbeyyen 7ta sabab m2akked. | Code-authored uncertainty phrase | non |
| capacity | AL-04 kat3ni belli l-capacite li ba9ya 9lila. Chouf trends w politique dyal capacite. | Manuel, p. 5, P05-TAB01-L04 | non |

Le tableau ci-dessus doit rester distinct de textes validés en production jusqu’à correction et validation native.
