# Fine-tuning leger Darija (experimental)

L'entrainement est prepare pour Google Colab GPU et n'a pas ete execute ici. **ENTRAINEMENT NON EXECUTE (a lancer sur Colab).** Le modele cible Qwen2.5-1.5B-Instruct en QLoRA 4-bit, pour une ou deux epoques, uniquement pour le style de reponse en darija latine.

## Parcours

1. Depuis la racine du depot, regenerer `finetune/dataset_darija.jsonl` avec `.\.venv\Scripts\python.exe finetune\prepare_dataset.py`.
2. Relire chaque question et reponse dans `docs/darija_a_valider.md`. Marquer `oui` seulement apres validation personnelle. Garder des exemples test valides, et ne pas reutiliser leurs questions dans train.
3. Relancer `.\.venv\Scripts\python.exe finetune\test_preparation.py`, puis envoyer le JSONL dans Colab et ouvrir `colab_lora.ipynb` avec un runtime GPU.
4. Le notebook filtre les exemples a `validated: oui`, verifie la separation train/test, compare les sorties du modele de base et de l'adaptateur sur le jeu test, puis exporte un GGUF Q4_K_M et un Modelfile.
5. Copier le GGUF et le Modelfile sur le poste qui heberge Ollama, lancer `ollama create vigiesan-darija:experimental -f Modelfile`, puis definir `VIGIESAN_DARIJA_MODEL=vigiesan-darija:experimental`.
6. Dans VigieSAN, activer **Modele darija affine (experimental)**. Le controle reste desactive par defaut et n'est cliquable que lorsque ce modele est visible dans Ollama.

## Duree et limites

Prevoir environ 30 a 90 minutes pour le premier telechargement, l'entrainement court et l'export; la duree depend du GPU Colab disponible et de la file d'attente. Le notebook peut etre interrompu si le GPU gratuit est indisponible.

Le corpus est genere a partir des phrases Darija du code et des transcriptions des fiches d'alarmes AL-00 a AL-04. Les lignes d'historique mentionnent INC-117 comme exemple MCP; elles ne determinent aucune cause. Les donnees actuelles sont toutes non validees : le notebook s'arrete tant qu'une utilisatrice n'a pas valide des lignes train et test. Les formulations synthetiques ne remplacent pas une relecture native. Un petit jeu ne permet pas de conclure a une amelioration generale.

Les alarmes, codes, etats, actions, citations et refus restent produits ou verifies par le code et les preuves. Le modele experimental ne peut que proposer une reformulation Darija d'une reponse deja construite par le code. Si les identifiants, codes, couleurs ou le controle lexical echouent, VigieSAN conserve la reponse codee. Ne pas utiliser le resultat pour commander un SAN ni pour diagnostiquer une panne.
