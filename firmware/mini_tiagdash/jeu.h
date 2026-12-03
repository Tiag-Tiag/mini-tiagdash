// Jeu "Tiag Shift" integre au Mini TiagDash (course de dragster 402 m a un bouton).
// Lance depuis le dash par 7 clics rapides (a l'arret).
#pragma once
#include <U8g2lib.h>
#include <Adafruit_NeoPixel.h>

namespace jeu {
  // a appeler une fois dans setup(), avec l'ecran et le bandeau du dash
  void begin(U8G2 &display, Adafruit_NeoPixel &leds, int ledCount);
  // demarre le jeu (ecran titre)
  void start();
  // true tant que le jeu tourne (le dash ne dessine plus rien pendant ce temps)
  bool active();
  // a appeler a chaque tour de loop() pendant que le jeu tourne
  // buttonDown = etat brut du bouton (true = appuye)
  void loop(bool buttonDown);
}
