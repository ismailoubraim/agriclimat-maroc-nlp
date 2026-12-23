# Guide d'annotation : entités et faits chiffrés

**Projet :** projet-nlp-souss — Modules 4 (entités) et 5 (faits)
**Version :** 1.1 — 23/12/2026 (ajout de la partie 5 : faits fiables ; les parties 1 à 4 ne changent pas)

On annote un **extrait** de l'article : le titre et les 3 500 premiers
caractères de `texte_propre`. Les modèles sont évalués sur le même extrait.
L'annotation se fait **par article** : chaque nom est noté une seule fois, même
s'il est cité dix fois (c'est ainsi que le dashboard compte les entités).

---

## 1. Entités

| Type | Ce qu'on note | Ce qu'on ne note pas |
|---|---|---|
| `LIEU` | nom propre géographique : pays, région, province, ville, commune, oued, bassin, plaine | « Maroc » et « Royaume » (présents presque partout, sans information) ; adjectifs (« marocain ») ; un lieu à l'intérieur d'un nom d'organisme (« université de Kénitra ») |
| `BARRAGE` | nom propre d'un barrage, sans le mot « barrage » : Al Wahda, Aoulouz | les barrages sans nom (« les barrages nationaux ») |
| `ORGANISME` | institution, ministère, office, entreprise, association, université, organisation internationale | mots génériques (« le gouvernement », « le ministère » seul) ; médias ; programmes et stratégies (Génération Green) ; personnes |
| `CULTURE` | plante cultivée ou animal d'élevage, familles comprises : blé, céréales, agrumes, ovins, cheptel | produits transformés (lait, viande, farine), sauf s'ils nomment la culture (« huile d'olive » = olive) ; animaux sauvages ; pêche |

**Règles**
1. **Un nom, une forme.** On note la forme de référence : ONEE pour « Office
   national de l'électricité et de l'eau potable », ovins pour « moutons »,
   olive pour « olivier ». Les variantes comptent comme la même entité.
2. **Ministères** : on garde le premier domaine (« ministère de l'Agriculture »,
   « ministère de l'Équipement et de l'Eau »).
3. **Barrage ou lieu** : le même nom peut être les deux (oued et barrage). On
   le note `BARRAGE` quand le texte parle de l'ouvrage.
4. **Régions composées** : « Souss-Massa », « Fès-Meknès » = un seul lieu.

## 2. Région Souss-Massa (`region_souss`)

**Oui** si l'article parle, au moins dans un passage (une phrase entière ou un
chiffre), d'un lieu de la région Souss-Massa : préfectures et provinces
d'Agadir Ida-Outanane, Inezgane-Aït Melloul, Chtouka-Aït Baha, Taroudant,
Tiznit et Tata, leurs communes, leurs barrages, le bassin du Souss-Massa.
**Non** si le lieu n'est cité que dans un nom d'organisme ou une énumération
sans information propre (ex. la liste des provinces d'une alerte météo est une
information propre : **oui** ; « un salon tenu à Agadir » sans rapport avec la
région : **non**).

## 3. Faits chiffrés

Un fait = un **chiffre** de l'un des sept indicateurs, avec ce qu'il mesure.

| Indicateur | Unités | Exemple |
|---|---|---|
| `taux_remplissage` | % | barrages remplis à 27,5 % |
| `volume_eau` | m3 (m3/an, m3/jour) | retenues de 4 425,9 Mm³ ; apports ; capacité d'une station ou d'un barrage |
| `pluie` | mm | cumul de 207 mm |
| `surface` | ha | 47 350 ha irrigués |
| `production` | tonnes, quintaux, têtes | 55,1 millions de quintaux ; stocks d'oignons ; cheptel de 6 millions de têtes |
| `prix` | DH (par kg, litre, m³…) | oignon à 7,50 DH/kg |
| `montant` | DH, EUR, USD, GBP | investissement, budget, aide, prêt, valeur d'échanges |

**Format** : `sujet, indicateur, valeur, unite, date, lieu, phrase_source`.
- `sujet` : ce qui est mesuré (barrages nationaux, barrage Fask, oignon…).
- `valeur` : nombre complet, multiplicateur appliqué (4,2 milliards → 4 200 000 000).
- `date` : la date du fait **telle qu'elle est écrite dans la phrase** ; vide si
  elle n'y est pas. La date de publication est gardée à part.
- `lieu` : le lieu du fait s'il est dans la phrase, sinon vide.
- Une fourchette (« entre 5 et 7,50 DH ») donne deux faits.

**On ne note pas** : les évolutions (« +24 % », « en hausse de 3 points »), les
parts, les débits, la neige et le vent, les taux d'avancement d'un chantier, les
volumes exportés, importés ou distribués, les contingents, les marges et les
salaires, les rendements à l'hectare, les ressources en eau par habitant, les
doses et densités d'un essai agronomique.

## 4. Jeux

60 articles pertinents tirés au hasard (graine 42), un seul par événement : 20
pour les réglages, 40 pour le test. Les articles qui citent Souss-Massa sont
rares ; un quart de chaque jeu est donc tiré parmi eux, sinon `region_souss` ne
pourrait pas être mesuré. Les annotations sont enregistrées dans le champ
`annotation_ner` : `{jeu, entites, region_souss, faits, annotateur, date,
version_guide}`.

## 5. Faits « fiables » (version 1.1)

Seuls ces faits peuvent être affichés dans le dashboard. Règle écrite **avant**
l'annotation du nouveau test.

Un fait fiable est le **taux de remplissage** (%) ou le **volume d'eau stocké**
(m3) d'**un barrage nommé**, quand le barrage et la valeur sont dans la **même
proposition** (y compris « X (63 %) » ou « 54 millions de m³ au barrage de X »).

- `sujet` : le nom du barrage. « X et Y sont remplis à 100 % » donne deux faits.
- `lieu` : le bassin du barrage dans `config/dictionnaires.yaml`, jamais un lieu
  du texte ; vide si le barrage n'y est pas.
- `date` : seulement si elle est dans la phrase et désigne clairement le moment
  de la mesure ; sinon vide.
- « environ », « près de », « plus de » : on garde le nombre.
- « passé de 40 % à 62 % » : seulement 62 %, la valeur la plus récente.

**Exclus** : gains, pertes et variations ; apports d'eau ; capacité totale d'un
barrage ; dotation par habitant ; valeur de comparaison (« contre 41 % l'an
dernier », la même date une autre année) ; total national, d'un bassin ou d'un
groupe de barrages ; prévision ou objectif ; valeur dont le barrage n'est nommé
que dans une autre phrase.

**Jeux** : `annotation_faits` = `{jeu: "reglage" | "test", faits_fiables, …}`.
Le nouveau test compte au plus 40 articles jamais utilisés pour les faits, tirés
au hasard (graine 42), un seul par événement, dont le texte nomme un barrage.
Les 60 articles déjà annotés (partie 4) deviennent le jeu de réglage. Le texte
entier est annoté.

**Mesure**, une seule fois sur le test : un fait est juste si barrage,
indicateur, valeur, date et lieu sont tous justes (date vide si l'annotation est
vide). C'est cette précision, la plus sévère, qui est comparée au seuil de 0,80.
