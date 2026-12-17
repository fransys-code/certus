# Comment fonctionne Certus

Cinq schémas : le déroulé, qui fait quoi, comment une affirmation devient « vérifiée », le chemin
Lean et l'organisation du dépôt. Version anglaise : [architecture.md](architecture.md).

## 1. Déroulé

Toutes les étapes s'enchaînent dans l'ordre ; une étape n'est sautée que si sa condition d'arrêt
se déclenche, et le saut est noté. On ne sollicite l'utilisateur que pour ses décisions (choix du
problème, contacts, publication, commits).

```mermaid
flowchart TD
    S1["1. problem-scout<br/>CANDIDATES.md"] --> S2{"2. novelty-check, upstream<br/>NOVELTY.md"}
    S2 -- "résolu, revendiqué, encombré" --> S1
    S2 -- libre --> S3["3. conjecture-forge + variation<br/>petits cas, motif, chasse aux contre-exemples<br/>CONJECTURES.md"]
    S3 -- "énoncé tué (noté)" --> S1
    S3 --> S4["4. proof-attack<br/>PLAN.md, recherche des lemmes (4b),<br/>puis angles en parallèle<br/>angle-*.md"]
    S4 -- "lemme d'obstruction" --> S1
    S4 --> S5{"5. skeptical-review<br/>nouveau sceptique sans contexte<br/>review-*.md"}
    S5 -- "lacune ou erreur" --> S4
    S5 -- "zéro lacune" --> S6["6. claim-card : assemblage<br/>THEOREM.md, CLAIM.md, FAILED.md"]
    S6 --> S6b["6b. proof-compress (obligatoire)<br/>PROOF-SHORT.md, relu à nouveau"]
    S6b --> S7["7. certifier les parties finies<br/>sat-certificate, exact-certificate, lean-bridge"]
    S7 --> S8{"8. novelty-check, final<br/>énoncé et idée de preuve"}
    S8 -- "connu ou concurrent" --> STOP(["arrêt et compte rendu"])
    S8 -- "rien trouvé" --> S9["9. rédaction<br/>statut par affirmation"]
    S9 --> U(["l'utilisateur décide : contacts, publication"])
```

## 2. Qui fait quoi

Plan, preuve et vérification sont faits par des agents différents. Un relecteur ne relit jamais son
propre travail et ne voit jamais la conversation qui l'a produit : il ne reçoit que des chemins de
fichiers.

```mermaid
sequenceDiagram
    autonumber
    participant O as Orchestrateur (conversation principale)
    participant P as planner
    participant A as prover-angle (un par angle)
    participant K as skeptic (nouveau à chaque tour)
    participant N as prior-art-checker
    O->>N: candidats (lots de 3-4)
    N-->>O: NOVELTY-lot.md (ne contacte personne)
    O->>P: conjecture, data, FAILED.md, NOVELTY.md
    P-->>O: PLAN.md (cibles, ce qui compte comme preuve, pièges, angles)
    par angles en parallèle, chacun son worktree
        O->>A: PLAN.md + angle A
        O->>A: PLAN.md + angle B
    end
    A-->>O: angle-*.md avec GAP / TO CHECK explicites
    O->>K: chemins de fichiers seulement
    K-->>O: review-*.md (verdict par étape, recalcul propre, réparations)
    alt lacune trouvée
        O->>A: renvoie la lacune
    else zero gap
        O->>O: assemble, compresse, certifie
    end
```

## 3. D'une affirmation à une affirmation vérifiée

Chaque ligne de `CLAIM.md` a un statut. Un statut qui repose sur un outil (calculé, certifié, Lean)
porte un bloc `certus-check` : une commande que `verify_claims.py` rejoue.

```mermaid
flowchart LR
    C["ligne de CLAIM.md<br/>statut + bloc certus-check"] --> V["tools/verify/verify_claims.py"]
    V -->|lance la commande| R{"code 0 et<br/>sortie attendue ?"}
    R -- oui --> L[".certus/claims.lock<br/>empreintes des entrées"]
    R -- non --> F["FAIL : code de sortie non nul"]
    L --> E{"entrées modifiées<br/>depuis ?"}
    E -- oui --> ST["STALE : à rejouer"]
    E -- non --> OK["OK"]
```

Les hooks maintiennent cela pendant la session :

```mermaid
flowchart TD
    SS(["SessionStart"]) --> H1["check_prereqs.sh<br/>une ligne si un outil manque"]
    ED(["Edit ou Write"]) --> H2{"protect_frozen.py<br/>fichier gelé ou dans .certus/ ?"}
    H2 -- oui --> D["refus : énoncé gelé ou état de confiance"]
    H2 -- non --> GO["modification acceptée"]
    SP(["Stop"]) --> H3{"stop_verify.py<br/>CLAIM.md marqué certus<br/>avec un statut non étayé ou STALE ?"}
    H3 -- oui, première fois --> B["bloque une fois : étayer ou corriger le statut"]
    H3 -- non --> END["fin du tour"]
```

Le hook Stop lance `verify_claims.py --no-run` : il n'exécute jamais rien qui vienne de la fiche.
`CERTUS_SKIP_VERIFY=1` le désactive.

## 4. Chemin Lean

```mermaid
flowchart LR
    ST["énoncé papier"] --> CH["Challenge.lean<br/>énoncé, sans preuve"]
    CH --> FA{"fidelity-auditor<br/>voit l'énoncé,<br/>jamais la preuve"}
    FA -- UNFAITHFUL --> CH
    FA -- FAITHFUL --> FR["un humain valide,<br/>lean_check.py freeze"]
    FR --> SO["Solution.lean<br/>preuve"]
    SO --> LC{"lean_check.py check<br/>compile ; ni sorry, ni axiome en plus,<br/>ni native_decide ; empreinte de l'énoncé inchangée"}
    LC -- échoue --> SO
    LC -- passe --> LF["statut : Lean (faithful)"]
```

« Lean (compiles) » et « Lean (faithful) » sont deux statuts distincts : le second exige le rapport de
fidélité lié à l'empreinte de l'énoncé gelé.

## 5. Organisation du dépôt

```mermaid
flowchart LR
    R["certus/"] --> SK["skills/<br/>certus (point d'entrée) et 13 autres"]
    R --> AG["agents/<br/>planner, prover-angle, skeptic,<br/>prior-art-checker, fidelity-auditor"]
    R --> HK["hooks/<br/>SessionStart, PreToolUse, Stop"]
    R --> TV["tools/verify/<br/>verify_claims, lean_check, drat_check"]
    R --> TS["tools/search/<br/>known_results, zbmath, oeis, mathoverflow"]
    R --> TT["tools/tests/"]
    R --> EV["evals/<br/>novelty, review, certificates,<br/>triggers, offline"]
    R --> TP["templates/<br/>CLAIM.md, FAILED.md"]
    R --> EX["examples/"]
    R --> PL[".claude-plugin/ and .mcp.json"]
```

Une session de recherche vit **hors** du plugin, dans son propre dossier : `CANDIDATES.md`,
`NOVELTY-*.md`, `CONJECTURES.md`, `PLAN.md`, `angle-*.md`, `review-*.md`, `THEOREM.md`,
`PROOF-SHORT.md`, `CLAIM.md`, `FAILED.md`, `scripts/`.
