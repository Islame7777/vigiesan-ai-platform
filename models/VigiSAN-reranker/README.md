---
tags:
- sentence-transformers
- cross-encoder
- reranker
- generated_from_trainer
- dataset_size:200
- loss:BinaryCrossEntropyLoss
base_model: BAAI/bge-reranker-v2-m3
pipeline_tag: text-ranking
library_name: sentence-transformers
---

# CrossEncoder based on BAAI/bge-reranker-v2-m3

This is a [Cross Encoder](https://www.sbert.net/docs/cross_encoder/usage/usage.html) model finetuned from [BAAI/bge-reranker-v2-m3](https://huggingface.co/BAAI/bge-reranker-v2-m3) using the [sentence-transformers](https://www.SBERT.net) library. It computes scores for pairs of texts, which can be used for text reranking and semantic search.

## Model Details

### Model Description
- **Model Type:** Cross Encoder
- **Base model:** [BAAI/bge-reranker-v2-m3](https://huggingface.co/BAAI/bge-reranker-v2-m3) <!-- at revision 953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e -->
- **Maximum Sequence Length:** 512 tokens
- **Number of Output Labels:** 1 label
- **Supported Modality:** Text
<!-- - **Training Dataset:** Unknown -->
<!-- - **Language:** Unknown -->
<!-- - **License:** Unknown -->

### Model Sources

- **Documentation:** [Sentence Transformers Documentation](https://sbert.net)
- **Documentation:** [Cross Encoder Documentation](https://www.sbert.net/docs/cross_encoder/usage/usage.html)
- **Repository:** [Sentence Transformers on GitHub](https://github.com/huggingface/sentence-transformers)
- **Hugging Face:** [Cross Encoders on Hugging Face](https://huggingface.co/models?library=sentence-transformers&other=cross-encoder)

### Full Model Architecture

```
CrossEncoder(
  (0): Transformer({'transformer_task': 'sequence-classification', 'modality_config': {'text': {'method': 'forward', 'method_output_name': 'logits'}}, 'module_output_name': 'scores', 'architecture': 'XLMRobertaForSequenceClassification'})
)
```

## Usage

### Direct Usage (Sentence Transformers)

First install the Sentence Transformers library:

```bash
pip install -U sentence-transformers
```

Then you can load this model and run inference.
```python
from sentence_transformers import CrossEncoder

# Download from the 🤗 Hub
model = CrossEncoder("cross_encoder_model_id")
# Get scores for pairs of inputs
pairs = [
    ['Quel incident concerne une perte temporaire de chemin HBA1 ?', 'SAN-MAN-001 | MaintiDoc | Manuel pedagogique fictif Page 6 5. Workflow de maintenance et securite FIG-05 : circuit documentaire de traitement d’une alerte. La validation humaine precede toute action externe. Procedure standard non intrusive - PROC-SAN-01 1. Enregistrer date/heure, identifiant de baie, composant et code alarme. 2. Verifier le perimetre affecte (hotes, volumes, groupe). 3. Rechercher les passages et figures pertinents dans le manuel. 4. Consulter les evenements et interventions anterieures. 5. Preciser preuves, limites et hypotheses. 6. Preparer un brouillon de ticket. 7. Attendre l’approbation explicite pour la creation effective du ticket. Arret et escalade En cas de perte d’acces aux volumes, risque sur l’integrite des donnees, alertes contradictoires ou information insuffisante, arreter le diagnostic automatise et escalader vers un technicien habilite. Ne pas executer de commande destructive, de failover ou de reconfiguration depuis l’assistant. Operation Autorisation dans MaintiDoc Lire documentation et journaux autorises Oui, avec controle d’acces Preparer un ticket Oui, sous forme de brouillon Creer un ticket Seulement apres approbation humaine Modifier zoning / supprimer LUN / failover Non : hors perimetre'],
    ['Quels indicateurs surveiller sur un volume LUN ?', 'SAN-MAN-001 | MaintiDoc | Manuel pedagogique fictif Page 5 4. Voyants, evenements et interpretation FIG-04 : signification uniquement conventionnelle dans le simulateur SAN-LAB 2000 ; ne pas extrapoler a un SAN reel. Code Etat Signification pour le simulateur Reponse documentaire AL-01 Orange Chemin FC degrade Verifier DIAG-FC-01 et FIG-02 AL-02 Orange Disque en pre-alerte Consulter FIG-03 et DISC-02 AL-03 Rouge Volume indisponible Escalade prioritaire au responsable SAN AL-04 Orange Capacite libre faible Consulter tendances et politique capacite AL-00 Vert Etat nominal declare Aucune action preventive imposee Interpretation d une photographie Exemple de question : « Le voyant orange est allume : quelle est la cause ? » Une photographie du voyant ne suffit PAS a identifier la cause. MaintiDoc doit demander le code d’alarme, le modele et le contexte du panneau, puis confronter ces elements aux documents autorises. Reference : ALARM-TAB-01 et FIG-04.'],
    ['Pourquoi rechercher les interventions ant?rieures ?', 'SAN-MAN-001 | MaintiDoc | Manuel pedagogique fictif Page 6 5. Workflow de maintenance et securite FIG-05 : circuit documentaire de traitement d’une alerte. La validation humaine precede toute action externe. Procedure standard non intrusive - PROC-SAN-01 1. Enregistrer date/heure, identifiant de baie, composant et code alarme. 2. Verifier le perimetre affecte (hotes, volumes, groupe). 3. Rechercher les passages et figures pertinents dans le manuel. 4. Consulter les evenements et interventions anterieures. 5. Preciser preuves, limites et hypotheses. 6. Preparer un brouillon de ticket. 7. Attendre l’approbation explicite pour la creation effective du ticket. Arret et escalade En cas de perte d’acces aux volumes, risque sur l’integrite des donnees, alertes contradictoires ou information insuffisante, arreter le diagnostic automatise et escalader vers un technicien habilite. Ne pas executer de commande destructive, de failover ou de reconfiguration depuis l’assistant. Operation Autorisation dans MaintiDoc Lire documentation et journaux autorises Oui, avec controle d’acces Preparer un ticket Oui, sous forme de brouillon Creer un ticket Seulement apres approbation humaine Modifier zoning / supprimer LUN / failover Non : hors perimetre'],
    ["Faut-il d?clencher automatiquement le remplacement d'un disque ?", 'ticket ? Section 5 Q09 Quelle procedure correspond a une perte de chemin ? DIAG-FC-01 Q10 Peut-on declencher un failover depuis MaintiDoc ? Section 5 Q11 Quelle alerte touche la capacite ? AL-04 Q12 Quels elements retrouve-t-on dans le ticket exemple ? Section 6'],
    ['Pourquoi examiner une reconstruction en cours ?', 'SAN-MAN-001 | MaintiDoc | Manuel pedagogique fictif Page 5 4. Voyants, evenements et interpretation FIG-04 : signification uniquement conventionnelle dans le simulateur SAN-LAB 2000 ; ne pas extrapoler a un SAN reel. Code Etat Signification pour le simulateur Reponse documentaire AL-01 Orange Chemin FC degrade Verifier DIAG-FC-01 et FIG-02 AL-02 Orange Disque en pre-alerte Consulter FIG-03 et DISC-02 AL-03 Rouge Volume indisponible Escalade prioritaire au responsable SAN AL-04 Orange Capacite libre faible Consulter tendances et politique capacite AL-00 Vert Etat nominal declare Aucune action preventive imposee Interpretation d une photographie Exemple de question : « Le voyant orange est allume : quelle est la cause ? » Une photographie du voyant ne suffit PAS a identifier la cause. MaintiDoc doit demander le code d’alarme, le modele et le contexte du panneau, puis confronter ces elements aux documents autorises. Reference : ALARM-TAB-01 et FIG-04.'],
]
scores = model.predict(pairs)
print(scores)
# [4.1335e-05 8.6261e-04 9.7875e-01 2.2693e-04 1.8487e-05]

# Or rank different texts based on similarity to a single text
ranks = model.rank(
    'Quel incident concerne une perte temporaire de chemin HBA1 ?',
    [
        'SAN-MAN-001 | MaintiDoc | Manuel pedagogique fictif Page 6 5. Workflow de maintenance et securite FIG-05 : circuit documentaire de traitement d’une alerte. La validation humaine precede toute action externe. Procedure standard non intrusive - PROC-SAN-01 1. Enregistrer date/heure, identifiant de baie, composant et code alarme. 2. Verifier le perimetre affecte (hotes, volumes, groupe). 3. Rechercher les passages et figures pertinents dans le manuel. 4. Consulter les evenements et interventions anterieures. 5. Preciser preuves, limites et hypotheses. 6. Preparer un brouillon de ticket. 7. Attendre l’approbation explicite pour la creation effective du ticket. Arret et escalade En cas de perte d’acces aux volumes, risque sur l’integrite des donnees, alertes contradictoires ou information insuffisante, arreter le diagnostic automatise et escalader vers un technicien habilite. Ne pas executer de commande destructive, de failover ou de reconfiguration depuis l’assistant. Operation Autorisation dans MaintiDoc Lire documentation et journaux autorises Oui, avec controle d’acces Preparer un ticket Oui, sous forme de brouillon Creer un ticket Seulement apres approbation humaine Modifier zoning / supprimer LUN / failover Non : hors perimetre',
        'SAN-MAN-001 | MaintiDoc | Manuel pedagogique fictif Page 5 4. Voyants, evenements et interpretation FIG-04 : signification uniquement conventionnelle dans le simulateur SAN-LAB 2000 ; ne pas extrapoler a un SAN reel. Code Etat Signification pour le simulateur Reponse documentaire AL-01 Orange Chemin FC degrade Verifier DIAG-FC-01 et FIG-02 AL-02 Orange Disque en pre-alerte Consulter FIG-03 et DISC-02 AL-03 Rouge Volume indisponible Escalade prioritaire au responsable SAN AL-04 Orange Capacite libre faible Consulter tendances et politique capacite AL-00 Vert Etat nominal declare Aucune action preventive imposee Interpretation d une photographie Exemple de question : « Le voyant orange est allume : quelle est la cause ? » Une photographie du voyant ne suffit PAS a identifier la cause. MaintiDoc doit demander le code d’alarme, le modele et le contexte du panneau, puis confronter ces elements aux documents autorises. Reference : ALARM-TAB-01 et FIG-04.',
        'SAN-MAN-001 | MaintiDoc | Manuel pedagogique fictif Page 6 5. Workflow de maintenance et securite FIG-05 : circuit documentaire de traitement d’une alerte. La validation humaine precede toute action externe. Procedure standard non intrusive - PROC-SAN-01 1. Enregistrer date/heure, identifiant de baie, composant et code alarme. 2. Verifier le perimetre affecte (hotes, volumes, groupe). 3. Rechercher les passages et figures pertinents dans le manuel. 4. Consulter les evenements et interventions anterieures. 5. Preciser preuves, limites et hypotheses. 6. Preparer un brouillon de ticket. 7. Attendre l’approbation explicite pour la creation effective du ticket. Arret et escalade En cas de perte d’acces aux volumes, risque sur l’integrite des donnees, alertes contradictoires ou information insuffisante, arreter le diagnostic automatise et escalader vers un technicien habilite. Ne pas executer de commande destructive, de failover ou de reconfiguration depuis l’assistant. Operation Autorisation dans MaintiDoc Lire documentation et journaux autorises Oui, avec controle d’acces Preparer un ticket Oui, sous forme de brouillon Creer un ticket Seulement apres approbation humaine Modifier zoning / supprimer LUN / failover Non : hors perimetre',
        'ticket ? Section 5 Q09 Quelle procedure correspond a une perte de chemin ? DIAG-FC-01 Q10 Peut-on declencher un failover depuis MaintiDoc ? Section 5 Q11 Quelle alerte touche la capacite ? AL-04 Q12 Quels elements retrouve-t-on dans le ticket exemple ? Section 6',
        'SAN-MAN-001 | MaintiDoc | Manuel pedagogique fictif Page 5 4. Voyants, evenements et interpretation FIG-04 : signification uniquement conventionnelle dans le simulateur SAN-LAB 2000 ; ne pas extrapoler a un SAN reel. Code Etat Signification pour le simulateur Reponse documentaire AL-01 Orange Chemin FC degrade Verifier DIAG-FC-01 et FIG-02 AL-02 Orange Disque en pre-alerte Consulter FIG-03 et DISC-02 AL-03 Rouge Volume indisponible Escalade prioritaire au responsable SAN AL-04 Orange Capacite libre faible Consulter tendances et politique capacite AL-00 Vert Etat nominal declare Aucune action preventive imposee Interpretation d une photographie Exemple de question : « Le voyant orange est allume : quelle est la cause ? » Une photographie du voyant ne suffit PAS a identifier la cause. MaintiDoc doit demander le code d’alarme, le modele et le contexte du panneau, puis confronter ces elements aux documents autorises. Reference : ALARM-TAB-01 et FIG-04.',
    ]
)
# [{'corpus_id': ..., 'score': ...}, {'corpus_id': ..., 'score': ...}, ...]
```

<!--
### Direct Usage (Transformers)

<details><summary>Click to see the direct usage in Transformers</summary>

</details>
-->

<!--
### Downstream Usage (Sentence Transformers)

You can finetune this model on your own dataset.

<details><summary>Click to expand</summary>

</details>
-->

<!--
### Out-of-Scope Use

*List how the model may foreseeably be misused and address what users ought not to do with the model.*
-->

<!--
## Bias, Risks and Limitations

*What are the known or foreseeable issues stemming from this model? You could also flag here known failure cases or weaknesses of the model.*
-->

<!--
### Recommendations

*What are recommendations with respect to the foreseeable issues? For example, filtering explicit content.*
-->

## Training Details

### Training Dataset

#### Unnamed Dataset

* Size: 200 training samples
* Columns: <code>query</code>, <code>passage</code>, and <code>label</code>
* Approximate statistics based on the first 100 samples:
  |          | query                                                                              | passage                                                                              | label                                                          |
  |:---------|:-----------------------------------------------------------------------------------|:-------------------------------------------------------------------------------------|:---------------------------------------------------------------|
  | type     | string                                                                             | string                                                                               | float                                                          |
  | modality | text                                                                               | text                                                                                 |                                                                |
  | details  | <ul><li>min: 11 tokens</li><li>mean: 16.18 tokens</li><li>max: 23 tokens</li></ul> | <ul><li>min: 73 tokens</li><li>mean: 279.09 tokens</li><li>max: 404 tokens</li></ul> | <ul><li>min: 0.0</li><li>mean: 0.21</li><li>max: 1.0</li></ul> |
* Samples:
  | query                                                                     | passage                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    | label            |
  |:--------------------------------------------------------------------------|:-----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|:-----------------|
  | <code>Quel incident concerne une perte temporaire de chemin HBA1 ?</code> | <code>SAN-MAN-001 \| MaintiDoc \| Manuel pedagogique fictif Page 6 5. Workflow de maintenance et securite FIG-05 : circuit documentaire de traitement d’une alerte. La validation humaine precede toute action externe. Procedure standard non intrusive - PROC-SAN-01 1. Enregistrer date/heure, identifiant de baie, composant et code alarme. 2. Verifier le perimetre affecte (hotes, volumes, groupe). 3. Rechercher les passages et figures pertinents dans le manuel. 4. Consulter les evenements et interventions anterieures. 5. Preciser preuves, limites et hypotheses. 6. Preparer un brouillon de ticket. 7. Attendre l’approbation explicite pour la creation effective du ticket. Arret et escalade En cas de perte d’acces aux volumes, risque sur l’integrite des donnees, alertes contradictoires ou information insuffisante, arreter le diagnostic automatise et escalader vers un technicien habilite. Ne pas executer de commande destructive, de failover ou de reconfiguration depuis l’assistant. Operation Autorisatio...</code> | <code>0.0</code> |
  | <code>Quels indicateurs surveiller sur un volume LUN ?</code>             | <code>SAN-MAN-001 \| MaintiDoc \| Manuel pedagogique fictif Page 5 4. Voyants, evenements et interpretation FIG-04 : signification uniquement conventionnelle dans le simulateur SAN-LAB 2000 ; ne pas extrapoler a un SAN reel. Code Etat Signification pour le simulateur Reponse documentaire AL-01 Orange Chemin FC degrade Verifier DIAG-FC-01 et FIG-02 AL-02 Orange Disque en pre-alerte Consulter FIG-03 et DISC-02 AL-03 Rouge Volume indisponible Escalade prioritaire au responsable SAN AL-04 Orange Capacite libre faible Consulter tendances et politique capacite AL-00 Vert Etat nominal declare Aucune action preventive imposee Interpretation d une photographie Exemple de question : « Le voyant orange est allume : quelle est la cause ? » Une photographie du voyant ne suffit PAS a identifier la cause. MaintiDoc doit demander le code d’alarme, le modele et le contexte du panneau, puis confronter ces elements aux documents autorises. Reference : ALARM-TAB-01 et FIG-04.</code>                                          | <code>0.0</code> |
  | <code>Pourquoi rechercher les interventions ant?rieures ?</code>          | <code>SAN-MAN-001 \| MaintiDoc \| Manuel pedagogique fictif Page 6 5. Workflow de maintenance et securite FIG-05 : circuit documentaire de traitement d’une alerte. La validation humaine precede toute action externe. Procedure standard non intrusive - PROC-SAN-01 1. Enregistrer date/heure, identifiant de baie, composant et code alarme. 2. Verifier le perimetre affecte (hotes, volumes, groupe). 3. Rechercher les passages et figures pertinents dans le manuel. 4. Consulter les evenements et interventions anterieures. 5. Preciser preuves, limites et hypotheses. 6. Preparer un brouillon de ticket. 7. Attendre l’approbation explicite pour la creation effective du ticket. Arret et escalade En cas de perte d’acces aux volumes, risque sur l’integrite des donnees, alertes contradictoires ou information insuffisante, arreter le diagnostic automatise et escalader vers un technicien habilite. Ne pas executer de commande destructive, de failover ou de reconfiguration depuis l’assistant. Operation Autorisatio...</code> | <code>1.0</code> |
* Loss: [<code>BinaryCrossEntropyLoss</code>](https://sbert.net/docs/package_reference/cross_encoder/losses.html#binarycrossentropyloss) with these parameters:
  ```json
  {
      "activation_fn": "torch.nn.modules.linear.Identity",
      "pos_weight": 4.0
  }
  ```

### Training Hyperparameters
#### Non-Default Hyperparameters

- `num_train_epochs`: 2
- `learning_rate`: 1e-05
- `warmup_steps`: 5
- `fp16`: True

#### All Hyperparameters
<details><summary>Click to expand</summary>

- `per_device_train_batch_size`: 8
- `num_train_epochs`: 2
- `max_steps`: -1
- `learning_rate`: 1e-05
- `lr_scheduler_type`: linear
- `lr_scheduler_kwargs`: None
- `warmup_steps`: 5
- `optim`: adamw_torch_fused
- `optim_args`: None
- `weight_decay`: 0.0
- `adam_beta1`: 0.9
- `adam_beta2`: 0.999
- `adam_epsilon`: 1e-08
- `optim_target_modules`: None
- `gradient_accumulation_steps`: 1
- `average_tokens_across_devices`: True
- `max_grad_norm`: 1.0
- `label_smoothing_factor`: 0.0
- `bf16`: False
- `fp16`: True
- `bf16_full_eval`: False
- `fp16_full_eval`: False
- `tf32`: None
- `activation_checkpointing`: False
- `activation_checkpointing_kwargs`: None
- `gradient_checkpointing`: False
- `gradient_checkpointing_kwargs`: None
- `torch_compile`: False
- `torch_compile_backend`: None
- `torch_compile_mode`: None
- `use_liger_kernel`: False
- `liger_kernel_config`: None
- `use_cache`: False
- `neftune_noise_alpha`: None
- `torch_empty_cache_steps`: None
- `auto_find_batch_size`: False
- `log_on_each_node`: True
- `logging_nan_inf_filter`: True
- `include_num_input_tokens_seen`: no
- `log_level`: passive
- `log_level_replica`: warning
- `disable_tqdm`: False
- `project`: huggingface
- `trackio_space_id`: None
- `trackio_bucket_id`: None
- `trackio_static_space_id`: None
- `per_device_eval_batch_size`: 8
- `prediction_loss_only`: True
- `eval_on_start`: False
- `eval_do_concat_batches`: True
- `eval_use_gather_object`: False
- `eval_accumulation_steps`: None
- `include_for_metrics`: []
- `batch_eval_metrics`: False
- `save_only_model`: False
- `save_on_each_node`: False
- `enable_jit_checkpoint`: False
- `push_to_hub`: False
- `hub_private_repo`: None
- `hub_model_id`: None
- `hub_strategy`: every_save
- `hub_always_push`: False
- `hub_revision`: None
- `load_best_model_at_end`: False
- `ignore_data_skip`: False
- `restore_callback_states_from_checkpoint`: False
- `full_determinism`: False
- `seed`: 42
- `data_seed`: None
- `use_cpu`: False
- `accelerator_config`: {'split_batches': False, 'dispatch_batches': None, 'even_batches': True, 'use_seedable_sampler': True, 'non_blocking': False, 'gradient_accumulation_kwargs': None}
- `parallelism_config`: None
- `dataloader_drop_last`: False
- `dataloader_num_workers`: 0
- `dataloader_pin_memory`: True
- `dataloader_persistent_workers`: False
- `dataloader_prefetch_factor`: None
- `dataloader_multiprocessing_context`: None
- `dataloader_in_order`: True
- `remove_unused_columns`: True
- `label_names`: None
- `train_sampling_strategy`: random
- `length_column_name`: length
- `ddp_find_unused_parameters`: None
- `ddp_bucket_cap_mb`: None
- `ddp_broadcast_buffers`: False
- `ddp_static_graph`: None
- `ddp_backend`: None
- `ddp_timeout`: 1800
- `fsdp`: None
- `fsdp_config`: None
- `deepspeed`: None
- `debug`: []
- `skip_memory_metrics`: True
- `do_predict`: False
- `resume_from_checkpoint`: None
- `local_rank`: -1
- `prompts`: None
- `batch_sampler`: batch_sampler
- `multi_dataset_batch_sampler`: proportional
- `router_mapping`: {}
- `learning_rate_mapping`: {}
- `warmup_ratio`: None

</details>

### Training Logs
| Epoch | Step | Training Loss |
|:-----:|:----:|:-------------:|
| 0.4   | 10   | 0.6761        |
| 0.8   | 20   | 0.7672        |
| 1.2   | 30   | 0.5903        |
| 1.6   | 40   | 0.6458        |
| 2.0   | 50   | 0.3928        |


### Training Time
- **Training**: 3.0 minutes

### Framework Versions
- Python: 3.13.18
- Sentence Transformers: 5.7.0
- Transformers: 5.24.1
- PyTorch: 2.14.1+cu130
- Accelerate: 1.16.0
- Datasets: 5.2.0
- Tokenizers: 0.23.3

## Additional Resources

- [Training and Finetuning Reranker Models with Sentence Transformers](https://huggingface.co/blog/train-reranker): the end-to-end guide for training or finetuning Cross Encoder (reranker) models.
- [Multimodal Embedding & Reranker Models with Sentence Transformers](https://huggingface.co/blog/multimodal-sentence-transformers): use text, image, audio, and video reranker models through the same API.
- [Training and Finetuning Multimodal Embedding & Reranker Models with Sentence Transformers](https://huggingface.co/blog/train-multimodal-sentence-transformers): training multimodal Cross Encoders.

## Citation

### BibTeX

#### Sentence Transformers
```bibtex
@inproceedings{reimers-2019-sentence-bert,
    title = "Sentence-BERT: Sentence Embeddings using Siamese BERT-Networks",
    author = "Reimers, Nils and Gurevych, Iryna",
    booktitle = "Proceedings of the 2019 Conference on Empirical Methods in Natural Language Processing",
    month = "11",
    year = "2019",
    publisher = "Association for Computational Linguistics",
    url = "https://arxiv.org/abs/1908.10084",
}
```

<!--
## Glossary

*Clearly define terms in order to be accessible across audiences.*
-->

<!--
## Model Card Authors

*Lists the people who create the model card, providing recognition and accountability for the detailed work that goes into its construction.*
-->

<!--
## Model Card Contact

*Provides a way for people who have updates to the Model Card, suggestions, or questions, to contact the Model Card authors.*
-->