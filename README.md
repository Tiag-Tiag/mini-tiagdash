# Mini TiagDash

Petit tableau de bord CAN pour calculateur **rusEFI (uaEFI)** ou **MaxxECU**, construit autour d'une **ESP32-C3 SuperMini**. Version **filaire** : le dash est branché directement sur le bus CAN.

![Vue éclatée de la carte](pcb/out/vue_eclatee.png)

- **Affichage** : écran OLED 1,5" 128 × 128 avec plusieurs pages (régime, températures, AFR, pressions…), alarmes, mode nuit et rotation de l'écran.
- **Bandeau de 8 LED** : shift light réglable.
- **Launch control** : se déclenche depuis le bouton du dash et passe par le CAN, sans fil de plus jusqu'au calculateur.
- **Réglages** : tout se règle depuis le téléphone par WiFi (page web intégrée).
- **Jeu caché** « Tiag Shift », jouable à l'arrêt.
- **Boîtiers** imprimables en 3D et **carte électronique (PCB)** prête à commander.

---

## Sommaire

1. [Matériel](#1-matériel)
2. [Branchements](#2-branchements)
3. [Réglage du calculateur](#3-réglage-du-calculateur)
4. [Programmer la carte (Arduino IDE)](#4-programmer-la-carte-arduino-ide)
5. [Utilisation : le bouton](#5-utilisation--le-bouton)
6. [Launch control depuis le dash (WATATA)](#6-launch-control-depuis-le-dash-watata)
7. [Réglages par WiFi](#7-réglages-par-wifi)
8. [Boîtiers imprimés en 3D](#8-boîtiers-imprimés-en-3d)
9. [Carte électronique (PCB)](#9-carte-électronique-pcb)
10. [Contenu du dépôt](#10-contenu-du-dépôt)

---

## 1. Matériel

| Pièce | Détail |
|---|---|
| Microcontrôleur | ESP32-C3 SuperMini |
| Écran | OLED SH1107 1,5" 128 × 128, version **I²C 4 broches** (GND, VCC, SCL, SDA) |
| Transceiver CAN | Module SN65HVD230 (3,3 V), par exemple le petit module 16,1 × 14,5 mm (CANL CANH CRX CTX GND 3V3) |
| Bandeau LED | 1 ou 2 barres de 8 LED WS2812 (NeoPixel Stick 8) : 2 barres chaînées (16 LED) sur la façade 1DIN |
| Bouton | Bouton-poussoir normalement ouvert (2 fils), **ou** capteur tactile TTP223 caché derrière la façade 1DIN |
| Alimentation | Convertisseur (buck) 12 V → 5 V, 1 A minimum, par exemple le **Mini 560 version 5 V** |
| Divers | Résistance 330 Ω (ligne de données des LED), fusible 1 A sur le +12 V |

Avec la carte électronique du dossier [`pcb/`](pcb/), il ne reste plus que la SuperMini, l'écran, le bandeau et le bouton : l'alimentation 12 V, le CAN et les connecteurs sont sur la carte.

## 2. Branchements

### 2.1 Version modules (fils volants)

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
   Bouton (2 fils) ------------------------- | GPIO 3  et  G             |
   LED WS2812  DIN <---- 330 ohms ---------- | GPIO 10                   |
   LED WS2812  5V / GND <-- sortie du buck 5V / GND                      |
                    +--------------------------+
```

| Élément | Broche de l'élément | Broche de la SuperMini |
|---|---|---|
| Alimentation | sortie 5 V du buck / GND | **5V** / **G** |
| Écran OLED | VCC / GND | **3V3** / **G** |
| Écran OLED | SDA | **GPIO 4** |
| Écran OLED | SCL | **GPIO 5** |
| SN65HVD230 | 3V3 / GND | **3V3** / **G** |
| SN65HVD230 | CTX | **GPIO 1** |
| SN65HVD230 | CRX | **GPIO 0** |
| SN65HVD230 | CANH / CANL | bus CAN du calculateur |
| Bouton | une patte / l'autre | **GPIO 3** / **G** (pull-up interne, rien à ajouter) |
| Bouton tactile TTP223 | VCC / GND / I/O | **3V3** / **G** / **GPIO 3**, avec le **pont A soudé** (pont B ouvert) |
| Bandeau LED | 5V / GND | sortie 5 V du buck / GND |
| Bandeau LED | DIN | **GPIO 10**, à travers une résistance de 330 Ω |

**À savoir :**
- Ne rien brancher sur **GPIO 2, 8 et 9** : ce sont des broches de démarrage de l'ESP32-C3.
- Alimente le bandeau LED par le 5 V du buck, **pas** par la broche 3V3 de la SuperMini.
- Selon les modèles d'écran, l'ordre des 4 broches est « GND VCC SCL SDA » ou « VCC GND SCL SDA » : lis bien la sérigraphie de ton écran.

### 2.2 Côté voiture

| Fil du dash | Où le brancher |
|---|---|
| +12 V | +12 V **après contact** (APC), avec un **fusible de 1 A** |
| GND | masse franche, idéalement la même que celle du calculateur |
| CAN H | CAN H du calculateur |
| CAN L | CAN L du calculateur (MaxxECU : fil **rose** = CAN L, **gris** = CAN H) |

- Les fils **CAN H et CAN L doivent être torsadés** entre eux.
- **Résistance de terminaison** : un bus CAN a une résistance de 120 Ω à chaque bout. Beaucoup de modules SN65HVD230 en ont déjà une soudée dessus. Si ton bus est déjà terminé aux deux bouts (calculateur + autre appareil), enlève celle du module. Si le dash est au bout du bus, garde-la. Sur la carte PCB, elle n'est active que si on soude le pont **SJ1**.
- Moteur coupé, tu peux vérifier à l'ohmmètre entre CAN H et CAN L : **≈ 60 Ω** = bus correctement terminé.

### 2.3 Version carte PCB

Tout passe par 4 connecteurs JST-PH (pas de 2 mm). La broche 1 a une pastille carrée, et le brochage est aussi imprimé au dos de la carte.

| Connecteur | 1 | 2 | 3 | 4 |
|---|---|---|---|---|
| **J1** voiture | +12 V | GND | CAN-L | CAN-H |
| **J2** écran OLED | GND | 3V3 | SCL | SDA |
| **J3** bandeau LED | 5 V | DIN | GND | |
| **J4** bouton | BTN | GND | | |

Détails, protections et commande de la carte : [pcb/LISEZMOI.md](pcb/LISEZMOI.md).

## 3. Réglage du calculateur

Le dash a deux préréglages : `#define ECU_PRESET 0` (rusEFI / uaEFI) ou `1` (MaxxECU), en haut de [`mini_tiagdash.ino`](mini_tiagdash/mini_tiagdash.ino). On peut aussi changer plus tard depuis la page web, section « Calculateur ».

### rusEFI / uaEFI (TunerStudio)
- Activer la **diffusion CAN rusEFI** (CAN broadcast).
- **ID de base : 512 (0x200)**.
- **Vitesse : 500 kbit/s**.

### MaxxECU (MTune)
- CAN outputs : protocole **« MaxxECU default » V1.3** (IDs 0x520 à 0x542), **500 kbit/s**.
- Firmware **1.135 ou plus récent** pour la pression et la température d'huile, la pression d'essence et le rapport engagé.
- Boîte DSG (VAG) : MaxxECU conseille la V1.2 à cause d'un conflit d'ID. On perd alors la pression et la température d'huile, et la pression d'essence.

## 4. Programmer la carte (Arduino IDE)

1. Installer le core **« esp32 » by Espressif, version 3.x** (Gestionnaire de cartes).
2. Installer les bibliothèques **U8g2** (olikraus), **ArduinoJson** (Benoit Blanchon, v7) et **Adafruit NeoPixel** (Adafruit).
3. Ouvrir [`mini_tiagdash/mini_tiagdash.ino`](mini_tiagdash/mini_tiagdash.ino). Le dossier doit garder le nom `mini_tiagdash`.
4. Choisir ces réglages dans le menu Outils :

   | Réglage | Valeur |
   |---|---|
   | Carte | **ESP32C3 Dev Module** |
   | USB CDC On Boot | **Enabled** |
   | Partition Scheme | **Huge APP (3MB No OTA/1MB SPIFFS)** |

5. Brancher la SuperMini en USB-C et téléverser.

Réglages possibles en haut du `.ino` :

| Réglage | Rôle |
|---|---|
| `DISPLAY_VARIANT` | Variante d'écran SH1107 (0, 1 ou 2). Si l'image est décalée, essaie les autres valeurs. |
| `ECU_PRESET` | 0 = rusEFI, 1 = MaxxECU |
| `LAUNCH_CAN` | 1 = launch control par le dash, 0 = le dash n'émet jamais rien sur le bus |
| `LAUNCH_CAN_ID` | ID de la trame launch, `0x6A0` par défaut |
| `LAUNCH_HOLD_MS` | Durée d'appui avant activation du launch, 250 ms par défaut |

## 5. Utilisation : le bouton

| Action | Effet |
|---|---|
| 1 clic | Page suivante |
| Appui long | Mode nuit (écran et LED moins lumineux) |
| 3 clics rapides | L'écran tourne de 90° (mémorisé) |
| 5 clics rapides | WiFi de réglage ON / OFF |
| 7 clics rapides (à l'arrêt) | Jeu « Tiag Shift ». Appui long pour revenir au dash. |
| **1 clic puis appui maintenu** | **Launch control actif tant que tu tiens le bouton** |

Pendant le jeu, le bouton ne sert qu'au jeu : pas de mode nuit, pas de changement de page. Le jeu repart du niveau 1, avec le record à zéro, à chaque lancement.

## 6. Launch control depuis le dash (WATATA)

Tu fais **1 clic, puis tu rappuies et tu maintiens**. Au bout de 0,25 s, le launch s'active :
- « **WATATA ACTIVE** » s'affiche en gros ;
- les **3 LED de chaque côté de l'écran clignotent en rouge**.

**Tu lâches le bouton : le launch est coupé.**

Le dash envoie la trame CAN **`0x6A0`** toutes les 100 ms : octet 0 = 1 (actif) ou 0, octet 1 = compteur. C'est la seule trame qu'il émet sur le bus. Le dash ne fait qu'**armer** le launch : le régime, la vitesse et le papillon restent gérés par le calculateur.

**Côté uaEFI (TunerStudio) :**
1. Launch Control : **Enabled**, **Activation Mode : `Lua`**. Règle Launch RPM, Speed Threshold, etc. comme d'habitude.
2. Advanced → Lua Script : coller le contenu de [`mini_tiagdash/launch_dash.lua`](mini_tiagdash/launch_dash.lua), puis **Burn**.
3. Vérification : la jauge **`luaLaunchState`** passe à 1 quand tu tiens le bouton, puis à 0 quand tu le lâches.

Si le calculateur ne reçoit plus la trame pendant 0,5 s (dash débranché), le script coupe le launch.

Testé avec le firmware uaEFI du 12/08/2026. Dans ce firmware, `setLaunchTrigger` attend un nombre (1 / 0), pas `true` / `false`.

Pour un dash qui n'émet jamais rien sur le bus : `#define LAUNCH_CAN 0`.

## 7. Réglages par WiFi

1. Fais **5 clics** : l'écran affiche le réseau **`Mini-TiagDash`** et son mot de passe (`tiagdash` par défaut, modifiable sur la page web).
2. Connecte ton téléphone ou ton PC à ce réseau, puis ouvre **http://192.168.4.1**.
3. Règle ce que tu veux :
   - pages, signaux CAN (format DBC), alarmes ;
   - luminosité jour / nuit ;
   - bandeau LED : zones de couleur, seuil du shift, sens de remplissage ;
   - calculateur.
4. Clique sur « Enregistrer et couper le WiFi ».

Le WiFi se coupe aussi tout seul après 10 minutes sans appareil connecté.

Pour voir la page sans le matériel : ouvre [`mini_tiagdash/simulateur.html`](mini_tiagdash/simulateur.html) ou [`mini_tiagdash/apercu_config.html`](mini_tiagdash/apercu_config.html) dans un navigateur.

## 8. Boîtiers imprimés en 3D

Les fichiers source sont en OpenSCAD (`.scad`), et les STL sont prêts à imprimer.

| Dossier | Boîtier |
|---|---|
| [`mini_tiagdash/boitier/`](mini_tiagdash/boitier/) | Écran debout, bandeau LED au-dessus avec diffuseur |
| [`mini_tiagdash/boitier_ecran_couche/`](mini_tiagdash/boitier_ecran_couche/) | Ultra compact : écran couché à 90° (3 clics), LED sans diffuseur |
| [`mini_tiagdash/boitier_1din/`](mini_tiagdash/boitier_1din/) | **Façade 1DIN** qui se clipse à la place du poste radio : écran couché au centre, 2 bandeaux de 8 LED, bouton tactile caché, Mini 560 et module CAN sur le dos |

![Façade 1DIN](mini_tiagdash/boitier_1din/vue_facade.png)

**Façade 1DIN** :
- Elle rentre dans un trou ISO de 182 × 53 mm. Le cadre déborde de 3 mm tout autour. 4 clips s'accrochent derrière le plastique de la planche (`panel_t`, 2 mm par défaut).
- Imprime d'abord `test_clip.stl` (3 clips pour 1,6 / 2,0 / 2,5 mm), `test_cadre.stl` et `test_touch.stl`, puis la `facade.stl` face avant sur le plateau. Le PETG est conseillé pour les clips.
- Le dos se visse avec 6 vis M2 × 6. L'USB-C de la C3 est accessible par une fente dans le bas, façade sortie.
- Bandeaux : le DOUT du gauche va au DIN du droit. Sur la page web : 16 LED, « Extérieurs → centre ». Le régime affiche 3 vertes, 3 jaunes et 2 rouges par bandeau (zones 6 et 12), avec un fondu sur la LED en cours. Si tes bandeaux sont câblés bord → écran → bord, mets `LED_BAR_REVERSE 0` dans le `.ino`.

![Boîtier écran couché](mini_tiagdash/boitier_ecran_couche/vue_facade.png)

**Imprime d'abord les pièces `test_led.stl` et `test_ecran.stl`** (quelques minutes chacune) pour valider l'emplacement du bandeau et de l'écran avant la coque complète.

## 9. Carte électronique (PCB)

Carte de **36 × 34 mm**, 2 couches, sur laquelle on soude la SuperMini directement :
- entrée 12 V protégée : fusible réarmable, diode anti-inversion, TVS ;
- régulateur 5 V / 2 A ;
- transceiver CAN avec protection contre l'électricité statique, terminaison 120 Ω optionnelle (pont SJ1) ;
- adaptateur de niveau pour les LED ;
- 3 trous de vis M2.

Fichiers : Gerber prêts pour JLCPCB, BOM, CPL, fichier KiCad (importable dans EasyEDA Pro), gabarit papier 1:1 et pièce de test 3D. Tout est généré par le script [`pcb/gen_pcb.py`](pcb/gen_pcb.py), qui fait aussi le routage et la vérification des règles (DRC).

**Avant de commander** : lis [pcb/LISEZMOI.md](pcb/LISEZMOI.md) et vérifie ta SuperMini sur le gabarit 1:1.

## 10. Contenu du dépôt

```
mini_tiagdash/            programme Arduino (dossier a ouvrir dans l'IDE)
  mini_tiagdash.ino       programme principal
  jeu.cpp / jeu.h         jeu "Tiag Shift"
  config_page.h           page web + reglages d'usine (genere par web/build.ps1)
  launch_dash.lua         script Lua pour la uaEFI (launch control)
  web/                    sources de la page web et presets rusEFI / MaxxECU
  simulateur.html         simulateur du dash dans le navigateur
  guide/                  guide utilisateur (PDF)
  boitier/                boitier ecran debout (STL + SCAD)
  boitier_ecran_couche/   boitier compact ecran couche (STL + SCAD)
  boitier_1din/           facade 1DIN a clipser a la place du poste radio (STL + SCAD)
  LISEZMOI.md             notes detaillees
pcb/                      carte electronique : generateur, Gerber, BOM, KiCad, vues 3D
```
