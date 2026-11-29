// Jeu "Tiag Shift" integre au Mini TiagDash : meme logique que le projet tiag_shift.
//
//  - Ecran titre : clic = course. Appui long 1,5 s puis relacher = retour au dash.
//    Appui long 5 s = effacer le record.
//  - Depart : MAINTIENS le bouton, les feux orange s'allument... LACHE au vert.
//  - Course : chaque clic passe la vitesse ; passe quand le bandeau clignote en bleu.
//  - Resultat : clic = rejouer, appui long = retour au dash.

#include "jeu.h"
#include <Arduino.h>
#include <Preferences.h>
#include <math.h>

namespace jeu {

static U8G2 *d = nullptr;
static Adafruit_NeoPixel *strip = nullptr;
static int ledN = 8;
static Preferences prefs;
static bool running = false;

// ============================ PHYSIQUE ===================================
static const float TRACK = 402.3f;
static const int   GEARS = 6;
static const float GEAR_ACC[GEARS]   = {11.0f, 7.2f, 5.0f, 3.8f, 3.0f, 2.5f};
static const float RPM_PER_MS[GEARS] = {443, 266, 190, 148, 124, 107};
static const float RPM_LIMIT = 7500, RPM_LAUNCH = 4000, SHIFT_TIME = 0.25f, DRAG = 0.00035f;
static const float PERFECT_LO = 7000, GOOD_LO = 6300, LED_LO = 4000;
static const float DT = 0.01f;
static const uint32_t QUIT_MS = 1500, RESET_MS = 5000;

static float torqueAt(float rpm) {
  static const float R[] = {1000, 3000, 5500, 7000, 7500};
  static const float T[] = {0.40f, 0.55f, 0.90f, 1.00f, 0.92f};
  if (rpm <= R[0]) return T[0];
  for (int i = 1; i < 5; ++i)
    if (rpm <= R[i]) return T[i - 1] + (T[i] - T[i - 1]) * (rpm - R[i - 1]) / (R[i] - R[i - 1]);
  return T[4];
}
static float rivalET(int lvl) { return fmaxf(12.4f, 14.0f - 0.3f * (lvl - 1)); }
static float rivalDist(float t, float et) { return t <= 0 ? 0 : TRACK * powf(t / et, 1.75f); }

// ============================ ETAT =======================================
enum GameState { ST_TITLE, ST_STAGE, ST_RACE, ST_RESULT };
static GameState state = ST_TITLE;
static int   level = 1;
static float bestET = 0;

struct Race {
  float t, v, x, rpm, reaction, topSpeed, limiterTime, shiftLeft, rivalEt, et;
  int   gear;
  bool  falseStart, won, newRecord;
  uint8_t perfect, good, early, limiter;
};
static Race R;

static const char *msg = "";
static uint32_t msgUntil = 0, greenAt = 0, stateAt = 0, lastStep = 0, lastFrame = 0, lastLed = 0;
static bool staged = false, resetDone = false;

// ============================ BOUTON =====================================
static bool btnDown = false, evPress = false, evRelease = false;
static uint32_t pressAt = 0, releaseAt = 0, heldMs = 0;

static void buttonPoll(bool raw) {
  static bool lastRaw = false;
  static uint32_t changeAt = 0;
  uint32_t now = millis();
  if (raw != lastRaw) { lastRaw = raw; changeAt = now; }
  if (raw != btnDown && now - changeAt >= 12) {
    btnDown = raw;
    if (raw) { evPress = true; pressAt = changeAt; }
    else { evRelease = true; releaseAt = changeAt; heldMs = releaseAt - pressAt; }
  }
}

// ============================ DESSIN =====================================
static void drawCentered(int y, const char *s) { d->drawStr((128 - d->getStrWidth(s)) / 2, y, s); }
static void drawRight(int xr, int y, const char *s) { d->drawStr(xr - d->getStrWidth(s), y, s); }

static void drawCar(int x, int y, bool filled) {
  if (filled) d->drawBox(x, y, 11, 4); else d->drawFrame(x, y, 11, 4);
  d->drawBox(x + 3, y - 2, 5, 2);
  d->drawDisc(x + 2, y + 4, 1);
  d->drawDisc(x + 8, y + 4, 1);
}

static void drawLongPressHint() {
  uint32_t h = millis() - pressAt;
  d->setFont(u8g2_font_6x12_tr);
  if (h > RESET_MS) drawCentered(124, "Record efface");
  else if (h > QUIT_MS) drawCentered(124, "Relache : retour dash");
}

static void drawTitle() {
  char buf[32];
  d->setFont(u8g2_font_7x13B_tr);
  drawCentered(16, "TIAG");
  d->setFont(u8g2_font_logisoso24_tr);
  drawCentered(46, "SHIFT");
  d->setFont(u8g2_font_6x12_tr);
  drawCentered(60, "drag race 402 m");
  d->drawHLine(14, 66, 100);
  snprintf(buf, sizeof buf, "Niveau %d", level);
  drawCentered(82, buf);
  if (bestET > 0) snprintf(buf, sizeof buf, "Record %.2f s", bestET);
  else snprintf(buf, sizeof buf, "Pas encore de record");
  drawCentered(96, buf);
  if (btnDown && millis() - pressAt > QUIT_MS) drawLongPressHint();
  else {
    if ((millis() / 500) % 2) drawCentered(112, "Clic : jouer");
    drawCentered(126, "Appui long : quitter");
  }
}

static void drawStage() {
  char buf[32];
  d->setFont(u8g2_font_6x12_tr);
  snprintf(buf, sizeof buf, "Niv %d  adv %.2f s", level, rivalET(level));
  drawCentered(10, buf);
  uint32_t now = millis();
  bool green = staged && now >= greenAt;
  int lit = 0;
  if (staged && !green) { uint32_t a1 = greenAt - 1200; lit = now < a1 ? 0 : 1 + (now - a1) / 400; }
  for (int row = 0; row < 4; ++row) {
    int y = 26 + row * 18;
    bool on = row < 3 ? (!green && lit > row) : green;
    for (int s = 0; s < 2; ++s) {
      int x = s ? 80 : 48;
      if (on) d->drawDisc(x, y, 7); else d->drawCircle(x, y, 7);
    }
  }
  if (!staged) {
    d->setFont(u8g2_font_6x12_tr);
    if ((now / 500) % 2) drawCentered(108, "MAINTIENS le bouton");
    drawCentered(122, "pour te placer");
  } else {
    d->setFont(u8g2_font_7x13B_tr);
    drawCentered(118, green ? "GO GO GO !" : "Lache au VERT !");
  }
}

static void drawRace() {
  char buf[24];
  for (int y = 0; y < 26; y += 2) d->drawPixel(122, y);
  d->drawHLine(0, 13, 120);
  float rx = rivalDist(R.t, R.rivalEt);
  drawCar(1 + (int)(fminf(rx, TRACK) / TRACK * 110), 6, false);
  drawCar(1 + (int)(fminf(R.x, TRACK) / TRACK * 110), 19, true);
  d->drawHLine(0, 27, 128);
  d->setFont(u8g2_font_logisoso42_tn);
  snprintf(buf, sizeof buf, "%d", R.gear + 1);
  d->drawStr(4, 79, buf);
  d->setFont(u8g2_font_5x7_tr);
  d->drawStr(4, 35, "RAPPORT");
  d->setFont(u8g2_font_logisoso22_tn);
  snprintf(buf, sizeof buf, "%d", (int)(R.rpm / 10) * 10);
  drawRight(126, 56, buf);
  d->setFont(u8g2_font_5x7_tr);
  drawRight(126, 64, "tr/min");
  d->setFont(u8g2_font_6x12_tr);
  snprintf(buf, sizeof buf, "%d km/h", (int)(R.v * 3.6f));
  drawRight(126, 77, buf);
  d->drawFrame(0, 82, 128, 9);
  d->drawBox(1, 83, (int)(fminf(R.rpm, 8000) / 8000 * 126), 7);
  int xr = 1 + (int)(PERFECT_LO / 8000 * 126);
  d->setDrawColor(2);
  for (int x = xr; x < 127; x += 3) d->drawVLine(x, 83, 7);
  d->setDrawColor(1);
  if (millis() < msgUntil) { d->setFont(u8g2_font_7x13B_tr); drawCentered(107, msg); }
  d->setFont(u8g2_font_6x12_tr);
  snprintf(buf, sizeof buf, "%.2f s", fmaxf(0, R.t - R.reaction));
  d->drawStr(0, 127, buf);
  snprintf(buf, sizeof buf, "%d m", (int)fminf(R.x, TRACK));
  drawRight(127, 127, buf);
}

static void drawResult() {
  char buf[32];
  d->setFont(u8g2_font_7x13B_tr);
  if (R.falseStart) {
    drawCentered(30, "FAUX DEPART");
    d->setFont(u8g2_font_6x12_tr);
    drawCentered(58, "Tu as lache le bouton");
    drawCentered(72, "avant le vert !");
  } else {
    drawCentered(13, R.won ? "VICTOIRE !" : "PERDU...");
    d->drawHLine(0, 17, 128);
    d->setFont(u8g2_font_6x12_tr);
    snprintf(buf, sizeof buf, "Temps     %.2f s", R.et);                 d->drawStr(2, 30, buf);
    snprintf(buf, sizeof buf, "Reaction  %.3f s", R.reaction);           d->drawStr(2, 42, buf);
    snprintf(buf, sizeof buf, "Vitesse   %d km/h", (int)(R.topSpeed * 3.6f)); d->drawStr(2, 54, buf);
    snprintf(buf, sizeof buf, "Adversaire %.2f s", R.rivalEt);           d->drawStr(2, 66, buf);
    snprintf(buf, sizeof buf, "Parfait %d  Bien %d", R.perfect, R.good); d->drawStr(2, 80, buf);
    snprintf(buf, sizeof buf, "Tot %d  Rupteur %d", R.early, R.limiter); d->drawStr(2, 92, buf);
    if (R.newRecord) {
      d->drawBox(0, 97, 128, 13);
      d->setDrawColor(0);
      drawCentered(107, "NOUVEAU RECORD !");
      d->setDrawColor(1);
    } else {
      snprintf(buf, sizeof buf, "Record %.2f s", bestET);
      drawCentered(107, buf);
    }
  }
  d->setFont(u8g2_font_6x12_tr);
  if (btnDown && millis() - pressAt > QUIT_MS) drawCentered(124, "Relache : retour dash");
  else if ((millis() / 500) % 2 && millis() - stateAt > 800) drawCentered(124, "Clic : rejouer");
}

// ============================ LED ========================================
static uint32_t col(uint8_t r, uint8_t g, uint8_t b) { return strip->Color(r, g, b); }

static void ledUpdate() {
  uint32_t now = millis();
  strip->clear();
  if (state == ST_TITLE) {
    int p = (now / 120) % (2 * ledN - 2);
    strip->setPixelColor(p < ledN ? p : 2 * ledN - 2 - p, col(0, 160, 255));
  } else if (state == ST_STAGE) {
    if (!staged) {
      if ((now / 400) % 2) { strip->setPixelColor(0, col(0, 0, 200)); strip->setPixelColor(ledN - 1, col(0, 0, 200)); }
    } else if (now >= greenAt) {
      for (int i = 0; i < ledN; ++i) strip->setPixelColor(i, col(0, 255, 0));
    } else {
      uint32_t a1 = greenAt - 1200;
      int lit = now < a1 ? 0 : 1 + (now - a1) / 400;
      for (int k = 0; k < lit && k < 3; ++k) { strip->setPixelColor(k, col(255, 120, 0)); strip->setPixelColor(ledN - 1 - k, col(255, 120, 0)); }
      strip->setPixelColor(ledN / 2 - 1, col(0, 0, 120)); strip->setPixelColor(ledN / 2, col(0, 0, 120));
    }
  } else if (state == ST_RACE) {
    if (R.rpm >= RPM_LIMIT - 1) {
      if ((now / 40) % 2) for (int i = 0; i < ledN; ++i) strip->setPixelColor(i, col(255, 0, 0));
    } else if (R.rpm >= PERFECT_LO && R.gear < GEARS - 1 && R.shiftLeft <= 0) {
      if ((now / 60) % 2) for (int i = 0; i < ledN; ++i) strip->setPixelColor(i, col(0, 80, 255));
    } else {
      float f = (R.rpm - LED_LO) / (PERFECT_LO - LED_LO);
      int n = (int)ceilf(fmaxf(0, fminf(1, f)) * ledN);
      for (int i = 0; i < n; ++i)
        strip->setPixelColor(i, i < ledN / 2 ? col(0, 255, 0) : i < ledN * 3 / 4 ? col(255, 170, 0) : col(255, 0, 0));
    }
  } else if (state == ST_RESULT) {
    if (R.won) { int i = (now / 70) % ledN; strip->setPixelColor(i, col(0, 255, 0)); strip->setPixelColor((i + ledN / 2) % ledN, col(0, 255, 0)); }
    else if ((now / 300) % 2) for (int i = 0; i < ledN; ++i) strip->setPixelColor(i, col(255, 0, 0));
  }
  strip->show();
}

// ============================ LOGIQUE ====================================
static void setMsg(const char *m) { msg = m; msgUntil = millis() + 700; }
static void goState(GameState s) { state = s; stateAt = millis(); }
static void startStage() { staged = false; goState(ST_STAGE); }

static void startRace(float reaction) {
  memset(&R, 0, sizeof R);
  R.reaction = reaction;
  R.t = reaction;
  R.rpm = RPM_LAUNCH;
  R.rivalEt = rivalET(level);
  lastStep = millis();
  goState(ST_RACE);
}

static void finishRace() {
  R.et = R.t - R.reaction;
  R.won = R.t < R.rivalEt;
  if (bestET == 0 || R.et < bestET) { bestET = R.et; R.newRecord = true; prefs.putFloat("best", bestET); }
  if (R.won) { level++; prefs.putInt("level", level); }
  goState(ST_RESULT);
}

static void shiftUp() {
  if (R.gear >= GEARS - 1 || R.shiftLeft > 0) return;
  if (R.limiterTime > 0.15f)       { setMsg("RUPTEUR !"); R.limiter++; }
  else if (R.rpm >= PERFECT_LO)    { setMsg("PARFAIT !"); R.perfect++; }
  else if (R.rpm >= GOOD_LO)       { setMsg("BIEN");      R.good++; }
  else                             { setMsg("TROP TOT");  R.early++; }
  R.gear++;
  R.shiftLeft = SHIFT_TIME;
  R.limiterTime = 0;
}

static void raceStep() {
  R.t += DT;
  float rpmWheel = R.v * RPM_PER_MS[R.gear];
  float acc = 0;
  if (R.shiftLeft > 0) {
    R.shiftLeft -= DT;
    R.rpm = fmaxf(rpmWheel, 1000);
  } else {
    R.rpm = (R.gear == 0 && rpmWheel < RPM_LAUNCH) ? RPM_LAUNCH : rpmWheel;
    if (R.rpm >= RPM_LIMIT) { R.rpm = RPM_LIMIT; R.limiterTime += DT; }
    else acc = torqueAt(R.rpm) * GEAR_ACC[R.gear];
  }
  acc -= DRAG * R.v * R.v;
  R.v = fmaxf(0, R.v + acc * DT);
  R.x += R.v * DT;
  if (R.v > R.topSpeed) R.topSpeed = R.v;
  if (R.x >= TRACK) finishRace();
}

static void update() {
  uint32_t now = millis();
  bool press = evPress, release = evRelease;
  evPress = evRelease = false;

  switch (state) {
    case ST_TITLE:
      if (btnDown && now - pressAt > RESET_MS && !resetDone) {
        bestET = 0; level = 1; prefs.putFloat("best", 0); prefs.putInt("level", 1);
        resetDone = true;
      }
      if (release) {
        if (resetDone) resetDone = false;
        else if (heldMs > QUIT_MS) running = false;      // retour au dash
        else startStage();
      }
      break;

    case ST_STAGE:
      if (!staged && press) {
        staged = true;
        greenAt = now + 1200 + random(600, 1800);
      } else if (staged && release) {
        if ((int32_t)(releaseAt - greenAt) < 0) { memset(&R, 0, sizeof R); R.falseStart = true; goState(ST_RESULT); }
        else startRace((releaseAt - greenAt) / 1000.0f);
      } else if (staged && btnDown && now > greenAt + 2000) {
        startRace(2.0f);
      }
      break;

    case ST_RACE:
      if (press) shiftUp();
      if (now - lastStep > 100) lastStep = now - 10;
      while (now - lastStep >= 10 && state == ST_RACE) { lastStep += 10; raceStep(); }
      break;

    case ST_RESULT:
      if (release && now - stateAt > 800) {
        if (heldMs > QUIT_MS) running = false;           // retour au dash
        else startStage();
      }
      break;
  }
}

static void render() {
  d->clearBuffer();
  switch (state) {
    case ST_TITLE:  drawTitle();  break;
    case ST_STAGE:  drawStage();  break;
    case ST_RACE:   drawRace();   break;
    case ST_RESULT: drawResult(); break;
  }
  d->sendBuffer();
}

// ============================ API ========================================
void begin(U8G2 &display, Adafruit_NeoPixel &leds, int ledCount) {
  d = &display;
  strip = &leds;
  ledN = ledCount < 2 ? 8 : ledCount;
  prefs.begin("tiagshift", false);
  bestET = prefs.getFloat("best", 0);
  level = prefs.getInt("level", 1);
  randomSeed(esp_random());
}

void start() {
  running = true;
  bestET = 0;                     // record remis a zero a chaque lancement du jeu
  level = 1;                      // et on repart du premier niveau
  btnDown = evPress = evRelease = false;
  resetDone = false;
  goState(ST_TITLE);
}

bool active() { return running; }

void loop(bool buttonDown) {
  if (!running) return;
  buttonPoll(buttonDown);
  update();
  if (!running) { strip->clear(); strip->show(); return; }
  uint32_t now = millis();
  if (now - lastLed >= 20) { lastLed = now; ledUpdate(); }
  if (now - lastFrame >= 33) { lastFrame = now; render(); }
}

}  // namespace jeu
