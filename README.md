# Mini TiagDash

Petit tableau de bord CAN pour **rusEFI (uaEFI)** et **MaxxECU**, construit autour d'une **ESP32-C3 SuperMini** : écran OLED 1,5", shift light à LED, launch control depuis le bouton, réglages par WiFi.

> **Statut : prototype fonctionnel.** Testé sur l'établi et en simulation, pas encore testé en voiture.

> 🇬🇧 **Version anglaise :** [mini-tiagdash_EN](https://github.com/Tiag-Tiag/mini-tiagdash_EN)

| Façade 1DIN (à la place du poste radio) | Boîtier écran couché | Boîtier écran debout |
|:---:|:---:|:---:|
| ![Façade 1DIN](images/1din_rendu.png) | ![Écran couché](images/couche_rendu.png) | ![Écran debout](images/debout_rendu.png) |
| 2 × 8 LED, bouton tactile caché, se clipse dans le trou 1DIN | Ultra compact, 8 LED au-dessus de l'écran | 8 LED derrière un diffuseur |

---

## Fonctionnalités

- 🖥️ **Écran OLED 1,5" 128 × 128** : plusieurs pages (régime, températures, AFR, pressions…), rotation de 90°.
- 🚨 **Alarmes** par signal, avec seuil haut et bas : le bandeau clignote en bas de l'écran et les LED passent au rouge.
- 💡 **Shift light** de 8 ou 16 LED. À 16 LED, par défaut : 3 vertes, 3 jaunes et 2 rouges par bandeau, avec un fondu sur la LED en cours.
- 🏁 **Launch control « WATATA »** armé depuis le bouton du dash, par le CAN, sans fil supplémentaire.
- 🌙 **Mode nuit** : écran et LED moins lumineux (appui long).
- 📶 **Réglages par WiFi** depuis le téléphone : pages, signaux, alarmes, luminosité, bandeau LED et calculateur.
- 🚌 **CAN 500 kbit/s** avec profils rusEFI et MaxxECU. Les signaux se définissent comme dans un DBC (bit de départ, longueur, Intel ou Motorola).
- 🎮 **Jeu caché** « Tiag Shift », à l'arrêt seulement.
- 🖨️ **Boîtiers imprimables** : façade 1DIN, boîtier compact et boîtier avec diffuseur.

## Aperçu

![Simulateur du dash](images/dash_simulateur.png)

Le simulateur reprend le même code d'affichage que le firmware. Il se trouve dans `firmware/mini_tiagdash/simulateur.html`, à ouvrir dans un navigateur.

## Matériel

| Pièce | Détail | Où acheter |
|---|---|---|
| Microcontrôleur | ESP32-C3 SuperMini (USB-C, broches non soudées) | [Amazon, lot de 2](https://www.amazon.fr/dp/B0HP3QZZBG) |
| Écran | OLED SH1107 1,5" 128 × 128, version **I²C 4 broches** (VCC, GND, SCL, SDA) | |
| Transceiver CAN | SN65HVD230 / VP230 (3,3 V), petit module 16,1 × 14,5 mm | [Amazon, lot de 5](https://www.amazon.fr/dp/B0CPJ6HW9K) |
| Bandeau LED | Barre de 8 LED WS2812B (1 barre, ou 2 chaînées pour la façade 1DIN) | [Amazon, lot de 6](https://www.amazon.fr/dp/B0GYV9BNZS) |
| Bouton | Capteur tactile **TTP223** (façade 1DIN), **ou** bouton-poussoir 2 fils | [Amazon TTP223, lot de 5](https://www.amazon.fr/dp/B0HPGLF5WS) |
| Alimentation | Convertisseur **Mini 560 version 5 V** (12 V → 5 V) | [Amazon, lot de 6](https://www.amazon.fr/dp/B0H982LHPP) |
| Divers | Résistance 330 Ω sur la ligne de données des LED, fusible 1 A sur le +12 V | |

## Branchements

```
                    +--------------------------+
   +12V APC --fus 1A--> buck 12V->5V --+5V-->| 5V                        |
   GND voiture ------------------------GND-->| G                         |
                                             |     ESP32-C3 SuperMini    |
   OLED  VCC <------------------------------ | 3V3                       |
   OLED  GND <------------------------------ | G                         |
   OLED  SDA <------------------------------ | GPIO 4                    |
   OLED  SCL <------------------------------ | GPIO 5                    |
                                             |                           |
   SN65HVD230  3V3/GND <-------------------- | 3V3 / G                   |
   SN65HVD230  CTX <------------------------ | GPIO 1                    |
   SN65HVD230  CRX ------------------------> | GPIO 0                    |
   SN65HVD230  CANH/CANL <---> bus CAN du calculateur                    |
                                             |                           |
   Bouton -------------------------- GPIO 3  et  G                       |
   LED WS2812  DIN <---- 330 ohms ---------- | GPIO 10                   |
   LED WS2812  5V / GND <-- sortie du buck 5V / GND                      |
                    +--------------------------+
```

| Élément | Broche de l'élément | Broche de la SuperMini |
|---|---|---|
| Alimentation | sortie 5 V du buck / GND | **5V** / **G** |
| Écran OLED | VCC / GND / SDA / SCL | **3V3** / **G** / **GPIO 4** / **GPIO 5** |
| SN65HVD230 | 3V3 / GND | **3V3** / **G** |
| SN65HVD230 | **CTX** / **CRX** | **GPIO 1** / **GPIO 0** |
| SN65HVD230 | CANH / CANL | bus CAN du calculateur |
| Bouton-poussoir | une patte / l'autre | **GPIO 3** / **G** (pull-up interne) |
| Bouton tactile TTP223 | VCC / GND / I/O | **3V3** / **G** / **GPIO 3**, pont A soudé, pont B ouvert |
| Bandeau LED | 5V / GND | sortie 5 V du buck / GND |
| Bandeau LED | DIN | **GPIO 10**, à travers 330 Ω |
| 2 bandeaux (façade 1DIN) | DOUT du gauche | DIN du droit |

**À savoir :**
- Ne rien brancher sur **GPIO 2, 8 et 9** : ce sont des broches de démarrage de l'ESP32-C3.
- Alimente les LED par le 5 V du buck, **pas** par la broche 3V3 de la SuperMini.
- Ne pas inverser **CTX** et **CRX** : le bus passe alors en « BUS OFF ».
- L'ordre des broches de l'écran change selon les modèles (« GND VCC SCL SDA » ou « VCC GND SCL SDA ») : suis la sérigraphie de ta carte.

### Côté voiture

| Fil du dash | Où le brancher |
|---|---|
| +12 V | +12 V **après contact**, avec un **fusible de 1 A** |
| GND | masse franche, idéalement celle du calculateur |
| CAN H / CAN L | CAN H / CAN L du calculateur (MaxxECU : **gris** = CAN H, **rose** = CAN L) |

- Torsade **CAN H et CAN L** entre eux.
- **Terminaison** : 120 Ω à chaque bout du bus. Beaucoup de modules SN65HVD230 en ont une soudée : enlève-la si ton bus est déjà terminé aux deux bouts. À l'ohmmètre, moteur coupé, entre CAN H et CAN L, tu dois lire **≈ 60 Ω**.

## Arborescence

```
firmware/mini_tiagdash/      programme Arduino : ouvrir mini_tiagdash.ino
  web/                       sources de la page web (build.ps1 génère config_page.h)
  jeu.cpp / jeu.h            jeu « Tiag Shift »
  simulateur.html            simulateur du dash dans le navigateur
rusefi/
  launch_dash.lua            script Lua pour la uaEFI (launch control)
boitiers/
  1din/                      façade 1DIN à clipser à la place du poste radio
  ecran_couche/              boîtier compact, écran couché
  ecran_debout/              boîtier avec diffuseur, écran debout
docs/
  Mini_TiagDash_Guide_utilisateur.pdf
images/                      images de ce README
```

## Installation

### Prérequis
- **Arduino IDE** (1.8.x ou 2.x) et un câble USB-C.
- Core **« esp32 » by Espressif**, version **3.x**.
- Bibliothèques **U8g2** (olikraus), **ArduinoJson** (Benoit Blanchon, v7) et **Adafruit NeoPixel** (Adafruit).

### Téléverser le programme
1. Ouvrir `firmware/mini_tiagdash/mini_tiagdash.ino`. Le dossier doit garder le nom `mini_tiagdash`.
2. Menu **Outils** :

   | Réglage | Valeur |
   |---|---|
   | Carte | **ESP32C3 Dev Module** |
   | USB CDC On Boot | **Enabled** |
   | Partition Scheme | **Huge APP (3MB No OTA/1MB SPIFFS)** |

3. Brancher la SuperMini en USB-C et téléverser. La toute première compilation prend plusieurs minutes, c'est normal.

## Première utilisation

1. Fais **5 clics rapides** sur le bouton : l'écran affiche le réseau **`Mini-TiagDash`** et son mot de passe.
2. Connecte ton téléphone à ce réseau, puis ouvre **http://192.168.4.1**.
3. Règle les pages, les signaux CAN, les alarmes, la luminosité, le bandeau LED et le calculateur.
4. Clique sur **Enregistrer et couper le WiFi**.

> **Change le mot de passe WiFi** (`tiagdash` par défaut) dès la première utilisation : ce dépôt est public.

## Contrôles du bouton

| Action | Effet |
|---|---|
| 1 clic | Page suivante |
| Appui long | Mode nuit |
| 3 clics rapides | Écran tourné de 90° (mémorisé) |
| 5 clics rapides | WiFi de réglage ON / OFF |
| 7 clics rapides (à l'arrêt) | Jeu « Tiag Shift ». Appui long pour revenir au dash. |
| **1 clic puis appui maintenu** | **Launch control actif tant que tu tiens le bouton** |

## Launch control « WATATA »

Tu fais **1 clic, puis tu rappuies et tu maintiens**. Au bout de 0,25 s :
- « **WATATA ACTIVE** » s'affiche en gros ;
- les **3 LED de chaque côté de l'écran clignotent en rouge**.

**Tu lâches le bouton : le launch est coupé.**

Le dash envoie la trame CAN **`0x6A0`** toutes les 100 ms (octet 0 = 1 actif / 0). Il ne fait qu'**armer** le launch : régime, vitesse et papillon restent gérés par la uaEFI, le dash ne coupe jamais l'allumage.

**Côté uaEFI (TunerStudio) :**
1. Launch Control : **Enabled**, **Activation Mode : `Lua`**.
2. Advanced → Lua Script : coller [`rusefi/launch_dash.lua`](rusefi/launch_dash.lua), puis **Burn**.
3. Vérification : la jauge **`luaLaunchState`** passe à 1 quand tu tiens le bouton, et à 0 quand tu le lâches.

Si la uaEFI ne reçoit plus la trame pendant 0,5 s (dash débranché), le script coupe le launch. Testé avec le firmware uaEFI du 12/08/2026.

## Configurer le calculateur

### rusEFI / uaEFI (TunerStudio)
- Activer la diffusion CAN (**CAN broadcast**), **ID de base 512 (0x200)**, **500 kbit/s**.

### MaxxECU (MTune)
- CAN outputs : protocole **« MaxxECU default » V1.3** (IDs 0x520 à 0x542), **500 kbit/s**.
- Firmware **1.135 ou plus** pour la pression et la température d'huile, la pression d'essence et le rapport engagé.
- Boîte DSG (VAG) : MaxxECU conseille la V1.2 à cause d'un conflit d'ID.

Le dash se règle pour l'un ou l'autre : `ECU_PRESET` dans le `.ino`, ou la section « Calculateur » de la page web. Le launch WATATA est prévu pour rusEFI / uaEFI ; il n'est pas testé sur MaxxECU.

## Réglages du programme

En haut de `mini_tiagdash.ino` :

| Réglage | Valeurs | Rôle |
|---|---|---|
| `ECU_PRESET` | 0 / 1 | 0 = rusEFI (uaEFI), 1 = MaxxECU |
| `DISPLAY_VARIANT` | 0 / 1 / 2 | Variante de l'écran SH1107, à changer si l'image est décalée |
| `LAUNCH_CAN` | 1 / 0 | 1 = launch par le dash, 0 = le dash n'émet jamais rien sur le bus |
| `LAUNCH_CAN_ID` | `0x6A0` | ID de la trame launch, identique dans le script Lua |
| `LAUNCH_HOLD_MS` | 250 | Durée d'appui avant l'armement du launch |
| `LED_BAR_REVERSE` | 1 / 0 | 1 = bandeaux câblés avec la 1re LED côté écran (façade 1DIN), 0 = câblés bord → écran → bord |
| `I2C_CLOCK` | 800000 | 400000 si l'écran fait des artefacts |

Les pages, le bandeau LED et le calculateur se règlent aussi sur la page web, qui enregistre dans le dash. Une config déjà enregistrée garde ses anciennes valeurs : refais le réglage une fois sur la page.

## Boîtiers imprimés en 3D

Sources en OpenSCAD (`.scad`), STL prêts à imprimer. **Imprime toujours les pièces `test_*.stl` d'abord** : quelques minutes chacune, pour vérifier les cotes avant la pièce complète.

### Façade 1DIN — `boitiers/1din/`

![Façade 1DIN](images/1din_facade.png)

- Rentre dans un trou ISO de **182 × 53 mm**. Le cadre déborde de 3 mm tout autour. **4 clips** passent derrière le plastique de la planche (2 mm par défaut, réglable avec `panel_t`).
- Pièces de test : `test_clip.stl` (3 clips pour 1,6 / 2,0 / 2,5 mm), `test_cadre.stl` (la façade dans le trou), `test_touch.stl` (le bouton tactile).
- `facade.stl` : face avant, à imprimer sur le plateau. Le **PETG** est conseillé pour les clips.
- `dos.stl` : se visse avec **6 vis M2 × 6**. Il porte la C3, le convertisseur Mini 560 et le module CAN.
- Bouton tactile TTP223 caché en bas à gauche, sous 1,2 mm de plastique : on touche le cercle gravé.
- Sortie des fils de 11 × 6 mm. L'USB-C de la C3 se branche par une fente en bas, façade sortie.

| Vue éclatée | Intérieur du dos |
|:---:|:---:|
| ![Vue éclatée](images/1din_eclatee.png) | ![Dos](images/1din_dos.png) |

### Boîtier écran couché — `boitiers/ecran_couche/`

Ultra compact, environ 60 × 51 × 16 mm. L'écran est tourné de 90° (3 clics) et les LED n'ont pas de diffuseur. Pièces de test : `test_led.stl` et `test_ecran.stl`.

| Intérieur | Composants |
|:---:|:---:|
| ![Intérieur](images/couche_interieur.png) | ![Composants](images/couche_composants.png) |

### Boîtier écran debout — `boitiers/ecran_debout/`

Environ 64 × 66 × 16 mm. Bandeau LED au-dessus, derrière un diffuseur (`diffuseur.stl`, à imprimer en blanc ou translucide). Pièces de test : `test_led.stl` et `test_ecran.stl`.

![Intérieur](images/debout_interieur.png)

## Dépannage

| Symptôme | Cause probable |
|---|---|
| « BUS OFF » puis « ARRÊTÉ » en boucle | Pas de calculateur allumé sur le bus (normal sur l'établi), **CTX et CRX inversés** (CTX → GPIO 1, CRX → GPIO 0), ou CAN H / CAN L inversés |
| Image décalée sur l'écran | Changer `DISPLAY_VARIANT` (0, 1 ou 2) |
| Bandeaux qui se remplissent à l'envers | Régler `LED_BAR_REVERSE` selon ton câblage |
| Bouton tactile qui marche à l'envers | Pont A soudé, pont B ouvert |
| Un réglage ne change pas | La config enregistrée garde les anciennes valeurs : refais le réglage sur la page web |
| Compilation très longue | Normal la première fois, les suivantes sont plus rapides |
| Bouton tactile un peu lent | Le capteur met environ 60 ms, jusqu'à 220 ms après une période sans toucher |

## Limites connues

- **Pas encore testé en voiture.**
- Le bouton tactile a un délai de réponse variable (60 à 220 ms).
- Le WiFi de réglage s'éteint après 10 minutes sans appareil connecté.
- Le launch ne coupe jamais l'allumage : la uaEFI décide des conditions.
- Le mot de passe WiFi par défaut est public, change-le.
- L'écran 2,42" 128 × 64 n'est pas encore pris en charge.

## Bibliothèques utilisées

| Bibliothèque | Auteur | Rôle |
|---|---|---|
| U8g2 | olikraus | Affichage sur l'OLED SH1107 |
| Adafruit NeoPixel | Adafruit | Pilote des LED WS2812B |
| ArduinoJson | Benoit Blanchon | Configuration au format JSON |
| core Arduino ESP32 | Espressif | Support de l'ESP32-C3 |
| Protocoles CAN | rusEFI, MaxxECU | Identifiants et format des trames |

Les licences de chaque bibliothèque restent celles de leurs auteurs.

## Licence

Projet personnel, **licence à définir**. Tant qu'il n'y a pas de fichier `LICENSE`, le code est visible mais n'est pas réutilisable librement.
