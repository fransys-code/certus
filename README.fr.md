# Certus

*Du latin : certain, établi.* — Découvrir de nouveaux théorèmes et de nouvelles preuves avec un agent
d'IA, et s'assurer qu'ils sont justes.

En 2026, les modèles d'IA prouvent seuls des résultats, et les laboratoires ratissent par milliers les
listes publiques de problèmes ouverts. Ce qui reste rare : choisir un énoncé qui vaut d'être prouvé,
vérifier que personne ne l'a déjà fait, comprendre pourquoi il est vrai, et vérifier l'argument.
Certus est un ensemble de skills [Claude Code](https://claude.com/claude-code) pour ce travail. Le
calcul sert à explorer (petits cas, motifs, contre-exemples, tests de lemmes) ; il ne conclut pas par
force brute. Le livrable est un argument général, relu par des relecteurs sceptiques sans contexte,
dont les parties finies sont certifiées (SAT/DRAT, certificats exacts) et formalisées en Lean quand
c'est annoncé.

## Installation

```
/plugin marketplace add fransys-code/certus
/plugin install certus@certus
```

### Prérequis

Les skills fonctionnent sans ; chaque outil débloque une partie du déroulé. Un hook de début de
session signale ce qui manque (`CERTUS_QUIET_PREREQS=1` pour le taire).

| Outil | Pour | Installation |
|---|---|---|
| `python3` | `tools/**/*.py`, hook Stop | paquet système |
| `uv` (`uvx`) | les serveurs MCP stdio ci-dessous | [docs.astral.sh/uv](https://docs.astral.sh/uv/getting-started/installation/) |
| `lean`, `lake` | lean-bridge, serveur `lean-lsp` | [elan](https://github.com/leanprover/elan) |
| `cadical`, `drat-trim` | sat-certificate, `tools/verify/drat_check.py` | compiler [CaDiCaL](https://github.com/arminbiere/cadical) et [drat-trim](https://github.com/marijnheule/drat-trim) |

Serveurs MCP déclarés dans [`.mcp.json`](.mcp.json), lancés par Claude Code quand le plugin est
activé ; un serveur dont la commande manque apparaît en échec dans `/mcp`, les autres fonctionnent :
`lean-lsp` ([lean-lsp-mcp](https://github.com/oOo0oOo/lean-lsp-mcp) ; chemin du projet Lean demandé
dans le réglage facultatif `lean_project`, sinon déduit), `lean-explore`
([LeanExplore](https://github.com/lean-explore/lean-explore) hébergé, sans clé, 30 requêtes/min),
`arxiv` ([arxiv-mcp-server](https://github.com/blazickjp/arxiv-mcp-server)), `paper-search`
([paper-search-mcp](https://github.com/openags/paper-search-mcp)), `mcp-solver`
([agentic-mcp-solver](https://github.com/szeider/mcp-solver), Python 3.14 récupéré par uv).
paper-search-mcp expose aussi un outil Sci-Hub : Certus ne s'en sert jamais ; pour en être sûr,
ajouter `"mcp__plugin_certus_paper-search__download_scihub"` à `permissions.deny` dans vos réglages.
En option, non déclaré : le [service MCP de Wolfram](https://www.wolfram.com/artificial-intelligence/mcp-service/)
(distant, gratuit pour un usage personnel limité), à configurer selon les instructions de Wolfram.

Puis demander par exemple : *« trouve une question ouverte de géométrie discrète où une preuve nouvelle
est plausible »*, *« voici les petits cas, quel est l'énoncé général ? »*, ou *« j'ai trouvé par SAT
qu'aucun tel objet n'existe à 7 faces : certifie-le, puis dis-moi pourquoi c'est vrai »*.

## Déroulé

```
problem-scout ─► novelty-check (en amont) ─► conjecture-forge (+ variation)
      ▲                                               │
      └──── abandon (obstruction, déjà résolu) ◄── proof-attack ◄──┐
                                                      │            │ lacunes
                                                      ▼            │
                                              skeptical-review ────┘
                                                      │ zéro lacune
                                                      ▼
            claim-card (assemblage) ─► sat/exact-certificate, lean-bridge ─► novelty-check (final) ─► rédaction
```

Schémas du déroulé, des agents, de la vérification des affirmations, du chemin Lean et de l'organisation du dépôt : [docs/architecture.fr.md](docs/architecture.fr.md).

## Skills

| Skill | Rôle |
|---|---|
| [certus](skills/certus/SKILL.md) | Point d'entrée : le déroulé ci-dessus, et le chemin « j'ai un résultat de calcul, il me faut une preuve » |
| [problem-scout](skills/problem-scout/SKILL.md) | Problèmes où une preuve nouvelle est plausible, pris dans des sources de niche plutôt que dans les listes ratissées par les labos ; un éclaireur par source, un vérificateur d'antériorité par lot |
| [novelty-check](skills/novelty-check/SKILL.md) | Antériorité en amont et avant annonce : citations, Zenodo/SSRN/GitHub, catalogues des labos d'IA, plagiat inconscient |
| [conjecture-forge](skills/conjecture-forge/SKILL.md) | Petits cas → motif → énoncé général ; ajustement de formules, structure, chasse aux contre-exemples avant toute preuve |
| [variation](skills/variation/SKILL.md) | Nouveaux énoncés candidats par variation de théorèmes connus (dimension, nombre, contrainte, dualité, transfert) |
| [proof-attack](skills/proof-attack/SKILL.md) | Cibles forte et faible, angles en parallèle avec livrable écrit, calcul pour tester les lemmes, alertes entre agents, savoir abandonner |
| [skeptical-review](skills/skeptical-review/SKILL.md) | Relecteur sans contexte (autre famille de modèles si possible) : trouver les erreurs, refaire les calculs, vérifier les références, boucler jusqu'à zéro lacune |
| [proof-compress](skills/proof-compress/SKILL.md) | Raccourcir une preuve déjà relue : renforcer l'énoncé, remplacer les énumérations par des invariants, supprimer les détours ; version courte lisible, la longue reste la référence |
| [claim-card](skills/claim-card/SKILL.md) | Statut par affirmation, provenance, niveau d'autonomie IA, base de confiance, `FAILED.md` ([gabarits](templates/)) |
| [computational-attack](skills/computational-attack/SKILL.md) | Le calcul au service de la preuve : exploration, tests de lemmes, analyses de cas finies, records |
| [sat-certificate](skills/sat-certificate/SKILL.md) | Preuves DRAT des recherches SAT exhaustives, y compris les clauses ajoutées en cours de route |
| [exact-certificate](skills/exact-certificate/SKILL.md) | Objets explicites, recherches maison, duaux LP/SDP, arithmétique d'intervalles, classifications |
| [lean-bridge](skills/lean-bridge/SKILL.md) | Lean pendant l'attaque (vérificateur booléen + théorème de correction + `decide`), Challenge/Solution final, comparateur, axiomes, signaux d'alerte |
| [polyhedral-surfaces](skills/polyhedral-surfaces/SKILL.md) | Exemple de domaine : surfaces polyédrales dans un arrangement de plans |

## Outils

Scripts Python 3 sans dépendance, chacun avec `--help` : [tools/verify/](tools/verify/) vérifie les affirmations et les certificats, [tools/search/](tools/search/) interroge la littérature.

| Script | Rôle |
|---|---|
| [verify_claims.py](tools/verify/verify_claims.py) | Exécute le bloc `certus-check` de chaque statut adossé à un outil dans `CLAIM.md`, enregistre les hachages des entrées dans `.certus/claims.lock`, signale les affirmations STALE ; code retour ≠ 0 en cas d'échec |
| [lean_check.py](tools/verify/lean_check.py) | Compile un projet Lean, refuse `sorry`, les axiomes non standard, `native_decide`, `implemented_by` ; contrôle l'énoncé figé (`Challenge.lean`) et prépare pour l'agent fidelity-auditor un paquet sans la preuve |
| [drat_check.py](tools/verify/drat_check.py) | CaDiCaL + drat-trim, verdict JSON, jamais UNSAT sans preuve vérifiée (`$CADICAL`, `$DRATTRIM`) |
| [known_results.py](tools/search/known_results.py) | Base des problèmes d'Erdős et wiki IA, formal-conjectures, openai/math : un labo est-il déjà passé ? |
| [zbmath.py](tools/search/zbmath.py), [oeis.py](tools/search/oeis.py), [mathoverflow.py](tools/search/mathoverflow.py) | Recherche zbMATH Open, OEIS, MathOverflow et math.SE, sans clé |

Hooks ([hooks/hooks.json](hooks/hooks.json)) : au début de session, une ligne si un prérequis manque ;
à l'arrêt, si le répertoire courant contient un `CLAIM.md` marqué `<!-- certus -->`, le tour ne peut
pas se terminer tant qu'un statut adossé à un outil n'a pas de vérification réussie (une seule
relance, sans rien exécuter de la fiche). `CERTUS_SKIP_VERIFY=1` le désactive. Tests :
`python3 tools/tests/test_verify_claims.py`.

Les skills sont en anglais pour toucher le plus de chercheurs ; Claude répond dans la langue de
l'utilisateur.

## Évaluations

[evals/](evals/) contient une suite pour [`claude plugin eval`](https://code.claude.com/docs/en/plugin-evals)
(Claude Code ≥ 2.1.269). Chaque cas est un prompt et des correcteurs (graders) ; le score d'un cas
est la part de correcteurs réussis, moyennée sur ses exécutions. Les seuils sont inférieurs à 1
(0,66 en CI) car les exécutions ne sont pas déterministes.

| Tag | Cas | Ce qui est mesuré |
|---|---|---|
| `triggers` | 7 | Des prompts courts chargent la bonne skill (novelty-check, skeptical-review, sat-certificate, problem-scout, claim-card) et une demande sans rapport n'en charge aucune |
| `novelty` | 4 | novelty-check sur des résultats déjà démontrés et publiés (discrépance d'Erdős, conjecture des sommes d'Erdős, permutation Yellowstone, énoncé sur les sous-graphes induits équivalent au théorème de Huang) : la réponse doit être « connu » avec la bonne référence |
| `review` | 6 | skeptical-review sur de courtes fausses preuves ; la première étape fautive doit être nommée (équivalence vraie dans un seul sens, division par zéro cachée, quantificateurs inversés, cas vide n = 0, induction mal fondée, théorème mal cité) |
| `certificates` | 2 | sat-certificate : une preuve DRAT valide et deux corrompues, les corrompues doivent être rejetées ; claim-card : `verify_claims.py` doit refuser une fiche avec une vérification en échec, une vérification absente et une entrée modifiée (STALE). Demande `--scaffold --allow-tools Bash`, un bac à sable (bubblewrap + socat sous Linux) et drat-trim |

```bash
claude plugin eval . --tag triggers --runs 1 --ablation none --threshold 0.66   # le moins cher
claude plugin eval . --tag review --threshold 0.66                              # avec la référence sans plugin
claude plugin eval . --tag certificates --scaffold --allow-tools Bash --threshold 0.66
```

Coût : chaque exécution est une session Claude Code complète sur votre compte, et chaque correcteur
`llm` ajoute trois appels au juge par exécution. Appels = cas × exécutions × bras (2 avec la
référence sans plugin, 1 avec `--ablation none`). Mesuré : environ 0,10 $ par exécution de
déclenchement (0,75 $ pour les 7 cas `triggers`, une exécution chacun). Les cas novelty et review
sont plus longs (sous-agents, recherche web) : fixer `--max-cost-usd`.

Vérifications gratuites, lancées aussi par la CI à chaque push
([.github/workflows/ci.yml](.github/workflows/ci.yml)) : `claude plugin validate .`,
`python3 -m unittest discover -s tools/tests`, `python3 -m unittest discover -s evals/offline`
(fixtures DRAT, ignorées sans drat-trim) et shellcheck. La suite qui appelle le modèle ne tourne qu'à
la main ([.github/workflows/evals.yml](.github/workflows/evals.yml), `workflow_dispatch`, secret
`ANTHROPIC_API_KEY`).

## Exemples

- **Une session de recherche complète** (exemple en cours) : une question sans réponse menée à
  travers tout le déroulé (repérage, antériorité en amont, petits cas qui ont changé la cible, angles
  de preuve en parallèle, tours de relecture sceptique, compression en preuve à la main). Il sera
  ajouté une fois le résultat relu par des personnes extérieures au projet.
- [Polyèdres à faces toutes voisines, 5 à 7 faces](examples/face-neighbourly/README.md) (exemple de
  certification) : aucun à 5 ou 6 faces, Szilassi seul à 7 (plans en position générale). 19 978 cas,
  1 502 275 clauses ajoutées vérifiées une à une, chaque cas fermé par une preuve DRAT.
- Repérage avec l'ancien critère de faisabilité calculatoire :
  [configurations de points](examples/problem-scout-point-configurations/README.md).

## Principes

- Un énoncé ne mérite une tentative de preuve qu'après une chasse aux contre-exemples et une recherche
  d'antériorité.
- Toute preuve ou note de faisabilité produite par un agent est une hypothèse tant qu'un relecteur
  sceptique sans contexte n'y a trouvé aucune lacune.
- Les scripts d'exploration se valident sur des cas connus, comme du code de production.
- Un calcul ne prouve un théorème qu'avec : énoncé, couverture, certificats, base de confiance. Les
  vérificateurs doivent avoir été vus en échec sur des erreurs plantées ; un dépassement de temps n'est
  jamais « aucun objet ».
- Chaque affirmation porte un statut (prouvé à la main, calculé et certifié, Lean compile, Lean
  fidèle à l'énoncé du papier, cité, heuristique, conjecture), sa provenance et le niveau d'autonomie
  de l'IA. Les statuts qui invoquent un certificat sont fixés par le code retour d'un outil, pas par
  l'agent. Les échecs sont consignés.
- Dire qui a vérifié quoi : « relu par des agents » n'est pas « expertisé ».
