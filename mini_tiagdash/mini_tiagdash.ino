/*
  MINI TIAGDASH
  ESP32-C3 SuperMini + OLED SH1107 128x128 (I2C) + transceiver SN65HVD230

  Branchements :
    OLED     VCC -> 3V3   GND -> GND   SDA -> GPIO4   SCL -> GPIO5
    CAN      SN65HVD230 : 3V3, GND, CTX -> GPIO1, CRX -> GPIO0, CANH/CANL -> bus
    Bouton   entre GPIO3 et GND (pull-up interne, rien d'autre a ajouter)
    LED      bandeau WS2812 x8 : 5V, GND, DIN -> GPIO10 (resistance 330 ohms en serie conseillee)
    Alim     buck 12V -> 5V sur la broche 5V de la SuperMini

  Bouton :
    1 clic          -> page suivante
    appui long      -> mode nuit
    3 clics rapides -> l'ecran tourne de 90 degres (memorise)
    5 clics rapides -> WiFi de config ON (ou OFF s'il est deja actif)
    7 clics rapides -> jeu "Tiag Shift" (seulement a l'arret ; appui long pour revenir au dash)
    1 clic + 1 appui maintenu -> LAUNCH CONTROL actif tant que le bouton est tenu, coupe au relachement

  Launch control (LAUNCH_CAN = 1) :
    le dash envoie la trame LAUNCH_CAN_ID toutes les 100 ms : octet 0 = 1 arme / 0 desarme,
    octet 1 = compteur. Cote rusEFI : script Lua "launch_dash.lua" + Activation Mode = Lua.
    Le dash n'arme que le launch : regime, vitesse et papillon restent geres par le calculateur.
    Coupe au relachement du bouton (aucune autre condition cote dash) ; le calculateur coupe aussi
    s'il ne recoit plus la trame (dash eteint, cable debranche).

  Config par navigateur :
    5 clics -> l'ecran affiche le reseau "Mini-TiagDash" et son mot de passe.
    Connecte le telephone ou le PC, puis ouvre http://192.168.4.1 dans le navigateur.
    (Aucune page ne s'ouvre toute seule : le dash repond "internet OK" aux tests
    de connexion de Windows, Android, iPhone et Firefox.)
    Pages, signaux CAN, alarmes, luminosite... tout se regle la.
    "Enregistrer et couper le WiFi" applique, sauvegarde et coupe le WiFi.
    Le WiFi se coupe aussi seul apres 10 min sans telephone connecte.

  Arduino IDE :
    - core "esp32" by Espressif 3.x, carte "ESP32C3 Dev Module"
    - "USB CDC On Boot" : Enabled
    - Partition Scheme : "Huge APP (3MB No OTA/1MB SPIFFS)"
    - bibliotheques : "U8g2" by olikraus, "ArduinoJson" by Benoit Blanchon (v7),

  La page web et la config d'usine sont dans config_page.h, genere par
  web/build.ps1 a partir des fichiers du dossier web/.
*/

#include <Arduino.h>
#include <U8g2lib.h>
#include <Adafruit_NeoPixel.h>
#include <Preferences.h>
#include <LittleFS.h>
#include <WiFi.h>
#include <WebServer.h>
#include <DNSServer.h>
#include <ArduinoJson.h>
#include <math.h>
#include "driver/twai.h"
#include "config_page.h"
#include "jeu.h"

// ============================ BROCHAGE ===================================
#define PIN_SDA     4
#define PIN_SCL     5
#define PIN_CAN_TX  1
#define PIN_CAN_RX  0
#define PIN_BUTTON  3
#define PIN_LED     10       // DIN du bandeau WS2812
#define LED_MAX     16

// ============================ CALCULATEUR ================================
// Reglages d'usine (signaux CAN + pages) : 0 = rusEFI (uaEFI), 1 = MaxxECU.
// Se change aussi plus tard depuis la page web, section "Calculateur".
#define ECU_PRESET  0

#if ECU_PRESET == 1
#define FACTORY_CONFIG CONFIG_MAXXECU
#else
#define FACTORY_CONFIG CONFIG_RUSEFI
#endif

// ============================ CONSTANTES =================================
#define CAN_LISTEN_ONLY     1        // 1 = n'emet jamais rien sur le bus (sauf si LAUNCH_CAN = 1)
#define LAUNCH_CAN          1        // 1 = le dash arme le launch control par CAN
#define LAUNCH_CAN_ID       0x6A0    // trame envoyee au calculateur (meme ID dans le script Lua)
#define LAUNCH_TX_MS        100
#define LAUNCH_HOLD_MS      250      // 2e appui tenu ce temps-la (apres 1 clic) -> launch actif
#define LAUNCH_LED_COLOR    0xFF0000 // launch : les 3 LED de chaque cote de l'ecran clignotent en rouge
#define LAUNCH_BLINK_MS     200
#define I2C_CLOCK           800000   // 400000 si l'ecran fait des artefacts
#define LONG_PRESS_MS       700
#define CLICK_GAP_MS        350      // delai max entre deux clics d'une serie
#define ROTATE_CLICKS       3
#define WIFI_CLICKS         5
#define GAME_CLICKS         7        // code secret du jeu
#define GAME_MAX_KMH        5        // le jeu ne se lance qu'a l'arret
#define FRAME_MS            40
#define ENGINE_RUNNING_RPM  500
#define WIFI_SSID           "Mini-TiagDash"
#define CFG_FILE            "/config.json"
#define MAX_SIGNALS         16
#define MAX_PAGES           8

// ============================ CONFIG =====================================
struct SignalDef {
  char label[12];
  char unit[8];
  uint8_t dec;
  uint32_t id;
  bool ext;
  uint8_t start, len;
  bool motorola, isSigned;
  float factor, offset;
  float lo, hi;          // NAN = pas d'alarme
  bool run;              // alarme seulement moteur tournant
  uint16_t timeout;
};

enum PageType : uint8_t { PT_RPM, PT_ROWS, PT_BIG, PT_DIAG };
static const char *PAGE_TYPE_NAMES[] = { "rpm", "rows", "big", "diag" };

struct PageDef {
  PageType type;
  char title[16];
  int8_t s[3];           // index de signal, -1 = vide
};

// Bandeau LED (shift light) : ordre de remplissage
enum LedMode : uint8_t { LM_LR, LM_RL, LM_OUT };   // gauche->droite, droite->gauche, exterieurs->centre
struct LedCfg {
  bool on, alarm;
  uint8_t count, mode, z2, z3, briDay, briNight;   // z2 / z3 : nb de LED couleur 1 / couleurs 1+2
  int8_t sig;                                      // signal suivi (-1 = signal regime)
  float min, max, flash;                           // plage d'allumage, seuil de clignotement
  uint32_t c1, c2, c3;
};

struct Config {
  char ecu[12];          // "rusefi", "maxxecu" (preset charge), sinon vide
  uint16_t rpmMax, shiftRpm, bitrate;
  int8_t rpmSig;
  uint8_t day, night, wifiMin;
  char wifiPass[24];
  uint8_t nSignals, nPages;
  SignalDef sig[MAX_SIGNALS];
  PageDef pages[MAX_PAGES];
  LedCfg led;
};

static Config cfg;
static Config cfgTmp;   // sert a valider un nouveau JSON sans toucher a cfg

struct SignalState { float v; uint32_t t; bool seen; };
static SignalState st[MAX_SIGNALS];

// ============================ OBJETS =====================================
// ---- Ecran decale ? Selon le fabricant, la dalle SH1107 n'est pas cablee pareil. ----
// Essaie DISPLAY_VARIANT 0, puis 1, puis 2 jusqu'a ce que l'image soit bien placee.
//   0 = SH1107 128x128 generique   1 = variante "Pimoroni"   2 = variante "Seeed"
// Si l'image est juste decalee vers le haut ou le bas (avec un bout qui revient de
// l'autre cote), ajuste DISPLAY_ROW_OFFSET (0 a 127, essais typiques : 32, 64, 96).
// DISPLAY_ROTATION : U8G2_R0 normal, U8G2_R2 = retourne a 180 degres.
#define DISPLAY_VARIANT     1
#define DISPLAY_ROW_OFFSET  -1     // -1 = laisser la valeur de la variante
#define DISPLAY_ROTATION    U8G2_R0

#if DISPLAY_VARIANT == 1
U8G2_SH1107_PIMORONI_128X128_F_HW_I2C u8g2(DISPLAY_ROTATION, U8X8_PIN_NONE, PIN_SCL, PIN_SDA);
#elif DISPLAY_VARIANT == 2
U8G2_SH1107_SEEED_128X128_F_HW_I2C u8g2(DISPLAY_ROTATION, U8X8_PIN_NONE, PIN_SCL, PIN_SDA);
#else
U8G2_SH1107_128X128_F_HW_I2C u8g2(DISPLAY_ROTATION, U8X8_PIN_NONE, PIN_SCL, PIN_SDA);
#endif
Preferences prefs;
WebServer server(80);
DNSServer dns;

static uint8_t  page = 0;
static bool     night = false;
static uint8_t  rotation = 0;        // 0..3 = 0, 90, 180, 270 degres

static bool     fsOk = false;
static bool     wifiOn = false, wifiScreen = false, wifiOffPending = false;
static uint32_t wifiLastActivity = 0, wifiOffAt = 0;

static bool     canOk = false;
static uint32_t canFrameCount = 0, canFps = 0, lastCanId = 0, fpsWindowStart = 0;
static twai_status_info_t canStatus = {};

// ============================ OUTILS =====================================
static bool fail(String &err, const String &m) { err = m; return false; }

// "#rrggbb" -> 0xRRGGBB
static uint32_t parseColor(const char *s, uint32_t def) {
  if (!s || s[0] != '#' || strlen(s) != 7) return def;
  char *end;
  uint32_t v = strtoul(s + 1, &end, 16);
  return *end ? def : v;
}

// Copie en ne gardant que l'ASCII imprimable (les polices de l'ecran n'ont pas d'accents).
static void copyAscii(char *dst, size_t n, const char *src) {
  size_t j = 0;
  for (size_t i = 0; src && src[i] && j + 1 < n; ++i) {
    unsigned char c = src[i];
    if (c >= 32 && c < 127) dst[j++] = c;
  }
  dst[j] = 0;
}

static bool valid(int s) {
  return s >= 0 && s < cfg.nSignals && st[s].seen && (millis() - st[s].t) < cfg.sig[s].timeout;
}

static bool engineRunning() {
  return valid(cfg.rpmSig) && st[cfg.rpmSig].v > ENGINE_RUNNING_RPM;
}

// vrai si un signal de vitesse (unite km/h) dit que la voiture roule
static bool vehicleMoving() {
  for (int s = 0; s < cfg.nSignals; ++s)
    if (!strcmp(cfg.sig[s].unit, "km/h") && valid(s) && st[s].v > GAME_MAX_KMH) return true;
  return false;
}
static uint32_t gameDeniedUntil = 0;

// ============================ LAUNCH CONTROL =============================
static bool     launchArmed = false;          // jamais memorise : desarme a chaque demarrage

static void launchSet(bool on) { launchArmed = on; }

static bool alarmActive(int s) {
  if (!valid(s)) return false;
  const SignalDef &d = cfg.sig[s];
  if (d.run && !engineRunning()) return false;
  float v = st[s].v;
  return (!isnan(d.lo) && v < d.lo) || (!isnan(d.hi) && v > d.hi);
}

// Extrait un champ d'une trame de 8 octets, numerotation de bits facon DBC.
static float extractSignal(const SignalDef &d, const uint8_t data[8]) {
  uint64_t raw;
  if (!d.motorola) {
    uint64_t le = 0;
    for (int i = 7; i >= 0; --i) le = (le << 8) | data[i];
    raw = le >> d.start;
  } else {
    uint64_t be = 0;
    for (int i = 0; i < 8; ++i) be = (be << 8) | data[i];
    int msbPos = (d.start / 8) * 8 + (7 - d.start % 8);  // position depuis le MSB
    raw = be >> (64 - (msbPos + d.len));
  }
  uint64_t mask = (d.len >= 64) ? ~0ULL : ((1ULL << d.len) - 1);
  raw &= mask;
  int64_t val = (int64_t)raw;
  if (d.isSigned && (raw & (1ULL << (d.len - 1)))) val = (int64_t)(raw | ~mask);
  return (float)val * d.factor + d.offset;
}

// ============================ CONFIG <-> JSON ============================
static bool configFromJson(JsonVariantConst j, Config &c, String &err) {
  copyAscii(c.ecu, sizeof c.ecu, j["ecu"] | "");
  c.rpmMax   = constrain((int)(j["rpm_max"] | 8000), 1000, 20000);
  c.shiftRpm = constrain((int)(j["shift_rpm"] | 6500), 500, 20000);
  int br = j["bitrate"] | 500;
  c.bitrate  = (br == 125 || br == 250 || br == 500 || br == 1000) ? br : 500;
  c.day      = constrain((int)(j["day"] | 255), 1, 255);
  c.night    = constrain((int)(j["night"] | 8), 1, 255);
  c.wifiMin  = constrain((int)(j["wifi_min"] | 10), 1, 60);
  copyAscii(c.wifiPass, sizeof c.wifiPass, j["wifi_pass"] | "tiagdash");
  size_t pl = strlen(c.wifiPass);
  if (pl < 8 || pl > 23) return fail(err, "Mot de passe WiFi : 8 a 23 caracteres sans accents");

  JsonArrayConst sa = j["signals"].as<JsonArrayConst>();
  if (sa.isNull() || sa.size() < 1 || sa.size() > MAX_SIGNALS) return fail(err, "Il faut entre 1 et 16 signaux");
  c.nSignals = 0;
  for (JsonObjectConst o : sa) {
    SignalDef &d = c.sig[c.nSignals++];
    copyAscii(d.label, sizeof d.label, o["label"] | "?");
    copyAscii(d.unit, sizeof d.unit, o["unit"] | "");
    d.dec = constrain((int)(o["dec"] | 0), 0, 3);
    d.ext = o["ext"] | false;
    long id = o["id"] | -1L;
    if (id < 0 || id > (d.ext ? 0x1FFFFFFFL : 0x7FFL)) return fail(err, String(d.label) + " : ID invalide");
    d.id = (uint32_t)id;
    int start = o["start"] | 0, len = o["len"] | 8;
    d.motorola = o["motorola"] | false;
    d.isSigned = o["signed"] | false;
    if (start < 0 || start > 63 || len < 1 || len > 32)
      return fail(err, String(d.label) + " : bit de debut 0-63, longueur 1-32");
    int end = d.motorola ? (start / 8) * 8 + (7 - start % 8) + len : start + len;
    if (end > 64) return fail(err, String(d.label) + " : le champ depasse les 8 octets de la trame");
    d.start = start;
    d.len = len;
    d.factor = o["factor"] | 1.0f;
    d.offset = o["offset"] | 0.0f;
    d.lo = o["lo"].isNull() ? NAN : o["lo"].as<float>();
    d.hi = o["hi"].isNull() ? NAN : o["hi"].as<float>();
    d.run = o["run"] | false;
    d.timeout = constrain((int)(o["timeout"] | 2000), 100, 60000);
  }
  int rs = j["rpm_sig"] | -1;
  c.rpmSig = (rs >= 0 && rs < c.nSignals) ? rs : -1;

  JsonArrayConst pa = j["pages"].as<JsonArrayConst>();
  if (pa.isNull() || pa.size() < 1 || pa.size() > MAX_PAGES) return fail(err, "Il faut entre 1 et 8 pages");
  c.nPages = 0;
  for (JsonObjectConst o : pa) {
    PageDef &p = c.pages[c.nPages++];
    const char *t = o["type"] | "rows";
    p.type = !strcmp(t, "rpm") ? PT_RPM : !strcmp(t, "big") ? PT_BIG : !strcmp(t, "diag") ? PT_DIAG : PT_ROWS;
    copyAscii(p.title, sizeof p.title, o["title"] | "");
    JsonArrayConst s = o["s"].as<JsonArrayConst>();
    for (int k = 0; k < 3; ++k) {
      int v = s[k] | -1;
      p.s[k] = (v >= 0 && v < c.nSignals) ? v : -1;
    }
  }

  // bandeau LED (valeurs par defaut si absent)
  JsonObjectConst l = j["led"].as<JsonObjectConst>();
  LedCfg &L = c.led;
  L.on    = l["on"] | true;
  L.alarm = l["alarm"] | true;
  L.count = constrain((int)(l["count"] | 16), 1, LED_MAX);   // 2 bandeaux de 8 (facade 1DIN)
  const char *m = l["mode"] | "out";                          // regime : des exterieurs vers le centre
  L.mode  = !strcmp(m, "rl") ? LM_RL : !strcmp(m, "out") ? LM_OUT : LM_LR;
  int ls  = l["sig"] | (int)c.rpmSig;
  L.sig   = (ls >= 0 && ls < c.nSignals) ? ls : -1;
  L.min   = l["min"] | 3500.0f;
  L.max   = l["max"] | 6300.0f;
  L.flash = l["flash"] | 6500.0f;
  L.c1 = parseColor(l["c1"] | "#00ff00", 0x00ff00);
  L.c2 = parseColor(l["c2"] | "#ffb000", 0xffb000);
  L.c3 = parseColor(l["c3"] | "#ff0000", 0xff0000);
  L.z2 = constrain((int)(l["z2"] | 6), 0, (int)L.count);    // 16 LED de l'exterieur vers le centre :
  L.z3 = constrain((int)(l["z3"] | 12), (int)L.z2, (int)L.count);   // 3 vertes, 3 jaunes, 2 rouges par bandeau
  L.briDay   = constrain((int)(l["bri_day"] | 40), 1, 255);
  L.briNight = constrain((int)(l["bri_night"] | 6), 1, 255);
  return true;
}

static void configToJson(const Config &c, JsonDocument &doc) {
  doc["v"] = 1;
  doc["ecu"] = c.ecu;
  doc["rpm_max"] = c.rpmMax;
  doc["shift_rpm"] = c.shiftRpm;
  doc["rpm_sig"] = c.rpmSig;
  doc["bitrate"] = c.bitrate;
  doc["day"] = c.day;
  doc["night"] = c.night;
  doc["wifi_pass"] = c.wifiPass;
  doc["wifi_min"] = c.wifiMin;
  JsonArray sa = doc["signals"].to<JsonArray>();
  for (int i = 0; i < c.nSignals; ++i) {
    const SignalDef &d = c.sig[i];
    JsonObject o = sa.add<JsonObject>();
    o["label"] = d.label;
    o["unit"] = d.unit;
    o["dec"] = d.dec;
    o["id"] = d.id;
    o["ext"] = d.ext;
    o["start"] = d.start;
    o["len"] = d.len;
    o["motorola"] = d.motorola;
    o["signed"] = d.isSigned;
    o["factor"] = d.factor;
    o["offset"] = d.offset;
    if (isnan(d.lo)) o["lo"] = nullptr; else o["lo"] = d.lo;
    if (isnan(d.hi)) o["hi"] = nullptr; else o["hi"] = d.hi;
    o["run"] = d.run;
    o["timeout"] = d.timeout;
  }
  JsonArray pa = doc["pages"].to<JsonArray>();
  for (int i = 0; i < c.nPages; ++i) {
    const PageDef &p = c.pages[i];
    JsonObject o = pa.add<JsonObject>();
    o["type"] = PAGE_TYPE_NAMES[p.type];
    o["title"] = p.title;
    JsonArray s = o["s"].to<JsonArray>();
    for (int k = 0; k < 3; ++k) s.add(p.s[k]);
  }
  const LedCfg &L = c.led;
  JsonObject l = doc["led"].to<JsonObject>();
  char col[8];
  l["on"] = L.on;
  l["alarm"] = L.alarm;
  l["count"] = L.count;
  l["mode"] = L.mode == LM_RL ? "rl" : L.mode == LM_OUT ? "out" : "lr";
  l["sig"] = L.sig;
  l["min"] = L.min;
  l["max"] = L.max;
  l["flash"] = L.flash;
  snprintf(col, sizeof col, "#%06lx", (unsigned long)L.c1); l["c1"] = col;
  snprintf(col, sizeof col, "#%06lx", (unsigned long)L.c2); l["c2"] = col;
  snprintf(col, sizeof col, "#%06lx", (unsigned long)L.c3); l["c3"] = col;
  l["z2"] = L.z2;
  l["z3"] = L.z3;
  l["bri_day"] = L.briDay;
  l["bri_night"] = L.briNight;
}

static bool parseInto(const char *json, size_t len, Config &c, String &err) {
  JsonDocument doc;
  DeserializationError e = deserializeJson(doc, json, len);
  if (e) return fail(err, String("JSON invalide : ") + e.c_str());
  return configFromJson(doc.as<JsonVariantConst>(), c, err);
}

// ============================ CAN (TWAI) =================================
static bool canBegin() {
  twai_general_config_t g = TWAI_GENERAL_CONFIG_DEFAULT(
      (gpio_num_t)PIN_CAN_TX, (gpio_num_t)PIN_CAN_RX,
      (CAN_LISTEN_ONLY && !LAUNCH_CAN) ? TWAI_MODE_LISTEN_ONLY : TWAI_MODE_NORMAL);
  g.tx_queue_len = 4;
  g.rx_queue_len = 64;

  twai_timing_config_t t125 = TWAI_TIMING_CONFIG_125KBITS();
  twai_timing_config_t t250 = TWAI_TIMING_CONFIG_250KBITS();
  twai_timing_config_t t500 = TWAI_TIMING_CONFIG_500KBITS();
  twai_timing_config_t t1M  = TWAI_TIMING_CONFIG_1MBITS();
  twai_timing_config_t t = cfg.bitrate == 125 ? t125 : cfg.bitrate == 250 ? t250 : cfg.bitrate == 1000 ? t1M : t500;
  twai_filter_config_t f = TWAI_FILTER_CONFIG_ACCEPT_ALL();

  if (twai_driver_install(&g, &t, &f) != ESP_OK) { Serial.println("TWAI: install echoue"); return false; }
  if (twai_start() != ESP_OK) { Serial.println("TWAI: start echoue"); return false; }
  Serial.printf("TWAI: demarre a %u kbit/s\n", cfg.bitrate);
  return true;
}

static void canRestart() {
  if (canOk) {
    twai_stop();
    twai_driver_uninstall();
  }
  canOk = canBegin();
}

static void canPoll() {
  if (!canOk) return;
  twai_message_t msg;
  while (twai_receive(&msg, 0) == ESP_OK) {
    if (msg.rtr) continue;
    canFrameCount++;
    lastCanId = msg.identifier;

    uint8_t data[8] = {0};
    uint8_t n = msg.data_length_code > 8 ? 8 : msg.data_length_code;
    memcpy(data, msg.data, n);

    uint32_t now = millis();
    for (int s = 0; s < cfg.nSignals; ++s) {
      const SignalDef &d = cfg.sig[s];
      if (d.id == msg.identifier && d.ext == (bool)msg.extd) {
        st[s].v = extractSignal(d, data);
        st[s].t = now;
        st[s].seen = true;
      }
    }
  }

  static uint32_t lastStatus = 0;
  if (millis() - lastStatus > 250) {
    lastStatus = millis();
    twai_get_status_info(&canStatus);
    if (canStatus.state == TWAI_STATE_BUS_OFF) twai_initiate_recovery();
    else if (canStatus.state == TWAI_STATE_STOPPED) twai_start();
  }
}

// ============================ APPLIQUER / SAUVER =========================
static void applyConfig(const Config &c) {
  bool bitrateChanged = c.bitrate != cfg.bitrate;
  cfg = c;
  memset(st, 0, sizeof st);          // les index de signaux ont pu changer
  if (page >= cfg.nPages) page = 0;
  u8g2.setContrast(night ? cfg.night : cfg.day);
  if (bitrateChanged && canOk) canRestart();
}

static bool saveConfig() {
  if (!fsOk) return false;
  JsonDocument doc;
  configToJson(cfg, doc);
  File f = LittleFS.open(CFG_FILE, "w");
  if (!f) return false;
  serializeJson(doc, f);
  f.close();
  return true;
}

static void loadConfig() {
  String err;
  bool ok = false;
  if (fsOk && LittleFS.exists(CFG_FILE)) {
    File f = LittleFS.open(CFG_FILE, "r");
    String s = f.readString();
    f.close();
    ok = parseInto(s.c_str(), s.length(), cfgTmp, err);
    if (!ok) Serial.printf("config: %s -> reglages d'usine\n", err.c_str());
  }
  if (!ok) parseInto(FACTORY_CONFIG, strlen(FACTORY_CONFIG), cfgTmp, err);
  applyConfig(cfgTmp);
}

// ============================ WIFI + PAGE WEB ============================
static void touchWifi() { wifiLastActivity = millis(); }

static void sendJson(int code, JsonDocument &doc) {
  String out;
  serializeJson(doc, out);
  server.send(code, "application/json", out);
}

static void handleRoot() {
  touchWifi();
  server.send_P(200, "text/html; charset=utf-8", CONFIG_PAGE);
}

static void handleGetConfig() {
  touchWifi();
  JsonDocument doc;
  configToJson(cfg, doc);
  sendJson(200, doc);
}

static void handlePostConfig() {
  touchWifi();
  String body = server.arg("plain");
  String err;
  JsonDocument resp;
  if (!parseInto(body.c_str(), body.length(), cfgTmp, err)) {
    resp["ok"] = false;
    resp["err"] = err;
    sendJson(400, resp);
    return;
  }
  applyConfig(cfgTmp);
  bool saved = saveConfig();
  resp["ok"] = saved;
  if (!saved) resp["err"] = "Reglages appliques mais pas sauvegardes (flash)";
  sendJson(saved ? 200 : 500, resp);
}

static void handleDefault() {
  touchWifi();
  String err;
  parseInto(FACTORY_CONFIG, strlen(FACTORY_CONFIG), cfgTmp, err);
  applyConfig(cfgTmp);
  saveConfig();
  handleGetConfig();
}

static void handleLive() {
  touchWifi();
  JsonDocument doc;
  doc["fps"] = canFps;
  doc["page"] = page;
  doc["can"] = canOk;
  JsonArray v = doc["vals"].to<JsonArray>();
  for (int i = 0; i < cfg.nSignals; ++i) {
    if (valid(i)) v.add(st[i].v);
    else v.add(nullptr);
  }
  sendJson(200, doc);
}

static void handleOff() {
  JsonDocument resp;
  resp["ok"] = true;
  sendJson(200, resp);
  wifiOffPending = true;              // on laisse partir la reponse avant de couper
  wifiOffAt = millis() + 800;
}

// Tests de connexion des systemes : on repond "internet OK" pour qu'aucune page
// (MSN, portail de connexion...) ne s'ouvre toute seule a la connexion au WiFi.
static void sendText(const char *type, const char *body) { server.send(200, type, body); }
static void registerOsChecks() {
  server.on("/connecttest.txt", HTTP_GET, [] { sendText("text/plain", "Microsoft Connect Test"); });   // Windows 10/11
  server.on("/ncsi.txt", HTTP_GET, [] { sendText("text/plain", "Microsoft NCSI"); });                // Windows ancien
  server.on("/redirect", HTTP_GET, [] { sendText("text/plain", ""); });                              // Windows
  server.on("/generate_204", HTTP_GET, [] { server.send(204); });                                     // Android / Chrome
  server.on("/gen_204", HTTP_GET, [] { server.send(204); });
  server.on("/hotspot-detect.html", HTTP_GET, [] {                                                     // iPhone / Mac
    sendText("text/html", "<HTML><HEAD><TITLE>Success</TITLE></HEAD><BODY>Success</BODY></HTML>");
  });
  server.on("/library/test/success.html", HTTP_GET, [] {
    sendText("text/html", "<HTML><HEAD><TITLE>Success</TITLE></HEAD><BODY>Success</BODY></HTML>");
  });
  server.on("/success.txt", HTTP_GET, [] { sendText("text/plain", "success\n"); });                  // Firefox
  server.on("/canonical.html", HTTP_GET, [] {
    sendText("text/html", "<meta http-equiv=\"refresh\" content=\"0;url=https://support.mozilla.org/kb/captive-portal\"/>");
  });
}

// Toute autre adresse tapee a la main renvoie vers la page de config.
static void handleNotFound() {
  server.sendHeader("Location", "http://192.168.4.1/", true);
  server.send(302, "text/plain", "");
}

static void wifiStart() {
  WiFi.mode(WIFI_AP);
  WiFi.softAP(WIFI_SSID, cfg.wifiPass);
  WiFi.setTxPower(WIFI_POWER_8_5dBm);   // beaucoup de SuperMini decrochent a pleine puissance
  delay(100);
  dns.start(53, "*", WiFi.softAPIP());
  server.begin();
  wifiOn = true;
  wifiScreen = true;
  wifiOffPending = false;
  touchWifi();
  Serial.printf("WiFi: %s / %s -> http://%s\n", WIFI_SSID, cfg.wifiPass, WiFi.softAPIP().toString().c_str());
}

static void wifiStop() {
  server.stop();
  dns.stop();
  WiFi.softAPdisconnect(true);
  WiFi.mode(WIFI_OFF);
  wifiOn = false;
  wifiScreen = false;
  wifiOffPending = false;
  Serial.println("WiFi: coupe");
}

static void wifiPoll() {
  if (!wifiOn) return;
  dns.processNextRequest();
  server.handleClient();
  if (WiFi.softAPgetStationNum() > 0) touchWifi();
  uint32_t now = millis();
  if (wifiOffPending && (int32_t)(now - wifiOffAt) >= 0) wifiStop();
  else if (now - wifiLastActivity > cfg.wifiMin * 60000UL) wifiStop();
}

// ============================ BOUTON =====================================
// Avec le WiFi actif, l'ecran WiFi s'insere apres la derniere page.
static void advancePages(int n) {
  while (n-- > 0) {
    if (wifiScreen) { wifiScreen = false; page = 0; }
    else if (wifiOn && page == cfg.nPages - 1) wifiScreen = true;
    else page = (page + 1) % cfg.nPages;
  }
  prefs.putUChar("page", page);
}

static const u8g2_cb_t *ROTATIONS[4] = { U8G2_R0, U8G2_R1, U8G2_R2, U8G2_R3 };

static void rotateScreen() {
  rotation = (rotation + 1) % 4;
  u8g2.setDisplayRotation(ROTATIONS[rotation]);
  prefs.putUChar("rot", rotation);
}

static void handleClicks(uint8_t n) {
  if (n >= GAME_CLICKS) {
    if (vehicleMoving()) gameDeniedUntil = millis() + 2000;   // pas de jeu en roulant
    else jeu::start();
  } else if (n == ROTATE_CLICKS) {
    rotateScreen();
  } else if (n >= WIFI_CLICKS) {
    if (wifiOn) wifiStop();
    else wifiStart();
  } else {
    advancePages(n);
  }
}

static void onLongPress() {
  night = !night;
  u8g2.setContrast(night ? cfg.night : cfg.day);
  prefs.putBool("night", night);
}

// envoi de l'etat du launch au calculateur
static void launchPoll() {
#if LAUNCH_CAN
  static uint32_t lastTx = 0;
  static uint8_t counter = 0;
  uint32_t now = millis();
  if (!canOk || now - lastTx < LAUNCH_TX_MS) return;
  lastTx = now;
  twai_message_t m = {};
  m.identifier = LAUNCH_CAN_ID;
  m.data_length_code = 8;
  m.data[0] = launchArmed ? 1 : 0;
  m.data[1] = counter++;
  twai_transmit(&m, 0);                 // sans attente : si le bus est absent, on n'insiste pas
#endif
}

static void buttonPoll() {
  static bool lastRaw = false, stable = false, longFired = false, launchHeld = false;
  static uint32_t tChange = 0, tPress = 0, tRelease = 0;
  static uint8_t clicks = 0;
  uint32_t now = millis();
  bool raw = digitalRead(PIN_BUTTON) == LOW;

  // pendant le jeu, le bouton est au jeu : pas de mode nuit, pas de changement de page.
  // longFired = true : le relachement qui sort du jeu ne compte pas comme un clic.
  if (jeu::active()) {
    lastRaw = stable = raw;
    tChange = now;
    longFired = true;
    if (launchHeld) { launchHeld = false; launchSet(false); }
    clicks = 0;
    return;
  }

  // fin d'une serie de clics
  if (clicks && !stable && now - tRelease > CLICK_GAP_MS) {
    handleClicks(clicks);
    clicks = 0;
  }

  if (raw != lastRaw) { lastRaw = raw; tChange = now; }

  if (now - tChange < 25 || raw == stable) {      // rebond ou pas de changement
    // 1 clic puis appui maintenu = launch actif TANT QUE le bouton est tenu
    if (LAUNCH_CAN && stable && !longFired && clicks == 1 && now - tPress >= LAUNCH_HOLD_MS) {
      longFired = true;
      launchHeld = true;
      clicks = 0;
      launchSet(true);
    }
    if (stable && !longFired && now - tPress >= LONG_PRESS_MS) {
      longFired = true;
      clicks = 0;
      onLongPress();                                                // appui long seul : mode nuit
    }
    return;
  }

  stable = raw;
  if (stable) { tPress = now; longFired = false; }                  // appui
  else if (launchHeld) { launchHeld = false; launchSet(false); }    // bouton lache : launch coupe
  else if (!longFired) { clicks++; tRelease = now; }                 // relache apres appui court
}

// ============================ DESSIN =====================================
static void fmtValue(char *buf, size_t n, bool ok, float v, uint8_t dec) {
  if (!ok) snprintf(buf, n, "--");
  else snprintf(buf, n, "%.*f", dec, v);
}

static void drawRight(int xRight, int y, const char *s) { u8g2.drawStr(xRight - u8g2.getStrWidth(s), y, s); }
static void drawCentered(int y, const char *s) { u8g2.drawStr((128 - u8g2.getStrWidth(s)) / 2, y, s); }

// Une ligne de 42 px : libelle + unite en haut, grande valeur a droite.
static void drawSigRow(int y, int s) {
  if (s < 0) return;
  const SignalDef &d = cfg.sig[s];
  char buf[16];
  u8g2.setFont(u8g2_font_6x12_tr);
  u8g2.drawStr(2, y + 11, d.label);
  drawRight(126, y + 11, d.unit);
  fmtValue(buf, sizeof buf, valid(s), st[s].v, d.dec);
  u8g2.setFont(u8g2_font_logisoso22_tn);
  drawRight(126, y + 38, buf);
}

// Demi-case en bas de la page regime.
static void drawHalf(int x0, int xRight, int s) {
  if (s < 0) return;
  const SignalDef &d = cfg.sig[s];
  char buf[16];
  u8g2.setFont(u8g2_font_6x12_tr);
  u8g2.drawStr(x0 + 2, 96, d.label);
  if (u8g2.getStrWidth(d.label) + u8g2.getStrWidth(d.unit) + 6 <= xRight - x0) drawRight(xRight, 96, d.unit);
  fmtValue(buf, sizeof buf, valid(s), st[s].v, d.dec);
  u8g2.setFont(u8g2_font_logisoso22_tn);
  drawRight(xRight, 124, buf);
}

static void drawPageRpm(const PageDef &p) {
  int ms = p.s[0] >= 0 ? p.s[0] : cfg.rpmSig;
  bool ok = valid(ms);
  float rpm = ok ? st[ms].v : 0;

  // bargraph
  u8g2.drawFrame(0, 0, 128, 14);
  float r = rpm < 0 ? 0 : (rpm > cfg.rpmMax ? (float)cfg.rpmMax : rpm);
  u8g2.drawBox(2, 2, (int)(r * 124 / cfg.rpmMax), 10);
  int step = cfg.rpmMax > 10000 ? 2000 : 1000;
  for (int r = step; r < cfg.rpmMax; r += step) {
    int x = 2 + (long)r * 124 / cfg.rpmMax;
    u8g2.drawVLine(x, 14, (r / step) % 2 == 0 ? 4 : 2);
  }
  if (cfg.shiftRpm < cfg.rpmMax) u8g2.drawVLine(2 + (long)cfg.shiftRpm * 124 / cfg.rpmMax, 14, 6);

  char buf[16];
  fmtValue(buf, sizeof buf, ok, rpm, ms >= 0 ? cfg.sig[ms].dec : 0);
  u8g2.setFont(u8g2_font_logisoso42_tn);
  drawCentered(66, buf);
  u8g2.setFont(u8g2_font_6x12_tr);
  drawCentered(79, ms >= 0 ? cfg.sig[ms].unit : "");

  u8g2.drawHLine(0, 84, 128);
  u8g2.drawVLine(63, 84, 44);
  drawHalf(0, 60, p.s[1]);
  drawHalf(65, 126, p.s[2]);

  if (ok && rpm >= cfg.shiftRpm && (millis() / 80) % 2) {
    u8g2.setDrawColor(2);
    u8g2.drawBox(0, 0, 128, 128);
    u8g2.setDrawColor(1);
  }
}

static void drawPageRows(const PageDef &p) {
  drawSigRow(0, p.s[0]);
  drawSigRow(43, p.s[1]);
  drawSigRow(86, p.s[2]);
  u8g2.drawHLine(0, 42, 128);
  u8g2.drawHLine(0, 85, 128);
}

static void drawPageBig(const PageDef &p) {
  int s = p.s[0];
  u8g2.setFont(u8g2_font_7x13B_tr);
  if (s < 0) { drawCentered(68, "(vide)"); return; }
  const SignalDef &d = cfg.sig[s];
  drawCentered(14, d.label);
  u8g2.drawHLine(0, 18, 128);
  char buf[16];
  fmtValue(buf, sizeof buf, valid(s), st[s].v, d.dec);
  u8g2.setFont(u8g2_font_logisoso42_tn);
  drawCentered(82, buf);
  u8g2.setFont(u8g2_font_6x12_tr);
  drawCentered(100, d.unit);
}

static const char *canStateName() {
  switch (canStatus.state) {
    case TWAI_STATE_STOPPED:    return "ARRETE";
    case TWAI_STATE_RUNNING:    return "OK";
    case TWAI_STATE_BUS_OFF:    return "BUS OFF";
    case TWAI_STATE_RECOVERING: return "RECUP.";
    default:                    return "?";
  }
}

static void drawPageDiag() {
  char buf[32];
  int okCount = 0;
  for (int s = 0; s < cfg.nSignals; ++s) okCount += valid(s);

  u8g2.setFont(u8g2_font_7x13B_tr);
  drawCentered(12, "DIAG CAN");
  u8g2.drawHLine(0, 15, 128);
  u8g2.setFont(u8g2_font_6x12_tr);
  snprintf(buf, sizeof buf, "Etat: %s %s", canOk ? canStateName() : "ERREUR", (CAN_LISTEN_ONLY && !LAUNCH_CAN) ? "(ecoute)" : "(emet)");
  u8g2.drawStr(2, 30, buf);
  snprintf(buf, sizeof buf, "Bus: %u kbit/s", cfg.bitrate);
  u8g2.drawStr(2, 45, buf);
  snprintf(buf, sizeof buf, "Trames/s: %lu", (unsigned long)canFps);
  u8g2.drawStr(2, 60, buf);
  snprintf(buf, sizeof buf, "Dernier ID: 0x%03lX", (unsigned long)lastCanId);
  u8g2.drawStr(2, 75, buf);
  snprintf(buf, sizeof buf, "Err RX: %lu", (unsigned long)canStatus.rx_error_counter);
  u8g2.drawStr(2, 90, buf);
  snprintf(buf, sizeof buf, "Signaux: %d/%d", okCount, cfg.nSignals);
  u8g2.drawStr(2, 105, buf);
  snprintf(buf, sizeof buf, "WiFi: %s  Nuit: %s", wifiOn ? "oui" : "non", night ? "oui" : "non");
  u8g2.drawStr(2, 120, buf);
}

static void drawWifiScreen() {
  char buf[32];
  u8g2.setFont(u8g2_font_7x13B_tr);
  drawCentered(12, "CONFIG WIFI");
  u8g2.drawHLine(0, 15, 128);
  u8g2.setFont(u8g2_font_6x12_tr);
  u8g2.drawStr(2, 28, "Reseau:");
  u8g2.drawStr(8, 40, WIFI_SSID);
  u8g2.drawStr(2, 54, "Mot de passe:");
  u8g2.drawStr(8, 66, cfg.wifiPass);
  u8g2.drawStr(2, 80, "Adresse:");
  u8g2.drawStr(8, 92, "192.168.4.1");
  uint32_t total = cfg.wifiMin * 60000UL, idle = millis() - wifiLastActivity;
  uint32_t left = idle >= total ? 0 : total - idle;
  snprintf(buf, sizeof buf, "Tel: %d  Fin: %lu min", WiFi.softAPgetStationNum(), (unsigned long)((left + 59999) / 60000));
  u8g2.drawStr(2, 108, buf);
  u8g2.drawStr(2, 124, "5 clics = couper");
}

// Bandeau clignotant en bas si une alarme est active.
static void drawAlarmBanner() {
  if ((millis() / 400) % 2) return;
  for (int s = 0; s < cfg.nSignals; ++s) {
    if (!alarmActive(s)) continue;
    const SignalDef &d = cfg.sig[s];
    char buf[32];
    u8g2.setFont(u8g2_font_7x13B_tr);
    snprintf(buf, sizeof buf, "! %s %.*f %s", d.label, d.dec, st[s].v, d.unit);
    if (u8g2.getStrWidth(buf) > 126) snprintf(buf, sizeof buf, "%s %.*f", d.label, d.dec, st[s].v);
    u8g2.setDrawColor(1);
    u8g2.drawBox(0, 110, 128, 18);
    u8g2.setDrawColor(0);
    drawCentered(124, buf);
    u8g2.setDrawColor(1);
    return;
  }
}

// "WATATA ACTIVE" en gros au milieu tant que le launch est actif (bouton tenu)
static void drawLaunchBanner() {
  if (!launchArmed) return;
  u8g2.setDrawColor(0);
  u8g2.drawBox(6, 36, 116, 52);
  u8g2.setDrawColor(1);
  u8g2.drawFrame(6, 36, 116, 52);
  u8g2.drawFrame(8, 38, 112, 48);
  u8g2.setFont(u8g2_font_10x20_tr);
  drawCentered(58, "WATATA");
  drawCentered(80, "ACTIVE");
}

// ============================ BANDEAU LED ================================
Adafruit_NeoPixel strip(LED_MAX, PIN_LED, NEO_GRB + NEO_KHZ800);
static uint32_t ledTestUntil = 0;

// Facade 1DIN : chaque bandeau est cable avec sa 1re LED cote ecran. On retourne chaque moitie
// juste avant l'envoi, pour que l'index 0 soit le bord gauche et le dernier le bord droit.
// Mettre 0 si les bandeaux sont cables bord gauche -> ecran -> bord droit.
#define LED_BAR_REVERSE 1

static void ledShow() {
#if LED_BAR_REVERSE
  uint8_t *p = strip.getPixels();                 // 3 octets par LED (GRB)
  int n = cfg.led.count, h = n / 2;
  auto swapPx = [&](int a, int b) { for (int k = 0; k < 3; ++k) { uint8_t x = p[3*a + k]; p[3*a + k] = p[3*b + k]; p[3*b + k] = x; } };
  for (int i = 0; i < h / 2; ++i) { swapPx(i, h - 1 - i); swapPx(h + i, 2*h - 1 - i); }
#endif
  strip.show();
}

// couleur de la marche k (0..steps-1) selon les zones
static uint32_t ledZoneColor(int k, int steps) {
  const LedCfg &L = cfg.led;
  float p = (float)(k + 1) / steps;
  if (p <= (float)L.z2 / L.count + 0.001f) return L.c1;
  if (p <= (float)L.z3 / L.count + 0.001f) return L.c2;
  return L.c3;
}

// allume les lit premieres marches selon le mode de remplissage
static void ledFill(int lit) {
  const LedCfg &L = cfg.led;
  int n = L.count, steps = L.mode == LM_OUT ? (n + 1) / 2 : n;
  for (int k = 0; k < lit && k < steps; ++k) {
    uint32_t c = ledZoneColor(k, steps);
    if (L.mode == LM_OUT) { strip.setPixelColor(k, c); strip.setPixelColor(n - 1 - k, c); }
    else strip.setPixelColor(L.mode == LM_RL ? n - 1 - k : k, c);
  }
}

// comme ledFill, mais la marche en cours s'allume progressivement (fondu)
static void ledFillF(float level) {
  const LedCfg &L = cfg.led;
  int n = L.count, steps = L.mode == LM_OUT ? (n + 1) / 2 : n;
  int full = (int)level;
  ledFill(full);
  float f = level - full;
  if (full >= steps || f <= 0.02f) return;
  uint32_t c = ledZoneColor(full, steps);
  c = ((uint32_t)(((c >> 16) & 0xFF) * f) << 16) | ((uint32_t)(((c >> 8) & 0xFF) * f) << 8) | (uint32_t)((c & 0xFF) * f);
  if (L.mode == LM_OUT) { strip.setPixelColor(full, c); strip.setPixelColor(n - 1 - full, c); }
  else strip.setPixelColor(L.mode == LM_RL ? n - 1 - full : full, c);
}

static void ledAll(uint32_t c) {
  for (int i = 0; i < cfg.led.count; ++i) strip.setPixelColor(i, c);
}

static void ledUpdate() {
  static uint32_t last = 0;
  uint32_t now = millis();
  if (now - last < 20) return;
  last = now;
  const LedCfg &L = cfg.led;
  int n = L.count;
  strip.clear();
  strip.setBrightness(night ? L.briNight : L.briDay);

  if ((int32_t)(ledTestUntil - now) > 0) {                         // test depuis la page web
    for (int i = 0; i < n; ++i) strip.setPixelColor(i, strip.ColorHSV((uint16_t)(i * 65536L / n + now * 60)));
  } else if (L.on) {
    bool alarm = false;
    if (L.alarm) for (int s = 0; s < cfg.nSignals && !alarm; ++s) alarm = alarmActive(s);
    int s = L.sig >= 0 ? L.sig : cfg.rpmSig;
    if (alarm) {
      if ((now / 250) % 2) ledAll(L.c3);                            // alarme : rouge clignotant
    } else if (launchArmed) {                                       // launch : 3 LED de chaque cote de l'ecran
      if ((now / LAUNCH_BLINK_MS) % 2) {
        int a = n / 2 - 3 < 0 ? 0 : n / 2 - 3;
        for (int i = a; i < a + 6 && i < n; ++i) strip.setPixelColor(i, LAUNCH_LED_COLOR);
      }
    } else if (valid(s)) {
      float v = st[s].v;
      if (L.flash > 0 && v >= L.flash) {
        if ((now / 60) % 2) ledAll(L.c3);                           // shift : flash rapide
      } else if (L.max > L.min && v > L.min) {
        int steps = L.mode == LM_OUT ? (n + 1) / 2 : n;
        float frac = (v - L.min) / (L.max - L.min);
        if (frac > 1) frac = 1;
        ledFillF(frac * steps);                                     // fondu sur la LED en cours
      }
    }
  }
  ledShow();
}

// petite animation au demarrage
static void ledBoot(uint32_t t) {
  const LedCfg &L = cfg.led;
  strip.clear();
  strip.setBrightness(night ? L.briNight : L.briDay);
  if (L.on && t < 1100) {
    int steps = L.mode == LM_OUT ? (L.count + 1) / 2 : L.count;
    ledFillF(t * steps / 600.0f + 0.3f);
  }
  ledShow();
}

static void render() {
  u8g2.clearBuffer();
  if (wifiScreen) {
    drawWifiScreen();
  } else {
    const PageDef &p = cfg.pages[page];
    switch (p.type) {
      case PT_RPM:  drawPageRpm(p);  break;
      case PT_ROWS: drawPageRows(p); break;
      case PT_BIG:  drawPageBig(p);  break;
      case PT_DIAG: drawPageDiag();  break;
    }
    if (wifiOn && (millis() / 500) % 2) {        // petit temoin WiFi en haut a droite
      u8g2.setDrawColor(2);
      u8g2.drawBox(124, 0, 4, 4);
      u8g2.setDrawColor(1);
    }
  }
  drawLaunchBanner();
  drawAlarmBanner();
  if (millis() < gameDeniedUntil) {                 // 7 clics en roulant
    u8g2.setDrawColor(0);
    u8g2.drawBox(8, 46, 112, 36);
    u8g2.setDrawColor(1);
    u8g2.drawFrame(8, 46, 112, 36);
    u8g2.setFont(u8g2_font_7x13B_tr);
    drawCentered(62, "JEU A L'ARRET");
    u8g2.setFont(u8g2_font_6x12_tr);
    drawCentered(75, "arrete-toi d'abord");
  }
  u8g2.sendBuffer();
}

static const char *ecuName() {
  if (!strcmp(cfg.ecu, "rusefi"))  return "rusEFI";
  if (!strcmp(cfg.ecu, "maxxecu")) return "MaxxECU";
  return "";
}

static void splash() {
  u8g2.clearBuffer();
  u8g2.drawFrame(10, 22, 108, 84);
  u8g2.setFont(u8g2_font_7x13B_tr);
  drawCentered(44, "MINI");
  drawCentered(60, "TIAGDASH");
  u8g2.drawHLine(30, 68, 68);
  const char *ecu = ecuName();
  if (ecu[0]) drawCentered(85, ecu);
  u8g2.setFont(u8g2_font_6x12_tr);
  char buf[20];
  snprintf(buf, sizeof buf, "CAN %uk", cfg.bitrate);
  drawCentered(ecu[0] ? 99 : 88, buf);
  u8g2.sendBuffer();
  uint32_t t0 = millis();
  while (millis() - t0 < 1500) { ledBoot(millis() - t0); delay(15); }
}

// ============================ SETUP / LOOP ===============================
void setup() {
  Serial.begin(115200);
  pinMode(PIN_BUTTON, INPUT_PULLUP);
  WiFi.mode(WIFI_OFF);

  prefs.begin("tiagdash", false);
  page  = prefs.getUChar("page", 0);
  night = prefs.getBool("night", false);
  rotation = prefs.getUChar("rot", 0) % 4;

  u8g2.setBusClock(I2C_CLOCK);
  u8g2.begin();
  if (rotation) u8g2.setDisplayRotation(ROTATIONS[rotation]);
#if DISPLAY_ROW_OFFSET >= 0
  u8g2.sendF("ca", 0xD3, DISPLAY_ROW_OFFSET);   // SH1107 : decalage vertical de l'affichage
#endif

  fsOk = LittleFS.begin(true);
  if (!fsOk) Serial.println("LittleFS indisponible : config non sauvegardee");
  loadConfig();
  strip.begin();
  jeu::begin(u8g2, strip, cfg.led.count);
  splash();

  server.on("/", HTTP_GET, handleRoot);
  server.on("/api/config", HTTP_GET, handleGetConfig);
  server.on("/api/config", HTTP_POST, handlePostConfig);
  server.on("/api/default", HTTP_POST, handleDefault);
  server.on("/api/live", HTTP_GET, handleLive);
  server.on("/api/off", HTTP_POST, handleOff);
  registerOsChecks();
  server.onNotFound(handleNotFound);

  canOk = canBegin();
  fpsWindowStart = millis();
}

void loop() {
  canPoll();
  buttonPoll();
  launchPoll();
  wifiPoll();
  if (jeu::active()) {                              // le jeu prend l'ecran, le bandeau et le bouton
    jeu::loop(digitalRead(PIN_BUTTON) == LOW);
    return;
  }
  ledUpdate();

  uint32_t now = millis();
  if (now - fpsWindowStart >= 1000) {
    canFps = canFrameCount;
    canFrameCount = 0;
    fpsWindowStart = now;
  }

  static uint32_t lastFrame = 0;
  if (now - lastFrame >= FRAME_MS) {
    lastFrame = now;
    render();
  }
}
