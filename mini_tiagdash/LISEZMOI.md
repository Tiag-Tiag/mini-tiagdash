# Mini TiagDash

Mini dash CAN pour calculateur rusEFI (uaEFI) : ESP32-C3 SuperMini, écran OLED SH1107 128×128 en I²C, transceiver SN65HVD230.

## Matériel et câblage

| Élément | Broche | ESP32-C3 SuperMini |
|---|---|---|
| OLED | VCC / GND | 3V3 / GND |
| OLED | SDA | GPIO 4 |
| OLED | SCL | GPIO 5 |
| SN65HVD230 | 3V3 / GND | 3V3 / GND |
| SN65HVD230 | CTX | GPIO 1 |
| SN65HVD230 | CRX | GPIO 0 |
| SN65HVD230 | CANH / CANL | bus CAN du uaEFI |
| Bouton | une patte / l'autre | GPIO 3 / GND |
| Bandeau 8 LED WS2812 | 5V / GND | 5V / GND |
| Bandeau 8 LED WS2812 | DIN | GPIO 10 (résistance 330 Ω en série conseillée) |
| Alimentation | buck 12 V → 5 V | broche 5V |

Ne rien brancher sur GPIO 2, 8 et 9 (broches de démarrage).

## Calculateur

Deux préréglages : `#define ECU_PRESET 0` (rusEFI / uaEFI) ou `1` (MaxxECU) en haut du sketch.
On peut aussi changer plus tard depuis la page web, section « Calculateur », puis Enregistrer.

### rusEFI / uaEFI (TunerStudio)

- Activer la diffusion CAN rusEFI (broadcast).
- ID de base : 512 (0x200).
- Vitesse du bus : 500 kbit/s.

### MaxxECU (MTune)

- CAN outputs : protocole « MaxxECU default » **V1.3** (IDs 0x520 à 0x542), 500 kbit/s.
- Firmware 1.135 ou plus récent pour la pression et la température d'huile, la pression d'essence et le rapport engagé.
- Sur une boîte DSG (VAG), MaxxECU conseille la V1.2 à cause d'un conflit d'ID : on perd alors la pression et la température d'huile, ainsi que la pression d'essence.
- Fils CAN MaxxECU : rose = CAN L, gris = CAN H.

## Arduino IDE

- Core « esp32 » by Espressif, version 3.x. Carte : **ESP32C3 Dev Module**.
- **USB CDC On Boot** : Enabled.
- **Partition Scheme** : Huge APP (3MB No OTA/1MB SPIFFS).
- Bibliothèques : **U8g2** (olikraus), **ArduinoJson** (Benoit Blanchon, v7) et **Adafruit NeoPixel** (Adafruit).

## Bandeau LED (shift light)

Réglable sur la page web, section « Bandeau LED » : signal suivi (régime par défaut), début / plein / seuil de clignotement, 3 couleurs et leurs zones, sens de remplissage (gauche → droite, droite → gauche, extérieurs → centre façon F1), luminosité jour / nuit, clignotement rouge sur alarme, et un bouton « Tester le bandeau ».

## Boîtier (dossier `boitier/`)

**Avant d'imprimer la coque complète**, imprime les 2 pièces de test (quelques minutes chacune) :
- `test_led.stl` : le haut de la façade avec l'emplacement du bandeau (56,98 × 12,28, comme ton support) et ses 2 pions. Le bandeau doit s'y poser à plat, pions dans les trous.
- `test_ecran.stl` : la zone de l'écran avec ses 4 appuis et les 4 cales latérales. L'écran doit rentrer sans forcer et ne plus bouger de gauche à droite.

Trois pièces : `coque.stl`, `couvercle.stl` et `diffuseur.stl`. Imprime le diffuseur en blanc ou translucide : il se pose dans les 8 fenêtres au-dessus de l'écran, devant les LED.

- **Bandeau LED** : posé sur 2 pions qui passent dans ses trous (cotes reprises du support « Neopixel Stick Bar 8 - Base »), plaqué par 2 colonnes du couvercle.
- **Bouton déporté** : il n'est plus dans le boîtier. Ses 2 fils (GPIO 3 et GND) sortent par la sortie de câble 7 × 3 mm du haut, avec l'alimentation et le CAN. C'est ce qui permet une profondeur de 14 mm seulement.
- Pour remettre le bouton dans le boîtier : `btn_on = true` et `depth = 19.6` en haut du `.scad`.

## Utilisation

- 1 clic : page suivante.
- Appui long : mode nuit.
- 5 clics rapides : WiFi de config. Réseau `Mini-TiagDash`, mot de passe `tiagdash`, puis ouvrir http://192.168.4.1 dans le navigateur. Aucune page ne s'ouvre toute seule à la connexion.
- Sur la page web : pages, alarmes, signaux CAN, luminosité… puis « Enregistrer et couper le WiFi ».
- Le WiFi se coupe tout seul après 10 min sans téléphone connecté.
- 3 clics : rotation de l'écran. 7 clics à l'arrêt : jeu. Pendant le jeu, le bouton ne sert qu'au jeu (pas de mode nuit) et le record repart de zéro à chaque lancement.
- **1 clic puis 1 appui maintenu** : **launch control** actif tant que tu tiens le bouton, coupé dès que tu le lâches.

## Launch control depuis le dash (rusEFI / uaEFI)

**Côté dash.** Tant que le launch est actif (bouton tenu) :
- « WATATA ACTIVE » s'affiche en gros. Aucun message au relâchement ;
- les **3 LED de chaque côté de l'écran clignotent en rouge**. Une alarme reste prioritaire sur le bandeau.

Le launch ne reste actif que tant que tu tiens le bouton : il s'arme après 0,25 s d'appui (`LAUNCH_HOLD_MS`) et se coupe dès que tu le lâches. Le dash n'ajoute aucune autre condition : la vitesse, le régime et le papillon sont gérés par la uaEFI (Speed Threshold, etc.).

Le dash envoie la trame CAN `0x6A0` toutes les 100 ms (octet 0 = 1 armé / 0 désarmé). C'est la seule chose qu'il émet sur le bus. Pour revenir à un dash qui n'émet rien : `LAUNCH_CAN 0` en haut du `.ino`.

**Côté uaEFI (TunerStudio) :**
1. Launch Control : `Enabled`, **Activation Mode : `Lua`**. Règle Launch RPM, Speed Threshold, etc. comme d'habitude : c'est le calculateur qui décide, le dash ne fait qu'armer.
2. Advanced → Lua Script : coller le contenu de **`launch_dash.lua`**, puis Burn.
3. Pour vérifier, regarde la jauge `luaLaunchState` : elle passe à 1 quand le dash affiche WATATA ACTIVE. Débranche le dash : elle doit retomber à 0 en moins de 0,5 s.

Les fonctions Lua utilisées ont été vérifiées dans le firmware uaEFI du 12/08/2026. Avec un autre firmware, refais le test de l'étape 3.

## Fichiers

- `mini_tiagdash.ino` : le programme.
- `config_page.h` : page web et réglages d'usine. **Généré**, ne pas modifier à la main.
- `web/` : sources de la page web (`cfg_body.html`, `cfg.css`, `cfg.js`), réglages d'usine (`default_config.json`) et modèle du simulateur.
- `simulateur.html` : simulateur du dash et de sa page de config, à ouvrir dans un navigateur.
- `apercu_config.html` : la page de config seule, avec des valeurs de démo.

Après une modification dans `web/`, régénérer `config_page.h` et les pages HTML :

```powershell
powershell -ExecutionPolicy Bypass -File web\build.ps1
```
