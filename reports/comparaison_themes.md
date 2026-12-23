# Comparaison des thèmes : LDA et BERTopic (module 6)

Généré par `scripts/comparer_themes.py` le 23/12/2026, sur 371 articles pertinents.

Nombre de thèmes de LDA (cohérence, graine 42) : 6 thèmes 0.212, 8 thèmes 0.213, 10 thèmes 0.207, 12 thèmes 0.195. Retenu : **8**.

Réglages de BERTopic (graine 42) : groupes de 8 au moins, eom : 2 thèmes, cohérence 0.313, groupes de 8 au moins, leaf : 17 thèmes, cohérence 0.255, groupes de 12 au moins, eom : 2 thèmes, cohérence 0.313, groupes de 12 au moins, leaf : 14 thèmes, cohérence 0.287.
Retenu (meilleure cohérence, au moins 5 thèmes) : **groupes de 12, leaf**.

| méthode | thèmes (3 graines) | cohérence NPMI (3 graines) | stabilité (Jaccard) | articles sans thème |
|---|---|---|---:|---|
| LDA | 8 / 8 / 8 | 0.213 / 0.159 / 0.202 | 0.39 | 0 |
| BERTopic | 14 / 11 / 14 | 0.287 / 0.289 / 0.288 | 0.68 | 81 / 86 / 78 |

## Thèmes de LDA (graine 42)

**0** (91 articles) : projet, développement, secteur, agricole, climatique, agriculture, gestion, ressource, changement, face

- Eau potable et assainissement à Casablanca-Settat : un schéma directeur régional pour 2045
- Seyni Nafo : “L'initiative Triple A va lancer sa feuille de route 2036”
- Casablanca : Intempéries, inondations, dégâts et dysfonctionnements, y-a-t-il un pilote da
- Inondations à Casablanca : Les responsables se lancent la balle

**1** (42 articles) : campagne, production, agricole, marché, tonne, produit, exportation, tomate, prix, culture

- Maroc-Royaume-Uni: un nouvel élan pour les exportations marocaines de fruits et légumes
- Campagne agricole 2020/2021 : Mise en place du programme d'assolement
- Perspectives prometteuses pour la campagne agricole en cours malgré un climat rebelle et l
- Le Maroc et le Royaume-Uni s'accordent sur de nouveaux avantages douaniers agricoles

**2** (74 articles) : barrage, taux, remplissage, bassin, province, atteindre, niveau, région, contre, retenue

- Record: les barrages dépassent 50% de taux de remplissage
- Les récentes pluies renforcent les réserves des barrages, Sebou en tête
- Fès-Meknès : les récentes pluies ont bien rempli les barrages
- Barrages : Le taux de remplissage national atteint 38 % fin 2025

**3** (28 articles) : décembre, pluie, novembre, culture, octobre, campagne, sol, semis, hiver, fruit

- El Niño 2026-2027 : quel risque pour la campagne au Maroc ?
- Dossier pratique : tailler le pommier en hiver sans perdre la récolte
- L'azote manque dans neuf vergers de Valencia du Gharb sur dix
- L'Europe boude l'avocat Hass marocain, le kilo tombe à 15 DH

**4** (23 articles) : sécheresse, agriculteur, climatique, agricole, pays, agriculture, précipitation, éleveur, rapport, prix

- Climat: le Maroc confronté à la sécheresse des sols la plus sévère d'Afrique
- Sondage: classement des préoccupations des agriculteurs marocains
- Pour l'enseignant chercheur Sraïri, il faut repenser l'agriculture marocaine
- Retour de l'inflation : l'effet de la sécheresse ?

**5** (46 articles) : prix, gouvernement, viande, cheptel, importation, marché, tête, ovin, variété, production

- Aïd Al-Adha 2027 : la décision revient au Roi, rappelle le gouvernement
- Aïd Al-Adha : la décision finale revient au Roi, rappelle Samir Belfkih
- Aïd Al-Adha: «Toutes les options sont ouvertes pour combler le déficit», assure le porte-p
- Aïd al-Adha : la décision finale revient à Sa Majesté le Roi

**6** (44 articles) : dessalement, projet, potable, station, mer, hydrique, production, région, coût, valeur

- Dessalement de l'eau de mer: le Maroc dispose d'un énorme potentiel vert à coût compétitif
- Le dessalement d'eau de mer, projet révolutionnaire en marche
- Les nappes phréatiques surexploitées malgré les décisions de l'Intérieur
- La SRM Casablanca-Settat renforce la sécurisation de l'alimentation en eau potable de la z

**7** (23 articles) : agricole, agriculture, agriculteur, programme, région, régional, quintal, rural, génération, cadre

- Entrepreneuriat agricole : le déploiement de “Génération Green” va bon train
- Fès-Meknès : Génération Green prévoit la création de 600 coopératives
- Béni Mellal-Khénifra: Quelque 693.825 quintaux d'orge subventionnée distribuée aux éleveur
- Cannabis légal : Pharma 50, nouvelle société du patron de Somacan

## Thèmes de BERTopic (graine 42)

**0** (40 articles) : barrage, taux, remplissage, bassin, mm³, eau, retenue, atteindre, niveau, province

- Les principaux barrages nationaux affichent un taux de remplissage de 44,4%
- Taux de remplissage des barrages : amélioration salutaire
- Souss-massa: le taux de remplissage des barrages s'élève à 13.5%
- Sebou : le taux de remplissage des barrages du bassin atteint 62%

**1** (39 articles) : sécheresse, climatique, culture, pays, pluie, eau, campagne, rapport, agricole, agriculture

- Campagne agricole: Le déficit pluviométrique au Maroc atteint 104% comparé à la norme
- Sécheresse au Maroc: Le plan de lutte expliqué, à quoi va-t-il servir?
- Baisse de la production de pastèques : la sécheresse pèse sur les récoltes
- Le cumul pluviométrique évolue positivement de 22% par rapport à la campagne précédente

**2** (32 articles) : campagne, agricole, production, culture, agriculteur, céréale, semence, automne, précipitation, pluie

- Campagne agricole 2020-2021: où en est-on après les pluies ?
- Agriculture : la campagne agricole bien lancée
- La campagne agricole 2021-2022 sur une bonne lancée !
- Campagne agricole 2020/2021 : les précipitations rendent optimistes

**3** (29 articles) : eau, dessalement, projet, potable, hydrique, ressource, station, mer, mdh, coût

- Stress hydrique : Les programmes du Maroc pourront-ils sauver la mise ?
- Stress hydrique : comment éviter l'irréparable ?
- Pénurie d'eau : le Maroc mise sur le dessalement de l'eau de mer
- Eau potable: un manque d'eau quasi-inédit dans les grandes villes

**4** (25 articles) : tonne, britannique, espagnol, marché, exportation, uni, valeur, tomate, douane, droit

- Maroc-Royaume-Uni: un nouvel élan pour les exportations marocaines de fruits et légumes
- Fruits et légumes: le Maroc, premier fournisseur de l'Espagne, mais…
- Agrumes marocains : Plus de 95.000t exportées vers l'UE en cinq mois
- Fruits et légumes: le Maroc premier fournisseur de l'Espagne en valeur

**5** (17 articles) : barrage, remplissage, taux, bassin, eau, atteindre, réserve, hydrique, enregistrer, capacité

- Des barrages marocains atteignent un taux de remplissage de 100% grâce aux récentes précip
- Le taux de remplissage des barrages nationaux atteint 51,2%
- Record: les barrages dépassent 50% de taux de remplissage
- Les récentes pluies renforcent les réserves des barrages, Sebou en tête

**6** (16 articles) : province, dgm, rafale, neige, vent, boulemane, midelt, fort, chute, taza

- Neige et rafales de vent attendues dimanche dans plusieurs provinces du Maroc
- Pluies ou averses localement fortes et chutes de neige jeudi et vendredi dans certaines pr
- Chutes de neige et fortes rafales de vent, dimanche, dans certaines provinces du Royaume
- Fortes pluies et chutes de neige attendues dans plusieurs provinces jeudi et vendredi

**7** (15 articles) : roi, tête, aïd, adha, cheptel, gouvernement, majesté, ovin, conseil, sacrifice

- Aïd Al-Adha : la décision finale revient au Roi, rappelle Samir Belfkih
- Aïd Al-Adha 2027 : la décision revient au Roi, rappelle le gouvernement
- Aïd al-Adha : la décision finale revient à Sa Majesté le Roi
- Annulation de l'Aïd al-Adha : Belfkih écarte toute anticipation et détaille les mesures po

**8** (14 articles) : éleveur, quintal, orge, élevage, cheptel, viande, animal, aide, subventionner, prix

- Essaouira: Les éleveurs bénéficieront de 60.000 quintaux d'orge subventionnée
- Reconstitution du cheptel national : les aides financières déployées à un rythme inédit
- Reconstitution du cheptel: 12,8 milliards de dirhams d'aides directes aux éleveurs
- Fès-Meknès préserve son cheptel

**9** (13 articles) : agricole, programme, agriculture, région, génération, jeune, agriculteur, green, rural, régional

- Banque mondiale : 250 millions $ pour la Génération Green
- La Chambre d'agriculture de la région de Drâa-Tafilalet va former 900 agriculteurs sur la 
- Fès-Meknès : Génération Green prévoit la création de 600 coopératives
- Génération Green 2020-2030 : l'heure du bilan à mi-parcours

**10** (13 articles) : prix, gouvernement, cheffe, marché, produit, exportation, producteur, agricole, mesure, fatima

- Pouvoir d'achat: El Mansouri admet les limites du modèle agricole
- Agriculture : Fatima Ezzahra El Mansouri pointe les limites des politiques agricoles
- Grand oral de Fatima Ezzahra El Mansouri: «Les intermédiaires captent 45% du prix final, c
- Hausse des prix : le gouvernement dresse le bilan de ses mesures d'urgence et annonce de n

**11** (13 articles) : casablanca, ville, eau, assainissement, pluvial, réseau, projet, potable, lydec, inondation

- Perturbations temporaires de l'approvisionnement en eau potable: la SRM Casablanca-Settat 
- Inondations à Casablanca: le DG de la Lydec s'explique
- Inondations : Lydec muscle le système de protection de Casablanca
- Station de dessalement de Casablanca: les significations d'une inauguration princière

**12** (12 articles) : eau, potable, dessalement, mer, irrigation, projet, chtouka, station, ressource, cadre

- Dessalement d'eau de mer: comment l'alimentation du Grand Agadir sera assurée
- Laâyoune : nouvelle station de dessalement d'eau de mer achevée par l'ONEE
- Station de dessalement de Chtouka : l'irrigation effective en septembre
- Le projet de dessalement d'eau de mer à El Jadida et Safi apportera de grandes solutions à

**13** (12 articles) : agricole, agriculture, secteur, développement, africain, forêt, forestier, système, vision, stratégie

- Campagne agricole : 4,2 milliards de dirhams alloués au secteur agricole pour 2023
- Agriculture: Syngenta renforce sa recherche et ses solutions adaptées au Maroc
- Changement climatique : le SIAM en quête de systèmes agricoles résilients
- Santé des sols: le Royaume fédère la recherche agronomique nord-africaine
