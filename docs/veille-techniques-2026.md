# Veille technique : découvrir des théorèmes avec un agent IA (2024 → décembre 2026)

*Rédigée le 16 décembre 2026 pour Certus. Sources primaires lues (articles arXiv, billets des labos,
dépôts GitHub, blog de Tao, Quanta) sauf mention contraire. `[À VÉRIFIER]` = affirmation trouvée
seulement en source secondaire, ou dont je n'ai pas lu le texte intégral.*

---

## 0. Ce qui a changé en 2026 (à lire en premier)

1. **La « longue traîne » des problèmes ouverts est ratissée en masse par les labos.** OpenAI a posé
   environ 4 000 problèmes ouverts à un modèle interne, avec environ 3 h de calcul « ChatGPT Pro » par
   résultat, et publie **752 manuscrits regroupés en 380 familles** dans
   [github.com/openai/math](https://github.com/openai/math), dont environ 42 % sont formalisés en Lean
   (README consulté le 16/12/2026). DeepMind (AlphaProof Nexus) a attaqué les 353 problèmes d'Erdős
   formalisés et les 492 conjectures OEIS de
   [formal-conjectures](https://github.com/google-deepmind/formal-conjectures). Epoch AI fait passer
   tous les modèles sur ces mêmes listes ([OEIS Open](https://arxiv.org/abs/2608.11941),
   [FrontierMath Erdős](https://epoch.ai/benchmarks/frontiermath-erdos)).
   **Conséquence pour Certus : une liste publique et formalisée de problèmes ouverts est désormais
   un terrain où un amateur arrive en retard.** L'avantage d'un individu tient au choix de problèmes
   *hors* de ces listes, à la formulation de **nouveaux énoncés** et à la compréhension du résultat.
2. **Les modèles généralistes prouvent seuls des résultats importants.** Exemples : le contre-exemple
   à la conjecture des distances unités d'Erdős
   ([OpenAI, 20/05/2026](https://openai.com/index/model-disproves-discrete-geometry-conjecture/)),
   obtenu par un modèle généraliste sans échafaudage dédié ; [dix résultats « Astra »](https://www.openai.com/index/ten-advances-in-mathematics/)
   (01/08/2026, environ 2 000 $ de jetons, certificats Lean) ; la réponse négative au problème du
   sous-espace invariant par Claude, publiée dans
   [anthropics/formal-math](https://raw.githubusercontent.com/anthropics/formal-math/main/README.md)
   et relue par Tao ([billet du 15/12/2026](https://terrytao.wordpress.com/2026/12/15/a-motivated-explanation-of-the-negative-solution-to-the-invariant-subspace-problem/)).
   Le facteur limitant n'est plus « trouver une preuve » mais **vérifier, situer dans la littérature,
   comprendre et choisir l'énoncé**.
3. **Lean + comparateur est devenu le standard d'acceptation.** FrontierMath Erdős n'accepte une
   solution que si elle passe *Comparator* (même énoncé, axiomes autorisés, rejeu par le noyau) dans
   un bac à sable hors ligne. anthropics/formal-math exige `lake build`, aucun `sorry` hors des
   fichiers `Challenge`, et la vérification par le comparateur Palomar avec le noyau `nanoda`.
4. **La communauté réagit contre la « math slop ».** On peut lire la
   [déclaration de 25 médaillés Fields](https://terrytao.wordpress.com/2026/09/11/a-severe-misalignment-of-ai-in-mathematics/),
   le billet de Cohn sur la [dette technique des maths générées par IA](https://terrytao.wordpress.com/2026/09/15/the-technical-debt-of-ai-generated-mathematics/)
   et le billet de Hales sur la [fiabilité de Lean](https://terrytao.wordpress.com/2026/10/09/what-mathematicians-should-know-about-the-lean-theorem-proverquestions-of-reliability-and-ai/).
   Un résultat sans explication humaine vaut de moins en moins. Selon Tao, la **narration** (les
   chemins non pris, la motivation) devient la partie précieuse d'un article.

---

## 1. Systèmes de DÉCOUVERTE (constructions, contre-exemples, conjectures)

### 1.1 FunSearch → AlphaEvolve (DeepMind)
- **Principe.** Un LLM écrit et modifie des *programmes* qui construisent un objet. Un évaluateur
  automatique note l'objet et une base évolutionnaire conserve les meilleurs programmes. On cherche
  le programme, pas l'objet : il se généralise souvent à tout n.
- **Résultats vérifiés.** [Georgiev, Gómez-Serrano, Tao, Wagner, arXiv 2511.02864](https://arxiv.org/abs/2511.02864)
  ont testé 67 problèmes (analyse, combinatoire, géométrie, théorie des nombres). AlphaEvolve
  améliore la meilleure solution connue sur 23 problèmes et l'égale sur 36
  ([Quanta, 13/04/2026](https://www.quantamagazine.org/the-ai-revolution-in-math-has-arrived-20260410/)).
  Autres résultats : un gadget MAX-4-CUT donnant une borne d'inapproximabilité de 0,987
  ([Google Research](https://research.google/blog/ai-as-a-research-partner-advancing-theoretical-computer-science-with-alphaevolve/)) ;
  des bornes de Ramsey ([arXiv 2603.09172](https://arxiv.org/abs/2603.09172), cité par
  [DeepMind, 07/05/2026](https://deepmind.google/blog/alphaevolve-impact/)) ; des bornes
  inférieures pour le TSP (arXiv 2509.18057). **Cas d'école pour Certus** : sur demande d'Ellenberg,
  AlphaEvolve a proposé des permutations qui marchaient pour les petits n. Les humains ont reconnu
  le motif (permutations « dyadiquement bien distribuées ») puis l'ont *prouvé* pour tout n = 2^m.
  Résultat : des intervalles de Bruhat qui sont des hypercubes de dimension m·2^(m−1), optimaux à une
  constante près ([arXiv 2601.01235](https://arxiv.org/abs/2601.01235)).
- **Coût / accès.** AlphaEvolve est fermé pour les chercheurs individuels. Il est en disponibilité
  générale sur Google Cloud pour les entreprises depuis juillet 2026 `[À VÉRIFIER : conditions]`.
  Le code de FunSearch n'a pas été publié.
- **Intégration.** Utiliser une réimplémentation ouverte (§1.2).

### 1.2 Réimplémentations ouvertes : OpenEvolve, ShinkaEvolve, ThetaEvolve, funsearch d'Ellenberg et al.
- **OpenEvolve** ([github.com/algorithmicsuperintelligence/openevolve](https://github.com/algorithmicsuperintelligence/openevolve)) :
  clone ouvert d'AlphaEvolve. Son README annonce 2,634 pour l'empilement de 26 cercles, contre
  2,63586 pour AlphaEvolve. Un test indépendant avec GPT-5.1 n'a atteint que 2,6307 pour 6,85 $
  ([arXiv 2605.19633](https://arxiv.org/abs/2605.19633), auteurs concurrents : prudence).
- **ShinkaEvolve** (Sakana, [arXiv 2509.19349](https://arxiv.org/abs/2509.19349)) : rejet des
  mutations de code trop proches de l'existant (*novelty rejection sampling*), échantillonnage des
  parents équilibré et choix des LLM par bandit. Il a établi un record pour les cercles avec
  **150 échantillons** seulement. Dépôt `[À VÉRIFIER : github.com/SakanaAI/ShinkaEvolve]`.
  Attention : les records ne se comparent pas directement, car ShinkaEvolve tolère un chevauchement
  de 10⁻⁷ alors qu'AlphaEvolve n'en tolère aucun (remarque de ThetaEvolve,
  [arXiv 2511.23473](https://arxiv.org/abs/2511.23473)). **Leçon pour Certus : un record doit être
  revérifié en arithmétique exacte**, et exact-certificate le fait déjà.
- **funsearch « pour mathématiciens »** ([Ellenberg et al., arXiv 2503.11061](https://arxiv.org/abs/2503.11061)) :
  il suffit de modifier un petit bloc Python et de choisir un LLM via API. Pas de GPU nécessaire.
- **Coût.** Gratuit (code ouvert) + API LLM : quelques dollars à quelques dizaines de dollars par
  campagne.
- **Intégration Certus.** Ajouter un outil `tools/evolve/` : un gabarit d'évaluateur
  (`evaluate(program) -> score, objet`) branché sur OpenEvolve ou ShinkaEvolve, avec Claude comme
  opérateur de mutation. Cas d'usage : **chercher des contre-exemples à un lemme ou une conjecture
  candidate**, ou des constructions extrémales, avant d'investir dans une preuve. Les sorties
  passent toujours par exact-certificate.

### 1.3 TTT-Discover (entraînement au moment du test)
- **Principe.** Au lieu d'interroger un LLM figé, on fait de l'apprentissage par renforcement *sur
  le problème lui-même* pendant la recherche ([arXiv 2601.16175](https://arxiv.org/abs/2601.16175)).
- **Résultats.** Nouveaux records sur le problème du recouvrement minimum d'Erdős et sur une
  inégalité d'autocorrélation.
- **Coût.** Environ quelques centaines de dollars par problème via l'API Tinker, avec le modèle
  ouvert gpt-oss-120b. Code : [github.com/test-time-training/discover](https://github.com/test-time-training/discover).
- **Intégration.** Pas prioritaire : à réserver à un record numérique précis, une fois l'approche
  évolutionnaire (§1.2) épuisée.

### 1.4 PatternBoost (Charton, Ellenberg, Wagner, Williamson, 2024) et RL de Wagner (2021)
- **Principe.** PatternBoost alterne une recherche locale classique, qui produit de bonnes
  constructions, et un transformer entraîné sur les meilleures d'entre elles, dont les
  échantillons réamorcent la recherche ([arXiv 2411.00566](https://arxiv.org/abs/2411.00566)).
  L'ancêtre est la méthode d'entropie croisée de Wagner, qui a réfuté plusieurs conjectures de
  théorie des graphes ([arXiv 2104.14516](https://arxiv.org/abs/2104.14516)).
- **Résultats.** Un contre-exemple à une conjecture ouverte depuis 30 ans (selon le résumé de
  l'article). Pour les graphes sans C4 à 33 sommets, il retrouve l'optimum de 96 arêtes mais ne bat
  pas les records pour n plus grand (blog d'Ellenberg). Une suite a trouvé des contre-exemples à la
  log-concavité des suites d'indépendance des arbres ([arXiv 2510.18826](https://arxiv.org/abs/2510.18826)) `[À VÉRIFIER : statut exact]`.
- **Coût.** Petit transformer, un GPU grand public suffit. Code `[À VÉRIFIER]`.
- **Intégration.** Une variante de la « descente guidée » déjà présente dans computational-attack,
  pour les problèmes où les bonnes constructions partagent une structure apprenable (graphes,
  matrices 0/1, permutations).

### 1.5 Générateurs de conjectures « à partir des données »
| Système | Principe | Résultat | Accès |
|---|---|---|---|
| **Ramanujan Machine** ([Nature 2021, arXiv 1907.00205](https://arxiv.org/abs/1907.00205)) | Appariement numérique (méthode « rencontre au milieu » et descente de gradient) de fractions continues avec des constantes | Dizaines de formules pour π, e, ζ(3), beaucoup prouvées depuis | Ouvert ; pas de suite 2025-2026 trouvée |
| **TxGraffiti** (Davila, [arXiv 2409.19379](https://arxiv.org/abs/2409.19379)) | Programmation linéaire sur une base d'invariants de graphes → inégalités candidates, puis filtres heuristiques | De nombreuses publications en théorie des graphes depuis 2017 | Ouvert, interface web |
| **PatternMiner** ([arXiv 2611.33966](https://arxiv.org/abs/2611.33966), nov. 2026) | Le LLM génère des jeux de données → entraîne de petits modèles → interprétabilité mécaniste → conjecture → chasse aux contre-exemples avec un logiciel de maths → preuve | Nouveaux théorèmes : positivité de Schubert, positivité de Schur pour des immanants, cas restreint de l'invariance combinatoire de Kazhdan-Lusztig | Code : [github.com/uw-math-ai/PatternMiner](https://github.com/uw-math-ai/PatternMiner) |
| **Conjecturing-Proving Loop** (Kasaura et al., [arXiv 2509.14274](https://arxiv.org/abs/2509.14274)) | Boucle « générer des conjectures → prouver en Lean », chaque tour conditionné par les théorèmes et preuves précédents | Redécouvertes surtout ; les auteurs avouent des conjectures peu profondes | Ouvert |
| **Theorem Evolution Graph** (Kambhamettu, Krashen, Ungar, [arXiv 2611.19108](https://arxiv.org/abs/2611.19108), nov. 2026) | Suit les citations d'un article-graine en amont et en aval, extrait les théorèmes, note *comment* chacun dérive d'un autre (hypothèse changée, conclusion renforcée, portée étendue), puis extrapole ces étapes | Conjectures jugées plus significatives et ambitieuses (par des LLM juges et un expert), mais moins plausibles | Article seulement |

**Intégration.** Ces travaux forment la brique qui manque le plus à Certus : une skill qui produit
des énoncés nouveaux, détaillée au §4 et au classement.

### 1.6 Systèmes multi-agents de « recherche »
- **AI co-scientist** (Google, Nature, 19/05/2026) : orienté sciences du vivant. Rien sur la
  génération de conjectures mathématiques.
- **AI co-mathematician** (DeepMind, [arXiv 2605.06651](https://arxiv.org/abs/2605.06651)) : espace
  de travail asynchrone et persistant. Il gère l'incertitude, **trace les hypothèses qui ont échoué**
  et couvre idéation, littérature, calcul et preuve. 48 % sur FrontierMath Tier 4. Accès réservé.
  Selon une source secondaire, un agent relecteur y a repéré une preuve fausse sur un problème du
  cahier de Kourovka, réparée ensuite par Lackenby `[À VÉRIFIER]`.
- **Aletheia** (DeepMind, [arXiv 2602.10177](https://arxiv.org/abs/2602.10177)) : boucle
  générer → vérifier → réviser en langage naturel sur Gemini Deep Think. Propose des **niveaux
  d'autonomie et de nouveauté** et des « *human-AI interaction cards* » pour la transparence.
- **ARIS** ([arXiv 2605.03042](https://arxiv.org/abs/2605.03042), [dépôt](https://github.com/wanshuiyin/Auto-claude-code-research-in-sleep)) :
  harnais **à base de skills Markdown pour Claude Code** (plus de 65 skills), pensé pour la recherche
  en ML. Idée clé : l'exécutant est relu par **un relecteur d'une autre famille de modèles**. Il
  ajoute un audit en trois étapes (intégrité, correspondance résultat → affirmation, audit des
  affirmations) contre le risque nommé « *plausible unsupported success* ».
  *Note : « MathRSI » (cité dans novelty-check) reste introuvable par recherche web
  `[À VÉRIFIER : nom exact]`. Le seul « ARIS » trouvé est ce harnais de recherche ML, pas un système
  mathématique.*
- **The Agentic Researcher** (Zimmer, Pokutta et al., [arXiv 2603.15914](https://arxiv.org/abs/2603.15914),
  [dépôt](https://github.com/ZIB-IOL/The-Agentic-Researcher)) : règles méthodologiques écrites comme
  prompts d'agent CLI (Claude Code, Codex), dans un conteneur isolé. Taxonomie en 5 niveaux
  d'intégration de l'IA. Sessions autonomes de plus de 20 h.
- **Iteris** ([arXiv 2606.02484](https://arxiv.org/abs/2606.02484)) : boucles agentiques pour les
  maths computationnelles. Il a produit sur deux problèmes ouverts un diagramme de phase et un
  contre-exemple sur la factorisation QR à pivotage de colonnes, *après correction par des experts*.

---

## 2. Systèmes de PREUVE

| Système | Ce qu'il fait | Résultats vérifiables | Accès pour un individu |
|---|---|---|---|
| **AlphaProof Nexus** (DeepMind, [arXiv 2605.22763](https://arxiv.org/abs/2605.22763)) | Agent de recherche de preuves formelles en Lean sur problèmes ouverts | **9/353** problèmes d'Erdős ouverts et **44/492** conjectures OEIS, pour quelques centaines de dollars par problème. **Un agent basique qui alterne génération LLM et vérification Lean a résolu les 9 mêmes**, plus cher sur les plus durs. Preuves publiques : google-deepmind/alphaproof-nexus-results | Fermé ; la leçon d'architecture est réutilisable |
| **Aristotle** (Harmonic, [arXiv 2510.01346](https://arxiv.org/abs/2510.01346)) | Remplit des `sorry`, formalise, réfute avec contre-exemple | Vérification Lean du problème d'Erdős n° 728, stratégie trouvée par GPT-5.2 Pro ([arXiv 2601.07421](https://arxiv.org/abs/2601.07421)) ; n° 650 ([arXiv 2603.28636](https://arxiv.org/abs/2603.28636)) | Tarif à l'usage, **intégration MCP utilisable depuis Claude** ([harmonic.fun/aristotle](https://www.harmonic.fun/aristotle/)) ; tarifs non publiés |
| **Gauss** (Math Inc) | Autoformalisation à grande échelle | Théorème des nombres premiers fort (environ 25 000 lignes, sept. 2025) ; fin de la formalisation de l'empilement de sphères en dimension 8 et dimension 24 (environ 120 000 lignes) `[À VÉRIFIER : sources surtout presse et entreprise ; l'équipe CMU critique la lisibilité du code]` | Fermé |
| **Leanstral 1.5** (Mistral, [02/07/2026](https://mistral.ai/news/leanstral-1-5/)) | Prouveur Lean, 119 milliards de paramètres dont 6 milliards actifs, Apache-2.0 | 587/672 sur PutnamBench (pass@8, 4 millions de jetons) ; environ 4 $ par problème selon Mistral | **API gratuite** (`leanstral-1-5`) et poids sur Hugging Face |
| **Seed-Prover 1.5** (ByteDance, [arXiv 2512.17260](https://arxiv.org/abs/2512.17260)) | Prouveur agentique | 88 % PutnamBench, 80 % Fate-H, 33 % Fate-X (chiffres du fabricant) | API annoncée, poids non confirmés |
| **Goedel-Prover-V2** ([arXiv 2508.03613](https://arxiv.org/abs/2508.03613)) | Modèles ouverts de 8 et 32 milliards de paramètres, autocorrection guidée par le compilateur | Meilleur modèle ouvert mi-2025 (MiniF2F 84,6 % pass@32 pour le 8B) | Ouvert, un GPU suffit |
| **DeepSeek-Prover-V2** | 671 milliards de paramètres | MiniF2F 82,4 % (budget 32) | Ouvert mais énorme |
| **Kimina-Prover** | Prouveur ouvert (Numina/Moonshot, 2025) | `[À VÉRIFIER : non relu]` | Ouvert |
| **AxProverBase** ([arXiv 2602.24273](https://arxiv.org/abs/2602.24273)) | Agent minimal ouvert | **Le facteur principal de performance est la capacité de raffinement itératif de la preuve** | Ouvert |
| **Modèles de frontière** (Claude, GPT, Gemini) | Raisonnement informel, puis Lean | openai/math : 752 manuscrits ; dix résultats d'Astra ; anthropics/formal-math : sous-espace invariant, VP≠VNP, ETH `[ces deux dernières affirmations sont spectaculaires et pas encore validées par la communauté, À VÉRIFIER]` ; Alpöge annonce un certificat Lean de GRH ([Tao, 24/11/2026](https://terrytao.wordpress.com/2026/11/24/g-r-h-polymath/), validation en cours) | Abonnement ou API ; Claude Code est déjà l'environnement de Certus |

**Leçon commune la plus utile** (OEIS Open, [arXiv 2608.11941](https://arxiv.org/abs/2608.11941)) :
avec **des outils minimaux** (Lean et calcul) et 50 $ par tentative, des modèles généralistes
résolvent 147/492 conjectures OEIS. **L'accès à 476 000 articles arXiv n'a pas amélioré le score,
ni des boucles d'agent plus sophistiquées.** Ce qui compte : un modèle fort, un vérificateur formel
dans la boucle et du budget. AlphaProof Nexus le confirme (l'agent basique suffit) ; AxProverBase
aussi (le raffinement itératif domine).

---

## 3. MÉTHODOLOGIES humain + IA publiées (2025-2026)

### 3.1 La boucle « Erdős » des amateurs (Price, Barreto)
Source : [Quanta, 03/08/2026](https://www.quantamagazine.org/how-ai-tore-through-a-mathematical-community-20260803/).
- **Générer, puis faire vérifier par une instance fraîche** (sans le contexte de génération), et
  répéter jusqu'à obtenir quelque chose de viable. Ensuite, vérification formelle avec Aristotle,
  puis relecture par des mathématiciens compétents.
- Une astuce de prompt rapportée : présenter le problème comme **plus facile qu'il n'est**. Gómez-Serrano
  note aussi que les prompts encourageants aident AlphaEvolve.
- Échecs instructifs : la « solution » au problème n° 333 était déjà prouvée par Erdős en 1977.
  Conséquence, la communauté a déplacé l'effort vers la **recherche bibliographique avant
  l'annonce**.
- Problème n° 1196 : la sortie brute de GPT-5.4 Pro était « assez mauvaise ». Il a fallu un expert
  (Lichtman, Tao) pour extraire l'idée clé, raccourcir la preuve et la **généraliser** à d'autres
  problèmes (1217, Banks-Martin) ([arXiv 2605.00301](https://arxiv.org/abs/2605.00301)).
  **La valeur ajoutée humaine est la généralisation.**

### 3.2 Leçons de DeepMind sur 700 problèmes d'Erdős (Feng et al., [arXiv 2601.22401](https://arxiv.org/abs/2601.22401))
- Sur 13 problèmes « résolus », **8 l'étaient déjà dans la littérature** et 1 était une redécouverte
  indépendante. Seuls 5 sont de vraies nouveautés autonomes.
- Le statut « ouvert » venait de **l'obscurité, pas de la difficulté**.
- Risque nommé « **plagiat inconscient** » : le modèle restitue une preuve publiée sans le savoir.
- Pipeline : un filtrage automatique par vérification en langage naturel réduit l'espace, puis des
  experts jugent correction **et** nouveauté.
- Sur le conseil de Tao : **publier les taux d'échec**, contre le biais du survivant.

### 3.3 Protocoles d'évaluation qui servent de modèle
- **FrontierMath Erdős** ([Epoch](https://epoch.ai/benchmarks/frontiermath-erdos)) : énoncé Lean
  relu par Bloom quand il est autoformalisé. Validation par Comparator (énoncé identique, axiomes
  autorisés, rejeu par le noyau). Deux conteneurs Docker sans réseau, 300 $ et 72 h par problème.
  Problèmes choisis indépendants les uns des autres.
- **OEIS Open, signaux d'alerte** (fil [SeqFan](https://groups.google.com/g/seqfan/c/gbb7MKvandc)) :
  « **une conjecture difficile résolue pour pas cher (environ 1 $) est un signal d'alerte de
  mauvaise formalisation** ». Il y a eu au moins une réfutation fausse, l'agent ayant confondu deux
  suites OEIS (A376418 et A129251). Le modèle a aussi déjà *détecté* un énoncé mal formalisé
  (cas n = 0).
- **Formal Conjectures** ([arXiv 2605.13171](https://arxiv.org/abs/2605.13171)) : 7 559 énoncés,
  dont **1 642 conjectures ouvertes**. Les preuves et réfutations produites par IA servent
  explicitement à **auditer** les formalisations. Versions de benchmark figées ; une correction de
  formalisation crée une nouvelle version.

### 3.4 Fiabilité de Lean (Hales, sur le blog de Tao, [09/10/2026](https://terrytao.wordpress.com/2026/10/09/what-mathematicians-should-know-about-the-lean-theorem-proverquestions-of-reliability-and-ai/))
- Plusieurs **bugs de cohérence du noyau Lean ont été trouvés en 2026**, dont un qui permettait une
  « réfutation » illicite de la conjecture de Collatz.
- Une preuve Lean ne doit pas être acceptée **sans audit humain de la fidélité de l'énoncé et de
  chaque définition**. Cet audit est bien plus facile que de vérifier la preuve.
- Faire vérifier par plusieurs noyaux indépendants (langages et matériels différents). Le
  vérificateur vérifié « Con-Leche » est cité comme plus sûr `[À VÉRIFIER : nom et disponibilité]`.
- Les résultats « fondationnels » générés par IA sont à auditer : risque de porte dérobée.

### 3.5 Compréhension et rédaction
- **Cohn, dette technique** : une preuve correcte mais cryptique est une dette que d'autres
  paieront. Il faut assumer la responsabilité de la contribution et expliquer d'où vient le résultat.
- **Tao, 15/12/2026** : un article « motivé » de 35 pages pour expliquer une preuve IA de 5 pages,
  avec les bifurcations, les mauvais choix délibérés et les progrès partiels. « *La narration […]
  deviendra le contenu le plus précieux.* »
- **Étiquettes de statut du SAIR Understanding Challenge**
  ([Tao, 04/12/2026](https://terrytao.wordpress.com/2026/12/04/new-sair-competition-the-understanding-challenge/),
  [règles](https://github.com/SAIRcompetition/understanding-challenge-season1)) : chaque affirmation
  porte une étiquette **proved / Lean-verified / computed / cited / heuristic / conjectured**.
- **Diffusion** : [anonymath.ai](https://terrytao.wordpress.com/2026/12/08/anonymath-ai/) accueille
  les résultats 100 % IA sans revendiquer de crédit personnel.

### 3.6 Retours d'usage individuels (Quanta 04/2026)
- Ryu (convergence de Nesterov, [arXiv 2510.23513](https://arxiv.org/abs/2510.23513)) : « *J'ai dû
  jouer le rôle du vérificateur* ». Il garde les parties correctes et les réinjecte avec de nouveaux
  prompts.
- Vakil et al. ([arXiv 2601.07222](https://arxiv.org/abs/2601.07222)) : l'IA prouve un cas simple,
  les humains esquissent le cas général, l'IA le complète. **Du cas particulier au cas général.**
- Pak : les LLM trouvent des références et des connexions que la recherche par mots-clés rate.
- « Vibe proving » : un modèle grand public (ChatGPT-5.2 Thinking) prouve une conjecture de
  Ran-Teng ([arXiv 2602.18918](https://arxiv.org/abs/2602.18918)) ; l'humain reste nécessaire pour
  la vérification finale. La « vibe reasoning » de Microsoft ([arXiv 2512.19287](https://arxiv.org/abs/2512.19287))
  combine GPT-5 et Gemini avec exécution Python et **mémoire sur fichiers**. Le Duc et Liberti
  ([arXiv 2510.12829](https://arxiv.org/abs/2510.12829)) font jouer à plusieurs instances les rôles
  de prouveurs et de vérificateurs.
- Polymath + IA : proposition de Hajaj, Kalai et Kaminer ([Kalai, 03/04/2026](https://gilkalai.wordpress.com/2026/04/03/polymath-plus-ai/)) ;
  projet de Gowers sur le problème du mot dans les groupes d'Artin-Tits
  ([Gowers, 20/03/2026](https://gowers.wordpress.com/2026/03/20/group-and-semigroup-puzzles-and-a-possible-polymath-project/)).
  Pas encore de méthodologie détaillée publiée.

---

## 4. Techniques concrètes pour trouver des énoncés NOUVEAUX et VRAIS

| Technique | Exemple publié | Mise en œuvre pour un individu |
|---|---|---|
| **Petits cas → motif → énoncé général** | Bruhat-hypercubes (AlphaEvolve trouve les petits n, les humains devinent et prouvent tout n) ; Vakil et al. | Calculer l'objet ou l'optimum pour n = 1…N ; demander au modèle une règle *programmable* ; tester la règle sur N+1…N+k **avant** toute preuve |
| **Ajustement de formules sur des suites** | Ramanujan Machine (fractions continues), OEIS Open | `gfun`/guessing (récurrences P-récursives), `FindLinearRecurrence`, PSLQ/LLL, superseeker de l'OEIS, fonctions génératrices ; puis exiger une *raison* structurelle |
| **Inégalités entre invariants** | TxGraffiti (PL sur une base d'invariants), PatternMiner | Base de données d'objets (nauty/geng, plantri) × invariants ; PL pour les bornes serrées ; garder les inégalités **atteintes par une famille infinie** |
| **Variation de théorèmes connus** | Theorem Evolution Graph | Pour un théorème T : affaiblir une hypothèse, renforcer la conclusion, changer l'espace (ℤ→ℝ, graphes→hypergraphes, dimension d→d+1), dualiser ; tester chaque variante par calcul |
| **Transfert de technique** | Distances unités : réseau de Gauss → corps de nombres plus riches, tours de corps de classes ; la même technique a ensuite réfuté une version réelle de somme-produit (Quanta 08/2026) | Après chaque résultat, demander « où d'autre cette construction ou cet argument s'applique-t-il ? » (1196 → 1217 → Banks-Martin) |
| **Chasse aux contre-exemples guidée** | Wagner (RL), PatternBoost, AlphaEvolve (« tester rapidement des inégalités », Tao) | Évolution de programmes (§1.2) ou recherche locale sur chaque conjecture candidate et sur chaque lemme intermédiaire |
| **Interprétabilité de petits modèles** | PatternMiner | Entraîner un petit classifieur sur les données et lire les traits qu'il utilise ; coûteux à mettre en place, à garder pour l'algèbre combinatoire |

Principe transversal tiré de toutes ces sources : **un énoncé ne mérite une tentative de preuve
qu'après avoir survécu à une chasse aux contre-exemples sérieuse et à une recherche d'antériorité**.

---

## 5. Classement : les 8 intégrations les plus rentables pour Certus

Critère : gain attendu sur la découverte de théorèmes nouveaux et *vrais*, divisé par le coût pour
un individu sous Claude Code.

### 1. Nouvelle skill `conjecture-forge` (petits cas → motif → énoncé → chasse aux contre-exemples)
*Sources : Bruhat/AlphaEvolve, Vakil, PatternMiner, Ramanujan Machine, TxGraffiti.*
- Étapes : (a) calculer exactement l'objet pour n ≤ N (réutiliser computational-attack) ;
  (b) **plusieurs générateurs en parallèle** : ajustement de suite (gfun, PSLQ, OEIS), inégalités
  par PL entre invariants, règle de construction programmable proposée par le LLM ; (c) **tests
  d'extrapolation** sur N+1…N+k, jamais vus par le générateur ; (d) chasse aux contre-exemples
  (recherche locale ou évolution, point 4) ; (e) seuls les survivants partent en preuve.
- Livrable : `CONJECTURES.md`, avec pour chaque énoncé ses données, son domaine testé, les
  tentatives de réfutation et un score « surprise × plausibilité ».

### 2. Lean dans la boucle d'attaque, pas en fin de chaîne
*Sources : AlphaProof Nexus (l'agent basique suffit), OEIS Open (outils minimaux), AxProverBase
(le raffinement itératif domine).*
- Modifier `certus` et `lean-bridge` : dès qu'un lemme est énoncé, écrire son `Challenge.lean`
  (relu par un humain) puis boucler « Claude propose → `lake build` → message d'erreur → Claude
  corrige ». Utiliser **Aristotle (MCP)** et l'**API gratuite Leanstral 1.5** comme sous-prouveurs
  pour les `sorry` isolés.
- Ajouter à `lean-bridge` : le comparateur obligatoire (Comparator ou Palomar), un second noyau
  (nanoda), l'**audit humain de chaque définition** (Hales) et l'alerte « résolu trop facilement =
  soupçon de mauvaise formalisation » (OEIS Open).

### 3. Relecture sceptique *croisée* : autre famille de modèles et contexte vierge
*Sources : ARIS (relecteur d'une autre famille), Price/Barreto (instance fraîche), Aletheia
(vérificateur et réviseur), réfutation fausse sur SeqFan.*
- Dans la skill de relecture : (a) un sous-agent **sans le contexte de génération** reçoit seulement
  l'énoncé et la preuve ; (b) si possible un second modèle (Codex CLI ou Gemini CLI appelé en Bash)
  ; (c) un audit « **affirmation → preuve** » à la ARIS : chaque phrase du texte final pointe vers
  un fichier de preuve, un certificat ou une citation, sinon elle est supprimée.
- Coût : quelques appels. Gain : c'est la principale défense contre le « *plausible unsupported
  success* ».

### 4. Outil d'évolution de programmes (OpenEvolve ou ShinkaEvolve) pour l'exploration et les contre-exemples
- Ajouter `tools/evolve/` avec un gabarit d'évaluateur et une config ShinkaEvolve (rejet des
  mutations redondantes, efficace en échantillons). Usage dans `computational-attack` et
  `conjecture-forge` : constructions extrémales, contre-exemples à des lemmes, et surtout
  **programmes générateurs** qui donnent une famille infinie, donc un énoncé.
- Règle : tout record est revérifié en arithmétique exacte (piège de la tolérance de 10⁻⁷).

### 5. `novelty-check` adapté à l'ère des labos
*Sources : Feng et al. (8 sur 13 déjà connus, plagiat inconscient), Barreto n° 333, catalogue
openai/math.*
- Ajouter : (a) une question au modèle, **en contexte vierge** : « quel est le théorème publié le
  plus proche, et ta preuve ressemble-t-elle à une preuve connue ? » (contre le plagiat inconscient) ;
  (b) chercher dans le catalogue **openai/math** (`overview.pdf`, `CONTENTS.md`, 380 familles), dans
  les résultats **alphaproof-nexus-results**, le site de résultats OEIS Open, les solutions de
  FrontierMath Erdős, anonymath.ai et le wiki des contributions IA aux problèmes d'Erdős ;
  (c) en amont, dans `problem-scout`, **écarter ou dé-prioriser les problèmes déjà présents dans
  formal-conjectures, OEIS Open ou FrontierMath**, car les labos les ratissent systématiquement.
- Remplacer « MathRSI » par des références vérifiées `[À VÉRIFIER : ce nom]`.

### 6. `claim-card` : étiquettes par affirmation, niveaux d'autonomie et de nouveauté, journal des échecs
*Sources : SAIR (proved / Lean-verified / computed / cited / heuristic / conjectured), Aletheia
(niveaux d'autonomie et de nouveauté, cartes d'interaction), AI co-mathematician (hypothèses
échouées conservées), Tao (taux d'échec publiés).*
- Ajouter au gabarit `CLAIM.md` : une étiquette SAIR par affirmation ; un champ « autonomie IA »
  (de « humain avec outil » à « IA autonome ») ; un champ « nouveauté » (nouveau, redécouverte,
  déjà connu) ; un fichier `FAILED.md` des approches abandonnées avec leur raison, réinjecté dans
  chaque nouvelle tentative de preuve.

### 7. Skill `variation` / graphe d'évolution des théorèmes (générer des énoncés par analogie)
*Source : TEG ; transferts de technique 1196 → 1217 et distances unités → somme-produit.*
- À partir d'un article-graine (ou d'un résultat que Certus vient d'obtenir) : remonter et
  descendre les citations (OpenAlex ou Semantic Scholar, déjà dans novelty-check), extraire les
  théorèmes, classer les types d'évolution, puis proposer des variantes. Chaque variante passe par
  `conjecture-forge` (tests numériques), puis par `novelty-check`.
- Après chaque succès, la question systématique : « quels autres problèmes ouverts cet argument
  résout-il ? ». C'est ainsi qu'un seul résultat a donné une famille de résultats en 2026.

### 8. Étape finale « explication motivée » (contre la math slop)
*Sources : Cohn, Tao (15/12/2026), déclaration des médaillés Fields.*
- Avant publication, produire : la stratégie en une page, les bifurcations et chemins non pris
  (tirés de `FAILED.md`), et pourquoi l'étape difficile marche. Cela rend le résultat publiable et
  lisible par un rapporteur, ce que Certus vise déjà.

### À ne pas prioriser (coût élevé ou gain faible pour un individu)
- TTT-Discover et l'entraînement de prouveurs : GPU ou API payante, utiles seulement pour battre un
  record numérique précis.
- Faire tourner DeepSeek-Prover-V2 (671 milliards de paramètres) en local : l'API Leanstral ou
  Aristotle couvre ce besoin.
- Gros corpus bibliographique local : OEIS Open montre que 476 000 articles arXiv n'aident pas la
  preuve. La recherche d'antériorité, elle, reste indispensable, mais ciblée.
- Orchestration multi-agents très élaborée : selon OEIS Open et AlphaProof Nexus, les boucles
  sophistiquées apportent peu face à « modèle fort + vérificateur + budget ». Mieux vaut investir
  dans la vérification et le choix des énoncés.

---

## Annexe : affirmations à vérifier avant de les citer
- Résultats Claude Fable (Jacobienne en dimension 3, juillet 2026 ; Riemann et GRH ; VP≠VNP ; ETH) :
  sources surtout secondaires ou validation en cours. Seul le dépôt anthropics/formal-math est
  primaire, et il ne dit rien de la méthode.
- Sphère en dimension 24 par Gauss : affirmations de l'entreprise et de la presse ; article
  académique à identifier.
- Le noyau « Con-Leche », le code de PatternBoost, le dépôt de ShinkaEvolve, Kimina-Prover : non
  relus.
- « MathRSI » : introuvable.
