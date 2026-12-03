# Mini TiagDash

Petit tableau de bord CAN pour calculateur **rusEFI (uaEFI)** ou **MaxxECU**, construit autour d'une **ESP32-C3 SuperMini**.

| Façade 1DIN (à la place du poste radio) | Boîtier écran couché | Boîtier écran debout |
|:---:|:---:|:---:|
| ![Façade 1DIN](images/1din_rendu.png) | ![Écran couché](images/couche_rendu.png) | ![Écran debout](images/debout_rendu.png) |
| 2 × 8 LED, bouton tactile caché, se clipse dans le trou 1DIN | Ultra compact, 8 LED au-dessus de l'écran | 8 LED derrière un diffuseur |

- **Écran OLED 1,5" 128 × 128** : plusieurs pages (régime, températures, AFR, pressions…), alarmes, mode nuit, rotation.
- **Shift light** de 8 ou 16 LED : 3 vertes, 3 jaunes, 2 rouges par bandeau, avec fondu, des bords vers l'écran.
- **Launch control « WATATA »** depuis le bouton du dash, par le CAN, sans fil de plus jusqu'au calculateur.
- **Réglages par WiFi** depuis le téléphone (page web intégrée).
- **Jeu caché** « Tiag Shift », à l'arrêt.

---

## Sommaire

1. [Contenu du dépôt](#1-contenu-du-dépôt)
2. [Matériel](#2-matériel)
3. [Branchements](#3-branchements)
4. [Réglage du calculateur](#4-réglage-du-calculateur)
5. [Programmer la carte](#5-programmer-la-carte-arduino-ide)
6. [Le bouton](#6-le-bouton)
7. [Launch control (WATATA)](#7-launch-control-depuis-le-dash-watata)
8. [Réglages par WiFi](#8-réglages-par-wifi)
9. [Boîtiers imprimés en 3D](#9-boîtiers-imprimés-en-3d)

---

## 1. Contenu du dépôt

```
firmware/mini_tiagdash/   programme Arduino (dossier a ouvrir dans l'IDE)
  mini_tiagdash.ino       programme principal
  jeu.cpp / jeu.h         jeu "Tiag Shift"
  config_page.h           page web + reglages d'usine (genere par web/build.ps1)
  web/                    sources de la page web, presets rusEFI / MaxxECU
  simulateur.html         simulateur du dash dans le navigateur
rusefi/launch_dash.lua    script Lua pour la uaEFI (launch control)
boitiers/1din/            facade 1DIN a clipser a la place du poste radio
boitiers/ecran_couche/    boitier compact, ecran couche
boitiers/ecran_debout/    boitier ecran debout avec diffuseur
docs/                     guide utilisateur (PDF)
images/                   images de ce README
```

## 2. Matériel

| Pièce | Détail | Où acheter |
|---|---|---|
| Microcontrôleur | ESP32-C3 SuperMini | [Amazon (lot de 2)](https://www.amazon.fr/dp/B0HP3QZZBG) |
| Écran | OLED SH1107 1,5" 128 × 128, version **I²C 4 broches** | |
| Transceiver CAN | Module SN65HVD230 / VP230 (3,3 V), petit module 16,1 × 14,5 mm | [Amazon (lot de 5)](https://www.amazon.fr/dp/B0CPJ6HW9K) |
| Bandeau LED | Barre de 8 LED WS2812B (1 barre, ou 2 chaînées pour la façade 1DIN) | [Amazon (lot de 6)](https://www.amazon.fr/dp/B0GYV9BNZS) |
| Bouton | Capteur tactile **TTP223** caché derrière la façade 1DIN, **ou** bouton-poussoir (2 fils) | [Amazon TTP223 (lot de 5)](https://www.amazon.fr/dp/B0HPGLF5WS) |
| Alimentation | Convertisseur **Mini 560 version 5 V** (12 V → 5 V) | [Amazon (lot de 6)](https://www.amazon.fr/dp/B0H982LHPP) |
| Divers | Résistance 330 Ω sur la ligne de données des LED, fusible 1 A sur le +12 V | |

## 3. Branchements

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
| Bouton tactile TTP223 | VCC / GND / I/O | **3V3** / **G** / **GPIO 3**, **pont A soudé**, pont B ouvert |
| Bandeau LED | 5V / GND | sortie 5 V du buck / GND |
| Bandeau LED | DIN | **GPIO 10**, à travers 330 Ω |
| 2 bandeaux (1DIN) | DOUT du gauche | DIN du droit |

**À savoir :**
- Ne rien brancher sur **GPIO 2, 8 et 9** : ce sont des broches de démarrage de l'ESP32-C3.
- Alimente les LED par le 5 V du buck, **pas** par la broche 3V3 de la SuperMini.
- L'ordre des broches de l'écran change selon les modèles (« GND VCC SCL SDA » ou « VCC GND SCL SDA ») : suis la sérigraphie de ta carte.
- Ne pas inverser **CTX** et **CRX** : le bus passe en « BUS OFF ».

**Côté voiture :**

| Fil du dash | Où le brancher |
|---|---|
| +12 V | +12 V **après contact**, avec un **fusible de 1 A** |
| GND | masse franche, idéalement celle du calculateur |
| CAN H / CAN L | CAN H / CAN L du calculateur (MaxxECU : **gris** = CAN H, **rose** = CAN L) |

- **CAN H et CAN L torsadés** entre eux.
- **Terminaison** : 120 Ω à chaque bout du bus. Beaucoup de modules SN65HVD230 en ont une soudée : enlève-la si ton bus est déjà terminé aux deux bouts. À l'ohmmètre, moteur coupé, entre CAN H et CAN L, tu dois lire **≈ 60 Ω**.
- Sans calculateur branché, la page DIAG affiche BUS OFF / ARRÊTÉ en boucle : c'est normal, personne ne répond aux trames du dash.

## 4. Réglage du calculateur

`#define ECU_PRESET 0` (rusEFI / uaEFI) ou `1` (MaxxECU), en haut du `.ino`. Ça se change aussi sur la page web, section « Calculateur ».

**rusEFI / uaEFI (TunerStudio)** : activer la diffusion CAN (**CAN broadcast**), **ID de base 512 (0x200)**, **500 kbit/s**.

**MaxxECU (MTune)** : CAN outputs **« MaxxECU default » V1.3** (IDs 0x520 à 0x542), **500 kbit/s**, firmware **1.135 ou plus** pour l'huile, la pression d'essence et le rapport engagé. Sur boîte DSG, MaxxECU conseille la V1.2 : on perd alors l'huile et la pression d'essence.

## 5. Programmer la carte (Arduino IDE)

1. Core **« esp32 » by Espressif 3.x**, bibliothèques **U8g2**, **ArduinoJson** (v7) et **Adafruit NeoPixel**.
2. Ouvrir [`firmware/mini_tiagdash/mini_tiagdash.ino`](firmware/mini_tiagdash/mini_tiagdash.ino). Le dossier doit garder le nom `mini_tiagdash`.
3. Menu Outils :

   | Réglage | Valeur |
   |---|---|
   | Carte | **ESP32C3 Dev Module** |
   | USB CDC On Boot | **Enabled** |
   | Partition Scheme | **Huge APP (3MB No OTA/1MB SPIFFS)** |

4. Brancher la SuperMini en USB-C et téléverser. La toute première compilation prend plusieurs minutes, c'est normal.

Réglages en haut du `.ino` :

| Réglage | Rôle |
|---|---|
| `DISPLAY_VARIANT` | Variante d'écran SH1107 (0, 1 ou 2), si l'image est décalée |
| `ECU_PRESET` | 0 = rusEFI, 1 = MaxxECU |
| `LAUNCH_CAN` | 1 = launch par le dash, 0 = le dash n'émet jamais rien sur le bus |
| `LED_BAR_REVERSE` | 1 = bandeaux câblés avec la 1re LED côté écran (façade 1DIN), 0 = câblés de gauche à droite |

## 6. Le bouton

| Action | Effet |
|---|---|
| 1 clic | Page suivante |
| Appui long | Mode nuit |
| 3 clics rapides | Rotation de l'écran de 90° |
| 5 clics rapides | WiFi de réglage ON / OFF |
| 7 clics rapides (à l'arrêt) | Jeu « Tiag Shift ». Appui long pour revenir au dash. |
| **1 clic puis appui maintenu** | **Launch control actif tant que tu tiens le bouton** |

Pendant le jeu, le bouton ne sert qu'au jeu. Le jeu repart du niveau 1, record à zéro, à chaque lancement.

## 7. Launch control depuis le dash (WATATA)

**1 clic, puis appui maintenu** : au bout de 0,25 s, « **WATATA ACTIVE** » s'affiche et les **3 LED de chaque côté de l'écran clignotent en rouge**. **Tu lâches : le launch est coupé.**

Le dash envoie la trame CAN **`0x6A0`** toutes les 100 ms (octet 0 = 1 actif / 0). Il ne fait qu'**armer** le launch : régime, vitesse et papillon restent gérés par le calculateur.

**Côté uaEFI (TunerStudio) :**
1. Launch Control : **Enabled**, **Activation Mode : `Lua`**.
2. Advanced → Lua Script : coller [`rusefi/launch_dash.lua`](rusefi/launch_dash.lua), puis **Burn**.
3. Vérification : la jauge **`luaLaunchState`** passe à 1 quand tu tiens le bouton.

Si le calculateur ne reçoit plus la trame pendant 0,5 s, le script coupe le launch. Testé avec le firmware uaEFI du 12/08/2026.

## 8. Réglages par WiFi

1. **5 clics** : l'écran affiche le réseau **`Mini-TiagDash`** et son mot de passe (`tiagdash` par défaut : change-le).
2. Connecte ton téléphone, puis ouvre **http://192.168.4.1**.
3. Règle les pages, les signaux CAN, les alarmes, la luminosité, le bandeau LED et le calculateur, puis « Enregistrer et couper le WiFi ».

Pour la façade 1DIN, dans la section Bandeau LED : **16 LED**, **« Extérieurs → centre »**, couleur 1 jusqu'à la LED **6**, couleur 2 jusqu'à la LED **12**.

Pour voir la page sans le matériel : [`firmware/mini_tiagdash/simulateur.html`](firmware/mini_tiagdash/simulateur.html).

Guide utilisateur complet : [`docs/Mini_TiagDash_Guide_utilisateur.pdf`](docs/Mini_TiagDash_Guide_utilisateur.pdf).

## 9. Boîtiers imprimés en 3D

Sources en OpenSCAD (`.scad`), STL prêts à imprimer. **Imprime toujours les pièces `test_*.stl` d'abord** : quelques minutes chacune.

### Façade 1DIN — [`boitiers/1din/`](boitiers/1din/)

![Façade 1DIN vue de face](images/1din_facade.png)

- Rentre dans un trou ISO de **182 × 53 mm**, cadre qui déborde de 3 mm, **4 clips** derrière le plastique de la planche (`panel_t`, 2 mm par défaut).
- Pièces de test :
  - `test_clip.stl` : 3 clips, pour 1,6 / 2,0 / 2,5 mm ;
  - `test_cadre.stl` : vérifie que la façade rentre dans le trou ;
  - `test_touch.stl` : vérifie le bouton tactile.
- `facade.stl` : face avant sur le plateau, en PETG conseillé.
- `dos.stl` : se visse avec 6 vis M2 × 6. Il porte la C3, la Mini 560 et le module CAN.
- Bouton tactile TTP223 caché en bas à gauche, sous 1,2 mm de plastique : on touche le cercle gravé.
- Sortie des fils : 11 × 6 mm. L'USB-C de la C3 se branche par une fente en bas, façade sortie.

| Vue éclatée | Intérieur du dos |
|:---:|:---:|
| ![Vue éclatée](images/1din_eclatee.png) | ![Dos](images/1din_dos.png) |

### Boîtier écran couché — [`boitiers/ecran_couche/`](boitiers/ecran_couche/)

Ultra compact (60 × 51 × 16 mm). Écran tourné de 90° (3 clics), LED sans diffuseur. Pièces de test : `test_led.stl` et `test_ecran.stl`.

| Intérieur | Composants |
|:---:|:---:|
| ![Intérieur](images/couche_interieur.png) | ![Composants](images/couche_composants.png) |

### Boîtier écran debout — [`boitiers/ecran_debout/`](boitiers/ecran_debout/)

Écran debout, bandeau au-dessus derrière un diffuseur (`diffuseur.stl`, à imprimer en blanc ou translucide). Pièces de test : `test_led.stl` et `test_ecran.stl`.

![Intérieur](images/debout_interieur.png)
