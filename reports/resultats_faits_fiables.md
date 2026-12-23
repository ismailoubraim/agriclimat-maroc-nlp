# Faits fiables : taux de remplissage et volume d'un barrage nommé (module 5)

Généré par `scripts/evaluer_faits_fiables.py` le 23/12/2026. Règles : `src/extraction/faits_fiables.py` ; définition : `docs/guide_entites_faits.md`, partie 5.

| jeu | articles | faits annotés | faits trouvés | précision | rappel | F1 | précision sans la date |
|---|---:|---:|---:|---:|---:|---:|---:|
| reglage | 60 | 59 | 52 | 1.00 | 0.88 | 0.94 | 1.00 |
| test | 40 | 159 | 121 | 0.99 | 0.75 | 0.86 | 0.99 |

Seuil d'affichage : précision de 0.80 sur le test. Décision : **les chiffres sont affichés**.

## Écarts (reglage)

| écart | barrage | valeur | date | phrase |
|---|---|---:|---|---|
| manqué | Idriss 1er | 84 % |  | |
| manqué | Sidi Mohammed Ben Abdellah | 8.998e+08 m3 |  | |
| manqué | Oued Za | 100 % |  | |
| manqué | Sidi Driss | 97 % |  | |
| manqué | Ibn Battouta | 21.5 % |  | |
| manqué | Abdelkrim Khattabi | 49.9 % |  | |
| manqué | Bin El Ouidane | 38.6 % |  | |

## Écarts (test)

| écart | barrage | valeur | date | phrase |
|---|---|---:|---|---|
| manqué | Sfisef | 100 % |  | |
| manqué | Rkiza | 100 % |  | |
| manqué | Al Wahda | 2.6e+09 m3 |  | |
| manqué | El Kansera | 50 % |  | |
| manqué | Yacoub El Mansour | 36.2 % | 20 février | |
| manqué | Yacoub El Mansour | 2.511e+07 m3 | 20 février | |
| manqué | Sidi Mohammed Ben Slimane El Jazouli | 69.3 % |  | |
| manqué | Sidi Mohammed Ben Slimane El Jazouli | 1.07e+07 m3 |  | |
| manqué | Moulay Abderrahmane | 52.7 % | 2023 | |
| manqué | Moulay Abderrahmane | 3.39e+07 m3 | 2023 | |
| faux | M'dez | 7e+08 m3 |  | Cette capacité sera renforcée par le barrage M'dez en cours de construction, d'une retenue de 700 Mm3, dont le but principal est le transfert de l'eau vers la plaine de Saiss afin de contribuer à la sauvegarde des ressources en eau souterraine de la plaine sur |
| manqué | Idriss 1er | 26.9 % |  | |
| manqué | Al Wahda | 55.1 % |  | |
| manqué | Oued El Makhazine | 77 % |  | |
| manqué | Oued Za | 95 % |  | |
| manqué | Oued Za | 2.15e+08 m3 |  | |
| manqué | Rkiza | 100 % |  | |
| manqué | Machraâ Safsaf | 100 % |  | |
| manqué | Al Manaa | 69.7 % |  | |
| manqué | Daourat | 92.1 % |  | |
| manqué | Ibn Battouta | 31.9 % |  | |
| manqué | Ibn Battouta | 9.3e+06 m3 |  | |
| manqué | Abdelkrim Khattabi | 7.4e+06 m3 |  | |
| manqué | Joumoua | 14.6 % |  | |
| manqué | Joumoua | 800000 m3 |  | |
| manqué | Ibn Battouta | 30.7 % |  | |
| manqué | Ibn Battouta | 8.9e+06 m3 |  | |
| manqué | Joumoua | 8.8 % |  | |
| manqué | Joumoua | 500000 m3 |  | |
| manqué | Ibn Battouta | 40.79 % |  | |
| manqué | Ibn Battouta | 1.188e+07 m3 |  | |
| manqué | Charif Al Idrissi | 9.881e+07 m3 |  | |
| manqué | Al Wahda | 1.94e+09 m3 |  | |
| manqué | Al Massira | 1 % |  | |
| manqué | Al Massira | 3e+07 m3 |  | |
| manqué | Dar Khrofa | 16 % |  | |
| manqué | Dar Khrofa | 7.93e+07 m3 |  | |
| manqué | Charif Al Idrissi | 1.2165e+08 m3 |  | |
| manqué | Charif Al Idrissi | 100 % |  | |
| manqué | Al Massira | 41.53 % |  | |

## Faits justes par article (test)

| article | justes / trouvés |
|---|---:|
| Maroc : Stress hydrique et sécheresse ou le duo infernal pour les agriculteurs | 1 / 1 |
| Retenues d'eau: Un taux de remplissage des barrages de 74% au niveau du Bassin h | 2 / 2 |
| Taux de remplissage des barrages : amélioration salutaire | 2 / 2 |
| Accès à l'eau potable et irrigation : l'ABH de Sebou ne chôme pas | 0 / 1 |
| Le taux de remplissage des barrages nationaux atteint 44,8% | 4 / 4 |
| Réserves en eau: des barrages retrouvent des couleurs, d'autres affichent toujou | 1 / 1 |
| Maroc : Les précipitations renflouent les barrages et améliorent les indicateurs | 2 / 2 |
| Le barrage Allal El Fassi frôle le plein avec un taux de remplissage de 98% | 1 / 1 |
| Région TTA: Taux de remplissage des barrages atteint à 52, 38% | 19 / 19 |
| Région TTA: Le taux de remplissage des barrages dépasse 41% | 20 / 20 |
| Région TTA : les retenues des barrages dépassent 876 millions m3 | 23 / 23 |
| Retenues des barrages: Taux de remplissage à 39,7%, contre 49% en 2019 | 15 / 15 |
| Le taux de remplissage des barrages nationaux atteint 50% | 6 / 6 |
| Région TTA: les retenues des barrages dépassent 1 milliard de m3 | 23 / 23 |
| Doukkala : la betterave avance sur puits, le périmètre irrigué à 12 % | 1 / 1 |
