# Guide d'annotation : type d'événement

**Projet :** projet-nlp-souss — Module 3 (type d'événement)
**Version :** 1.1 — 23/12/2026

---

## 1. Principe

Ce guide ne concerne que les articles **pertinents** (voir
[guide_annotation.md](guide_annotation.md)). Chaque article reçoit **une seule
catégorie**, celle de son **sujet principal**.

Le sujet principal est ce dont parle le titre et le premier paragraphe :
*qu'est-ce qui s'est passé, ou de quoi l'article informe-t-il ?* Une cause ou
une conséquence citée en passant ne compte pas.

> **Question de contrôle :** *dans quelle rubrique du dashboard un lecteur
> chercherait-il cet article ?*

---

## 2. Catégories

| Catégorie | Le sujet principal est… | Exemples |
|---|---|---|
| `meteo_inondations` | un épisode météo : pluies, neige, vent, froid, canicule, alertes, inondations, relevés de pluie | alerte orange neige et pluies ; inondation à Safi ; où il a plu le plus en 24 h |
| `secheresse_ressources` | l'état de la ressource en eau : sécheresse, déficit de pluie de la saison, stress hydrique, niveau des barrages, nappes, demande en eau | taux de remplissage des barrages ; déficit des nappes ; les sécheresses graves pourraient se multiplier |
| `infrastructures_eau` | un ouvrage ou un réseau d'eau : construction ou surélévation de barrages, dessalement, transferts d'eau, eau potable, assainissement, réutilisation des eaux usées | station de dessalement ; réservoir d'eau potable ; grands chantiers de barrages en 2027 |
| `production_agricole` | ce qui se passe dans les champs et les élevages : campagne agricole, semis, récoltes, rendements, filières, cheptel, maladies et ravageurs, techniques, irrigation à la parcelle | campagne céréalière ; reconstitution du cheptel ; fiche technique de la fraise |
| `marches_prix` | les prix et les échanges de produits agricoles : prix au marché de gros ou au détail, exportations, importations, accords commerciaux sur ces produits | prix de l'oignon au marché de gros ; exportations d'agrumes ; quotas de tomates au Royaume-Uni |
| `politiques_aides` | un **cadre général** qui dépasse un seul thème : lois, stratégies, budgets globaux, gouvernance, tarification de l'eau, aides et assurances pour l'ensemble des agriculteurs, organisation de la recherche, coopération sans ouvrage précis | programme Génération Green ; loi sur l'eau ; 10 milliards de DH contre la sécheresse ; hub de recherche sur les sols |
| `autre` | dans le thème, mais aucune catégorie ne convient | (à noter dans la justification, pour faire évoluer les catégories) |

---

## 3. Règles pour les cas à cheval sur deux catégories

**Règle A — Le sujet, pas les causes.**
On classe selon ce que l'article rapporte, pas selon les causes citées.
Prix des légumes en hausse « à cause de la sécheresse » = `marches_prix`.
Récolte d'olives en baisse « à cause du manque de pluie » =
`production_agricole`.

**Règle B — Météo ou ressources.**
Un **épisode** (quelques heures ou quelques jours : pluie, neige, alerte,
inondation, relevés de pluie) = `meteo_inondations`.
Un **état** qui dure (sécheresse, cumul de la saison, barrages, nappes,
projections climatiques) = `secheresse_ressources`.
Le remplissage des barrages après des pluies = `secheresse_ressources` (on
parle du stock d'eau).

**Règle C — Ressources ou infrastructures.**
L'article parle du **niveau** ou de l'**état** de l'eau =
`secheresse_ressources`. Il parle d'un **ouvrage** (construction, mise en
service, avancement, financement, sécurité, entreprise qui le construit ou
l'exploite) = `infrastructures_eau`.

**Règle D — Production ou marchés.**
Ce qui est produit (surfaces, rendements, état de la campagne, nombre de
têtes) = `production_agricole`.
Ce qui est vendu ou acheté (prix, volumes exportés ou importés, contingents)
= `marches_prix`.
Cheptel et Aïd Al-Adha : nombre de têtes, reconstitution, santé des troupeaux
= `production_agricole` ; prix des moutons ou importations d'ovins =
`marches_prix`.

**Règle E — Politique générale ou mesure sur un thème (modifiée en 1.1).**
`politiques_aides` est réservé aux **cadres généraux** : loi, stratégie,
budget global, gouvernance, réforme, aide à tous les agriculteurs.
Une mesure qui vise **un seul thème** va dans ce thème, même si c'est une
décision publique :
- aide au cheptel, mesures pour réussir la campagne, culture encadrée ou
  interdite = `production_agricole` ;
- programme de barrages ou de dessalement = `infrastructures_eau` ;
- suspension d'exportations, droits de douane, aide à l'importation =
  `marches_prix` ;
- plan contre les inondations = `meteo_inondations`.

**Règle F — Recherche.**
Résultats d'un essai ou d'une étude utiles à l'agriculteur (variété, date de
semis, irrigation, maladie) = `production_agricole`.
Étude sur l'eau ou le climat = `secheresse_ressources` (ou
`meteo_inondations`).
Organisation de la recherche (création d'un institut, d'un hub, partenariat
scientifique) = `politiques_aides`. Un colloque se classe selon son thème s'il
n'en a qu'un (pénurie d'eau = `secheresse_ressources`), sinon
`politiques_aides`.

**Règle G — Entreprises.**
On classe selon l'activité décrite : dessalement ou eau potable =
`infrastructures_eau` ; semences, intrants, production = `production_agricole` ;
exportations = `marches_prix`.

**Règle H — Accords et coopération.**
Accord commercial sur des produits agricoles (droits de douane, quotas) =
`marches_prix`. Financement d'un **ouvrage précis** (prêt pour une station, un
barrage, un réseau) = `infrastructures_eau`. Coopération technique, financière
ou scientifique **sans ouvrage précis** = `politiques_aides`.

**Règle K — La sécheresse vue des champs ou vue de la ressource (nouvelle en 1.1).**
Effets sur la campagne, les récoltes, les troupeaux ou les agriculteurs =
`production_agricole`. Cumul de pluie, barrages, nappes, stress hydrique,
projections = `secheresse_ressources`.

**Règle I — Article à plusieurs sujets.**
Si l'article a été jugé pertinent pour **un paragraphe entier** au milieu
d'autres sujets (règle « principalement » du guide de pertinence), on classe
selon ce paragraphe.
Si deux sujets du thème ont le même poids, on prend celui du titre ; sinon,
le premier traité.

**Règle J — Doute persistant.**
On choisit la catégorie la plus proche et on écrit le doute dans la
justification (« hésitation : marches_prix »). `autre` est réservé aux
articles qu'aucune catégorie ne décrit.

---

## 4. Format d'enregistrement

Champ `type_evenement` de l'article dans MongoDB :

```
type_evenement: {
    categorie: "meteo_inondations" | "secheresse_ressources" | "infrastructures_eau"
               | "production_agricole" | "marches_prix" | "politiques_aides" | "autre",
    justification: texte court (une phrase ; « hésitation : … » si besoin),
    annotateur: "claude_code" ou "humain",
    date: date de l'annotation,
    version_guide: "1.1"
}
```

---

## 5. Historique des versions

| Version | Date | Changement |
|---|---|---|
| 1.0 | 22/12/2026 | Première version : 7 catégories, règles A à J |
| 1.1 | 23/12/2026 | `politiques_aides` réduit aux cadres généraux (règle E) ; contradiction C / H levée ; règle K (sécheresse vue des champs ou de la ressource) ; colloques selon leur thème (règle F). Les 50 articles de l'essai ont été relus avec cette version |
