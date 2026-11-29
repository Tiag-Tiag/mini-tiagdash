# Mini TiagDash : carte électronique (PCB) v1.0

Carte de **36 × 34 mm**, 2 couches, version **avec bandeau LED**. Tout est dessus : 12 V, CAN, écran, LED, bouton. La **ESP32-C3 SuperMini se soude directement** sur la carte, à plat, USB-C au bord gauche. Le firmware actuel marche tel quel, les broches sont les mêmes.

## Ce qu'il y a sur la carte

| Bloc | Composants | Rôle |
|---|---|---|
| Entrée 12 V | F1 PTC 0,5 A (16 V mini), D1 SS34, D2 SMAJ18A, C1-C3 | Fusible réarmable. La diode D1 protège contre l'inversion de polarité : rien ne grille si on se trompe de fil. La TVS D2 absorbe les surtensions de la voiture (load dump). |
| 5 V, 2 A | U2 AP63205 (buck 3,8-32 V), L1 4,7 µH, C4-C6 | Alimente le bandeau LED et la SuperMini. D3 évite de renvoyer le 5 V de l'USB dans le régulateur quand on programme en voiture. |
| CAN | U3 SN65HVD230, C8, U5 PESD1CAN (protection ESD), R5 120 Ω + pont SJ1 | 500 kbit/s, écoute seule. La terminaison 120 Ω n'est active que si on soude le pont **SJ1**. Normalement inutile : le bus du rusEFI ou du MaxxECU est déjà terminé. |
| Écran | J2, R1/R2 4,7 kΩ | I2C : SDA = GPIO 4, SCL = GPIO 5, alimenté en 3,3 V |
| Bandeau LED | U4 74AHCT1G125, R4 330 Ω, J3 | Le signal 3,3 V de la C3 est remonté à 5 V : les WS2812 sont fiables même avec un câble long. GPIO 10. |
| Bouton | J4, R3 1 kΩ | GPIO 3 vers GND (pull-up interne) |

Le plan de masse est sur les 2 faces, relié par des vias. Il n'y a pas de cuivre sous l'antenne de la SuperMini.

## Connecteurs (JST-PH 2 mm, verticaux)

| | Broche 1 | 2 | 3 | 4 |
|---|---|---|---|---|
| **J1** voiture | +12 V | GND | CAN-L | CAN-H |
| **J2** écran OLED | GND | 3V3 | SCL | SDA |
| **J3** bandeau LED | 5 V | DIN | GND | |
| **J4** bouton | BTN | GND | | |

La broche 1 a une pastille carrée. Le brochage complet est aussi imprimé au dos de la carte.

> Ton écran a 4 broches dans l'ordre « GND VCC SCL SDA » ou « VCC GND SCL SDA » selon le modèle. Vérifie avant de sertir le câble J2.

## Fixation dans un boîtier imprimé

- **3 trous Ø 2,2 mm pour vis M2 auto-taraudeuses** (M2 × 6), dans des colonnes Ø 5 mm percées à Ø 1,6 mm. Les trous sont à 2,2 mm des bords, en bas à gauche, en bas à droite et en haut à droite. Le 4e coin est occupé par la SuperMini.
- Aucun cuivre autour des vis, la tête peut appuyer directement sur la carte.
- Laisse 3 mm sous la carte pour les pattes traversantes, coupées à ras.
- Hauteur au-dessus de la carte : 4,5 mm pour la SuperMini avec l'USB-C, 6 mm pour les connecteurs JST avec leur fiche (environ 9 mm câble branché).
- **Pièce de test : `test_pcb.stl`** (environ 5 min d'impression). Elle reprend la plaque, les 3 colonnes, le rebord autour de la carte et la fenêtre USB-C. Imprime-la et visse la carte dessus avant de dessiner le boîtier.

## Avant de commander : 2 minutes de vérification

1. Imprime **`out/Mini_TiagDash_gabarit_1-1.pdf` à 100 %**. La règle doit faire 50 mm.
2. Pose ta SuperMini sur le dessin, composants vers toi et USB-C à gauche. Les trous doivent tomber sur les pastilles. Les inscriptions (5V G 3V3 4 3 2 1 0 en haut, 5 6 7 8 9 10 20 21 en bas, corrigé le 28/11 d'après ta carte) doivent correspondre à ta carte. Selon le fabricant, la SuperMini peut avoir les rangées inversées : dans ce cas ne commande pas, je retourne l'empreinte en 1 ligne.

## Commander chez JLCPCB

- **PCB** : envoyer `out/Mini_TiagDash_GERBER_JLCPCB.zip`, 2 couches, 1,6 mm, toutes les autres options par défaut.
- **Montage des composants (PCBA)** : `out/Mini_TiagDash_BOM_JLCPCB.csv` + `out/Mini_TiagDash_CPL_JLCPCB.csv`.
  - Vérifie l'orientation de chaque pièce dans l'aperçu 3D de JLC. Les diodes, U2, U3, U4 et U5 surtout : les rotations varient selon leurs bibliothèques.
  - Les connecteurs JST sont des composants traversants : soit JLC les pose (option THT), soit tu les soudes toi-même.
  - La SuperMini n'est pas dans la BOM, tu la soudes toi-même.
- **Codes LCSC à compléter** : la BOM indique la référence fabricant de chaque pièce. J'ai vérifié les codes présents. Ceux-ci sont vides et à chercher dans le sélecteur de pièces JLC :
  - SMAJ18A (SMA) ;
  - JST B4B-PH-K-S (×2) ;
  - SWPA4030S4R7MT (ou toute self blindée 4×4 mm, 4,7 µH, 1,5 A ou plus) ;
  - PESD1CAN (SOT-23) ;
  - fusible PTC 1206 0,5 A **16 V minimum**. Le C70074 ne tient que 13,2 V, à éviter en voiture.

## Ouvrir et modifier la carte

- **EasyEDA Pro** : déjà importé dans ton espace perso, projet **« Mini TiagDash PCB v1.1 »**. Le DRC d'EasyEDA donne 0 erreur sur 141 contrôles.
  - Règle modifiée : *viaSize*, diamètre intérieur mini 0,3 mm. JLCPCB fabrique 0,3 mm de série, alors que la règle par défaut d'EasyEDA exige 0,5 mm.
  - Le projet « Mini TiagDash PCB » (sans v1.1) est la première importation, qui avait 2 vias superposées. Tu peux le supprimer.
  - Pour réimporter : Importer KiCad → `out/Mini_TiagDash_KiCad.zip`, décocher « Associate footprint automatically », puis Maj+B pour reconstruire les plans.
- **KiCad 6 ou plus** : ouvrir le même fichier.
- **Ou regénérer tout** : `python gen_pcb.py`. Le script place, route, vérifie (DRC) et écrit tous les fichiers de `out/`. Les positions des composants sont dans la liste `PARTS` en haut du script.

## Fichiers

- `gen_pcb.py` : générateur. Placement, routage, plans de masse, DRC, Gerber, perçage, BOM, CPL, KiCad et aperçus.
- `out/` :
  - Gerbers et perçages, zip JLC compris ;
  - BOM et CPL ;
  - `.kicad_pcb` ;
  - aperçus `_dessus` / `_dessous` en SVG et PNG ;
  - gabarit 1:1.
- `test_pcb.scad` / `test_pcb.stl` : pièce de test pour les fixations du boîtier.

**Contrôles faits par le script** :
- isolement 0,2 mm partout, 0,3 mm pour les plans ;
- 0,4 mm au bord de la carte ;
- pas de cuivre sous l'antenne ni sous les têtes de vis ;
- chaque équipotentielle est d'un seul tenant ;
- pas de composant sous la SuperMini, pas de corps qui se touchent.

Résultat : **0 erreur**.

**Pas encore fait** : aucune carte fabriquée ni testée, et pas de vérification dans un logiciel de CAO tiers.
