# Résultats du module 5 : faits chiffrés

Généré par `scripts/evaluer_faits.py` le 23/12/2026. Règles : `src/extraction/faits.py` ; guide : `docs/guide_entites_faits.md`.

## Jeu « reglage » (20 articles, 92 faits annotés)

| mesure | précision | rappel | F1 |
|---|---:|---:|---:|
| noyau (indicateur, valeur, unité) | 0.94 | 0.92 | 0.93 |
| fait complet | 0.79 | 0.77 | 0.78 |

Champs justes parmi les noyaux trouvés : sujet 0.91, date 0.92, lieu 0.98.

| indicateur (noyau) | annotés | précision | rappel | F1 |
|---|---:|---:|---:|---:|
| montant | 12 | 0.86 | 1.00 | 0.92 |
| pluie | 5 | 1.00 | 0.80 | 0.89 |
| prix | 7 | 1.00 | 0.57 | 0.73 |
| production | 7 | 0.86 | 0.86 | 0.86 |
| surface | 1 | 1.00 | 1.00 | 1.00 |
| taux_remplissage | 43 | 0.95 | 0.95 | 0.95 |
| volume_eau | 17 | 1.00 | 1.00 | 1.00 |

## Jeu « test » (40 articles, 165 faits annotés)

| mesure | précision | rappel | F1 |
|---|---:|---:|---:|
| noyau (indicateur, valeur, unité) | 0.89 | 0.81 | 0.85 |
| fait complet | 0.38 | 0.35 | 0.36 |

Champs justes parmi les noyaux trouvés : sujet 0.60, date 0.89, lieu 0.92.

| indicateur (noyau) | annotés | précision | rappel | F1 |
|---|---:|---:|---:|---:|
| montant | 33 | 0.91 | 0.94 | 0.93 |
| pluie | 6 | 1.00 | 1.00 | 1.00 |
| prix | 7 | 0.71 | 0.71 | 0.71 |
| production | 12 | 0.89 | 0.67 | 0.76 |
| surface | 16 | 1.00 | 1.00 | 1.00 |
| taux_remplissage | 64 | 0.98 | 0.69 | 0.81 |
| volume_eau | 27 | 0.73 | 0.89 | 0.80 |

### Écarts (test)

| écart | sujet | indicateur | valeur | unité | date | lieu | note |
|---|---|---|---:|---|---|---|---|
| champ faux | pluie | pluie | 30 | mm |  |  | date attendu « décembre » |
| champ faux | pluie | pluie | 50 | mm |  |  | date attendu « décembre » |
| champ faux | exportations | montant | 3.6e+07 | GBP | 2025 |  | sujet attendu « lait en poudre » |
| champ faux | exportations | montant | 4.9e+09 | GBP | fin juin 2026 |  | sujet attendu « échanges » |
| manqué | ovins | production | 2.7e+07 | têtes |  |  |  |
| manqué | camelins | production | 200000 | têtes |  |  |  |
| champ faux | Fonds Hassan II | montant | 3e+09 | DH |  |  | sujet attendu « premier axe » |
| champ faux | bétail | montant | 2.1e+09 | DH |  |  | sujet attendu « orge » |
| champ faux | budget | montant | 3e+08 | DH |  |  | sujet attendu « vaccination » |
| champ faux | budget | montant | 2.55e+08 | DH |  |  | sujet attendu « petite et moyenne hydraulique » |
| champ faux | superficie | surface | 10000 | ha |  |  | sujet attendu « parcours » |
| champ faux | budget | montant | 2.24e+08 | DH |  |  | sujet attendu « cheptel » |
| champ faux | superficie | surface | 55000 | ha |  |  | sujet attendu « vergers » |
| champ faux | budget | montant | 1.21e+08 | DH |  |  | sujet attendu « irrigation » |
| champ faux | superficie | surface | 1e+06 | ha |  |  | sujet attendu « assurance » |
| champ faux | budget | montant | 6e+09 | DH |  |  | sujet attendu « troisième axe » |
| en trop | barrages | taux_remplissage | 21.4 | % |  |  | L'activité économique du bassin est marquée par la prédominance de secteurs tels que l'agriculture, avec environ 21,4% de la surface agricole utile totale du pays, ainsi que l'industrie. |
| en trop | barrages | volume_eau | 1067 | m3/an | 2030 | Sebou | La dotation en eau par habitant dans le bassin du Sebou est de 1067 m3 /an, et va diminuer à 735 m3 /an à l'horizon de 2030. |
| champ faux | barrages | taux_remplissage | 69 | % | début du mois d'avril |  | date attendu « fin du mois mai » |
| champ faux | barrages | volume_eau | 4.2e+08 | m3 |  | Sebou | lieu attendu « » |
| champ faux | barrages | volume_eau | 3.85e+09 | m3 |  | Fès-Meknès | lieu attendu « Sebou » |
| champ faux |  | surface | 1.8e+06 | ha |  |  | sujet attendu « activités agricoles » |
| champ faux |  | surface | 357000 | ha |  |  | sujet attendu « surface irriguée » |
| manqué | barrages | taux_remplissage | 34 | % |  |  |  |
| manqué | barrages | taux_remplissage | 6 | % |  |  |  |
| manqué | barrages | taux_remplissage | 7 | % |  |  |  |
| champ faux |  | montant | 1e+10 | DH |  |  | sujet attendu « effets de la sécheresse » |
| en trop | projet | production | 200000 | tonnes |  |  | Pour le Maroc, qui compte désormais plus de 244 projets aquacoles actifs, représentant une capacité de production cible avoisinant 90.000 tonnes par an, ces conclusions trouvent un écho particulier au |
| champ faux |  | production | 200000 | tonnes |  |  | sujet attendu « aquaculture » |
| champ faux |  | production | 1.42e+08 | tonnes | 2024 |  | sujet attendu « aquaculture » |
| champ faux | projet | production | 90000 | tonnes |  |  | sujet attendu « aquaculture » |
| champ faux |  | montant | 4.1e+07 | DH | 2027 |  | sujet attendu « aquaculture » ; date attendu « » |
| champ faux |  | montant | 5e+08 | DH | 2027 |  | sujet attendu « aquaculture » |
| champ faux | superficie | surface | 5.8e+06 | ha |  |  | sujet attendu « cultures d'automne » |
| champ faux | investissement | montant | 2.5e+08 | DH |  | Béni Mellal-Khénifra | sujet attendu « marché de gros » |
| champ faux | superficie | surface | 15 | ha |  | Béni Mellal-Khénifra | sujet attendu « marché de gros » |
| champ faux | barrages | taux_remplissage | 51.2 | % |  |  | date attendu « 04 mai » |
| champ faux | barrages | taux_remplissage | 63.5 | % |  |  | sujet attendu « Al Wahda » |
| champ faux | barrages | taux_remplissage | 85.6 | % |  |  | sujet attendu « Idriss 1er » |
| champ faux | barrages | volume_eau | 9.665e+08 | m3 |  |  | sujet attendu « Idriss 1er » |
| champ faux | barrages | taux_remplissage | 93.5 | % |  |  | sujet attendu « Oued El Makhazine » |
| manqué | brebis | montant | 400 | DH |  |  |  |
| manqué | ovines | montant | 300 | DH | avril 2026 |  |  |
| champ faux | cheptel | montant | 1.28e+10 | DH |  |  | sujet attendu « aides aux éleveurs » |
| champ faux | bétail | montant | 150 | DH |  |  | sujet attendu « ovins » |
| champ faux | bétail | montant | 75 | DH |  |  | sujet attendu « ovins » |
| champ faux | ovins | montant | 100 | DH |  |  | sujet attendu « caprins » |
| champ faux | ovins | montant | 50 | DH |  |  | sujet attendu « caprins » |
| champ faux | caprins | montant | 400 | DH |  |  | sujet attendu « bovins » |
| champ faux | caprins | montant | 150 | DH |  |  | sujet attendu « bovins » |
| champ faux | ovins | montant | 300 | DH |  |  | sujet attendu « chèvre » |
| champ faux | aide | montant | 100 | DH | début du mois de novembre 2025 |  | sujet attendu « femelle » |
| champ faux | ovins | montant | 200 | DH | 1er avril 2026 |  | sujet attendu « caprines » |
| manqué | dessalement | volume_eau | 1.95e+08 | m3/an |  |  |  |
| manqué | dessalement | volume_eau | 2.15e+08 | m3/an |  |  |  |
| en trop | station de dessalement | volume_eau | 4.1e+08 | m3 |  |  | L'Exécutif valide un projet de dessalement de 410 millions de m³ |
| en trop | barrages | volume_eau | 1.95e+08 | m3 |  |  | Sa capacité de production est fixée à 195 millions de mètres cubes d'eau dessalée par an. |
| en trop | barrages | volume_eau | 2.15e+08 | m3 |  |  | Elle disposera d'une capacité annuelle de 215 millions de mètres cubes. |
| en trop | barrages | volume_eau | 4.1e+08 | m3 |  |  | À elles deux, les futures structures devraient donc produire 410 millions de mètres cubes d'eau dessalée chaque année, un volume appelé à renforcer significativement l'offre hydrique dans plusieurs ré |
| champ faux | barrages | taux_remplissage | 13.5 | % |  | Souss-Massa | date attendu « 21 mars au 1er avril 2024 » |
| champ faux | barrages | volume_eau | 4e+06 | m3 |  | Tiznit | lieu attendu « » |
| champ faux | pluie | pluie | 73 | mm |  | Toubkal | lieu attendu « Sidi Abdellah » |
| manqué | envasement des barrages | volume_eau | 5e+07 | m3/an |  |  |  |
| en trop | envasement | volume_eau | 5e+07 | m3 |  |  | Baraka : L'envasement des barrages entraîne une perte de 50 millions de m³ d'eau/an |
| en trop | barrages | volume_eau | 5e+07 | m3 |  |  | Il a également affirmé que ce phénomène entraîne une perte significative d'environ 50 millions de mètres cubes d'eau par an dans les installations du pays. |
| champ faux |  | prix | 70 | DH/m3 |  |  | sujet attendu « élimination des sédiments » |
| manqué | barrages | taux_remplissage | 31.22 | % |  |  |  |
| manqué | barrages | taux_remplissage | 46.25 | % |  | Souss-Massa |  |
| manqué | barrages | taux_remplissage | 53.01 | % |  | Souss-Massa |  |
| manqué | barrages | taux_remplissage | 39.89 | % | 21 novembre | Drâa-Oued Noun |  |
| manqué | barrages | taux_remplissage | 59.74 | % |  | Oum Er-Rbia |  |
| en trop | barrages | volume_eau | 4.885e+07 | m3 |  | Souss-Massa | Le Souss-Massa est passé de 46,25 % à 53,01 % en quinze jours, avec 48,85 millions de m³ supplémentaires : à lui seul, il fait presque tout le gain national. |
| champ faux | barrages | taux_remplissage | 66.16 | % | 5 novembre |  | date attendu « le 20 » |
| champ faux | barrages | taux_remplissage | 66.14 | % | 5 novembre |  | date attendu « le 21 » |
| manqué | Al Wahda | taux_remplissage | 41 | % | 14 novembre 2022 |  |  |
| manqué | Al Wahda | taux_remplissage | 59.7 | % | 14 novembre 2022 |  |  |
| en trop | barrages | volume_eau | 2560 | m3 |  |  | Les ressources hydriques renouvelables disponibles au Maroc ont fortement diminué en six décennies depuis les années soixante, passant de 2 560 m3 à environ 620 m3 par personne par an nous plongeant a |
| champ faux | Al Wahda | volume_eau | 2.6e+09 | m3 | 1979 |  | sujet attendu « Al Massira » ; date attendu « » |
| champ faux | barrages | volume_eau | 3.5528e+09 | m3 |  |  | sujet attendu « Al Wahda » |
| champ faux | barrages | volume_eau | 2.4e+10 | m3 |  |  | sujet attendu « réserve » |
| champ faux |  | montant | 5e+09 | DH |  |  | sujet attendu « produits agricoles transformés » |
| champ faux | station de dessalement | volume_eau | 548000 | m3/jour | 2027 |  | date attendu « » |
| champ faux | station de dessalement | volume_eau | 2e+08 | m3/an | 2027 |  | date attendu « » |
| champ faux | station de dessalement | volume_eau | 822000 | m3/jour | 2027 |  | date attendu « » |
| champ faux | station de dessalement | volume_eau | 3e+08 | m3/an | 2027 |  | date attendu « » |
| champ faux | Imi El Kheng | taux_remplissage | 58.57 | % | 30 novembre 2020 | Taroudant | lieu attendu « » |
| champ faux | Aoulouz | taux_remplissage | 20.19 | % | 30 novembre 2020 | Taroudant | lieu attendu « » |
| champ faux | Mokhtar Soussi | taux_remplissage | 8.43 | % | 30 novembre 2020 | Taroudant | lieu attendu « » |
| champ faux | Dkhila | taux_remplissage | 0.22 | % | 30 novembre 2020 | Taroudant | lieu attendu « » |
| champ faux | Moulay Abdellah | taux_remplissage | 14 | % |  |  | sujet attendu « Youssef Ibn Tachfine » |
| champ faux | pluie | pluie | 118 | mm | 1er septembre |  | date attendu « fin du mois de novembre » |
| champ faux | blé dur | surface | 63500 | ha |  |  | sujet attendu « blé tendre » |
| champ faux | blé tendre | surface | 1500 | ha |  |  | sujet attendu « légumineuses » |
| manqué | Ibn Battouta | taux_remplissage | 21.5 | % |  |  |  |
| manqué | Ibn Battouta | taux_remplissage | 77.7 | % |  |  |  |
| manqué | Abdelkrim Khattabi | taux_remplissage | 49.9 | % |  |  |  |
| manqué | Abdelkrim Khattabi | taux_remplissage | 76 | % | 2019 |  |  |
| manqué | Aoulouz | taux_remplissage | 63.5 | % |  |  |  |
| manqué | Aoulouz | taux_remplissage | 91.3 | % |  |  |  |
| manqué | Bin El Ouidane | taux_remplissage | 38.6 | % |  |  |  |
| manqué | Bin El Ouidane | taux_remplissage | 73.5 | % |  |  |  |
| manqué | Mokhtar Soussi | taux_remplissage | 46.6 | % |  |  |  |
| manqué | Mokhtar Soussi | taux_remplissage | 100 | % | 2019 |  |  |
| champ faux | barrages | taux_remplissage | 86.4 | % | 2019 |  | sujet attendu « Tanger-Méditerranée » |
| champ faux | Hassan 1er | taux_remplissage | 30.45 | % |  |  | sujet attendu « Hassan II » |
| champ faux | barrages | taux_remplissage | 71 | % | 2019 |  | sujet attendu « Hassan II » |
| champ faux | Moulay Youssef | taux_remplissage | 19.8 | % | 2019 |  | date attendu « » |
| champ faux |  | montant | 3.8e+09 | DH |  |  | sujet attendu « indemnisation des agriculteurs » |
| champ faux |  | surface | 800 | ha |  |  | sujet attendu « zone de prospection » |
| champ faux | financement | montant | 8.8e+08 | DH |  |  | sujet attendu « ARMA » |
| manqué | olive | prix | 3 | DH/kg |  |  |  |
| manqué | oignon | production | 215561 | tonnes |  |  |  |
| manqué | oignon | production | 23277 | tonnes |  |  |  |
| manqué | stockage traditionnel | prix | 0.5 | DH/kg |  | El Hajeb |  |
| en trop |  | montant | 300 | DH |  |  | Selon les professionnels, la rémunération journalière d'un ouvrier agricole peut désormais atteindre 300 dirhams dans certaines exploitations, une charge difficilement compressible qui pèse lourdement |
| en trop | olive | montant | 3 | DH |  |  | Un agriculteur de la région cite l'exemple de l'olive, dont le kilo coûte 3 dirhams, la moitié de ce montant correspondant à la cueillette. |
| en trop | olive | montant | 0.5 | DH |  |  | Selon les producteurs d'El Hajeb, elle atteindrait 1,70 dirham le kilo, contre 0,50 dirham pour le stockage traditionnel, soit un écart de 1,20 dirham qui alourdit encore la facture. |
| champ faux |  | prix | 1.7 | DH/kg |  | El Hajeb | sujet attendu « conservation frigorifique » |
| champ faux | investissement | montant | 2e+07 | DH |  |  | sujet attendu « usine de Somacan » |
| en trop | bovins | prix | 17.3 | DH/kg |  |  | Sur le bovin brésilien, une quinzaine d'importateurs prélèveraient environ 17,3 DH/kg et quelque 5 500 points de vente se partageraient 13,1 DH/kg. |
| en trop | bovins | prix | 13.1 | DH/kg |  |  | Sur le bovin brésilien, une quinzaine d'importateurs prélèveraient environ 17,3 DH/kg et quelque 5 500 points de vente se partageraient 13,1 DH/kg. |
| champ faux | viande | prix | 100.4 | DH/kg |  | Tanger | lieu attendu « » |
| champ faux | viande | prix | 107.5 | DH/kg |  | Tanger | lieu attendu « » |
| champ faux | viande | prix | 130 | DH/kg |  | Tanger | lieu attendu « » |
