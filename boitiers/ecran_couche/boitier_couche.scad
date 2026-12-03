// =====================================================================
//  Boitier Mini TiagDash  -  version ECRAN COUCHE (ultra compact)
//  OLED SH1107 1.5" (PCB 34 x 47) couche a 90 deg + bandeau 8 LED au-dessus,
//  sans diffuseur (les LED affleurent dans leurs fenetres), ESP32-C3 SuperMini
//  et module CAN SN65HVD230 Waveshare a l'arriere, bouton deporte sur fil.
//
//  2 pieces qui se clipsent : COQUE (face avant + parois) et COUVERCLE (dos).
//  - bandeau LED : 2 pions a epaulement (cotes de ton support "Neopixel Stick Bar 8")
//  - ecran : 4 appuis + 4 cales laterales, plaque par 4 colonnes du couvercle
//  - C3 et CAN : clipses sur le couvercle (crochets souples), USB-C par le bas
//  - Logiciel : mettre l'affichage a 90 deg (3 clics, ou DISPLAY_ROTATION U8G2_R1)
//
//  STL : part = "coque", "couvercle", "test_led", "test_ecran", F6 puis F7.
//  Impression : coque face avant sur le plateau, couvercle plaque sur le plateau.
// =====================================================================

part = "assembly";   // "assembly", "coque", "couvercle", "print", "test_led", "test_ecran"

// ---------------- jeux et epaisseurs ----------------
clr    = 0.3;    // jeu autour du PCB de l'ecran
wall   = 1.6;
front  = 1.6;
lid_t  = 1.6;
depth  = 14;     // ecran + C3, au plus juste
r_out  = 3.0;
front_ch = 1.2;  // chanfrein du bord avant
back_ch  = 1.0;
win_ch   = 1.5;  // chanfrein de la fenetre de l'ecran
engrave_d = 0.5;
font_b = "Liberation Sans:style=Bold";
font_r = "Liberation Sans";
logo   = "TIAGDASH";

// ---------------- ecran OLED (cotes du module debout, comme sur son plan) ----------------
pcb_w = 34;  pcb_h = 47;  pcb_t = 1.6;  glass_t = 1.5;
va = 28.86;  va_x = 2.57;  va_y = 5.90;           // zone visible depuis le coin haut gauche
glass_x = 0.1;  glass_y = 5.0;  glass_w = 33.8;  glass_h = 36.5;
hole_in = 2.6;
oled_back = 3.0;
// couche a 90 deg : le haut du module (connecteur) part a GAUCHE

// ---------------- bandeau LED (cotes de ton support Base + Top) ----------------
led_pk_w = 56.98;  led_pk_h = 12.28;     // emplacement du PCB
led_pin_d = 1.76;  led_pin_dx = 13.97;   // pions, demi-entraxe (27.94)
led_pin_y = 9.49;                        // pions depuis le bord haut de l'emplacement
led_pin_sh = 3.0;                        // epaulement autour des pions (le PCB se pose dessus)
led_raise = 0.8;                         // PCB a 0.8 mm de la facade (laisse la place aux petits composants)
led_t = 1.6;  led_n = 8;  led_pitch = 7.112;  led_pin_to_led = 4.84;
led_win = 6.27;                          // fenetres comme sur ton couvercle
led_pocket_clr = 0.2;  led_pocket_wall = 0.6;

// ---------------- ESP32-C3 / CAN ----------------
c3_w = 18.0;  c3_l = 22.5;  c3_t = 1.0;  c3_raise = 1.5;
usb_rw = 9.2;  usb_rh = 3.4;  usb_over = 0.8;  plug_w = 12.5;  plug_h = 7.0;
c3_x = 30.5;                     // bord gauche du C3 (interieur)
can_w = 23.24;  can_h = 10.24;  can_t = 1.6;  can_pins = 3.68;  can_raise = 1.5;
can_x = 16 + can_pins;           // bord gauche du PCB CAN (interieur)
can_y = 13.5;                    // bord haut du PCB CAN (interieur)

// ---------------- cable, clips, crochets ----------------
cable_w = 7;  cable_h = 3;  cable_x = 46;      // sortie de cable (paroi du haut), centre depuis la gauche de l'interieur
tab_w = 6;  tab_t = 1.2;  tab_len = 5.5;  hook = 0.6;
tab_y = [18, 40];                              // depuis le haut de l'interieur
hk_w = 3;  hk_t = 1.0;  hk_lip = 0.45;  hk_gap = 0.35;  hk_up = 0.25;  hk_lead = 1.4;

// ======================= valeurs calculees =======================
$fn = 48;
led_w = led_pk_w - 2*led_pocket_clr;  led_h = led_pk_h - 2*led_pocket_clr;
led_zone = led_pk_h + 0.2 + led_pocket_wall + 0.3;   // bande du haut
iw = led_pk_w + 0.2;                                 // la largeur est celle du bandeau
ih = led_zone + pcb_w + 2*clr;                       // ecran couche : 34 de haut
ow = iw + 2*wall;  oh = ih + 2*wall;  S = depth;
function ix(x) = wall + x;
function iy(y) = wall + y;
// ecran couche : coin haut gauche du PCB (dans la boite), zone visible centree en largeur
mx0 = ow/2 - (va_y + va/2);
my0 = iy(led_zone + clr);
function P(xl, yl) = [mx0 + yl, my0 + (pcb_w - xl)];  // coordonnees du module debout -> boite
holes = [P(hole_in, hole_in), P(pcb_w - hole_in, hole_in), P(hole_in, pcb_h - hole_in), P(pcb_w - hole_in, pcb_h - hole_in)];
va_x0 = mx0 + va_y;  va_y0 = my0 + (pcb_w - va_x - va);   // zone visible dans la boite
z_pcb_back = front + glass_t + pcb_t;
// bandeau
led_x0 = ix((iw - led_w) / 2);  led_y0 = iy(0.2 + led_pocket_clr);
led_front = front + led_raise;  led_back = led_front + led_t;
function led_cx(i) = led_x0 + led_w/2 + (i - (led_n - 1)/2) * led_pitch;
led_pin_cy = led_y0 - led_pocket_clr + led_pin_y;
led_wy = led_pin_cy - led_pin_to_led;
// C3
c3_x0 = ix(c3_x);  c3_cx = c3_x0 + c3_w/2;
c3_y1 = iy(ih) - 0.1;  c3_y0 = c3_y1 - c3_l;
c3_top = S - c3_raise - c3_t;  usb_z = c3_top - usb_rh/2 + 0.1;
// CAN
can_x0 = ix(can_x);  can_y0 = iy(can_y);  can_top = S - can_raise - can_t;
// Axes : x vers la droite, y vers le bas, z vers l'arriere (vu de face).

module rbox(w, h, d, r) { linear_extrude(d) offset(r = r) offset(delta = -r) square([w, h]); }

module board_hook(ex, ey, ang, ztop, w = hk_w) {
  zl = ztop - hk_up;
  translate([ex, ey, 0]) rotate([0, 0, ang]) {
    translate([-hk_gap - hk_t, -w/2, zl - hk_lead]) cube([hk_t, w, S - zl + hk_lead + 0.01]);
    hull() {
      translate([-hk_gap - 0.01, -w/2, zl - 0.4]) cube([hk_lip + hk_gap + 0.01, w, 0.4]);
      translate([-hk_gap - 0.01, -w/2, zl - hk_lead]) cube([0.01, w, 0.01]);
    }
  }
}

module outer_shell() {
  hull() {
    translate([front_ch, front_ch, 0]) rbox(ow - 2*front_ch, oh - 2*front_ch, 0.01, r_out - front_ch);
    translate([0, 0, front_ch]) rbox(ow, oh, S - front_ch, r_out);
  }
}

// ============================ COQUE ============================
module coque() {
  difference() {
    union() {
      difference() {
        outer_shell();
        translate([wall, wall, front]) rbox(iw, ih, S, 0.8);
      }
      // ecran : appuis sous les 4 trous + cales gauche/droite
      for (h = holes) translate([h[0], h[1], front - 0.01]) cylinder(d = 4.4, h = glass_t + 0.01);
      for (sx = [0, 1]) for (yy = [my0 + 8, my0 + 20])
        translate([sx == 0 ? mx0 - 0.2 - 1.2 : mx0 + pcb_h + 0.2, yy, front - 0.01]) cube([1.2, 6, z_pcb_back + 1.5 - front + 0.01]);
      // bandeau LED : pions a epaulement + cadre (cotes gauche, droite, bas ; le haut est la paroi)
      for (dx = [-1, 1]) translate([led_x0 + led_w/2 + dx*led_pin_dx, led_pin_cy, front - 0.01]) {
        cylinder(d = led_pin_sh, h = led_raise + 0.01);
        cylinder(d = led_pin_d, h = led_raise + led_t + 1.5 + 0.01);
      }
      translate([0, 0, front - 0.01]) difference() {
        translate([led_x0 - led_pocket_clr - led_pocket_wall, led_y0 - led_pocket_clr - led_pocket_wall, 0])
          cube([led_w + 2*(led_pocket_clr + led_pocket_wall), led_h + 2*(led_pocket_clr + led_pocket_wall), led_back - 0.6 - front + 0.01]);
        translate([led_x0 - led_pocket_clr, led_y0 - led_pocket_clr, -1]) cube([led_w + 2*led_pocket_clr, led_h + 2*led_pocket_clr, 50]);
      }
    }
    // fenetre ecran chanfreinee
    hull() {
      translate([va_x0, va_y0, front - 0.01]) cube([va, va, 0.02]);
      translate([va_x0 - win_ch, va_y0 - win_ch, -0.01]) cube([va + 2*win_ch, va + 2*win_ch, 0.02]);
    }
    // fenetres des LED (les LED se voient directement)
    for (i = [0 : led_n - 1]) translate([led_cx(i) - led_win/2, led_wy - led_win/2, -1]) cube([led_win, led_win, front + 2]);
    // USB-C (paroi du bas)
    translate([c3_cx - usb_rw/2, oh - wall - 0.01, usb_z - usb_rh/2]) cube([usb_rw, usb_over + 0.01, S]);
    hull() for (dx = [-1, 1])
      translate([c3_cx + dx*(plug_w/2 - plug_h/2), oh - wall + usb_over, usb_z]) rotate([-90, 0, 0]) cylinder(d = plug_h, h = wall);
    // sortie de cable 7 x 3 (paroi du haut, fermee par le couvercle)
    translate([ix(cable_x) - cable_w/2, -1, S - cable_h]) cube([cable_w, wall + 2, cable_h + 1]);
    // fenetres des clips
    for (x = [-1, ow - wall - 1]) for (ty = tab_y)
      translate([x, iy(ty) - tab_w/2 - 0.2, S - tab_len - 0.2]) cube([wall + 2, tab_w + 0.4, tab_len - 3.2 + 0.2]);
  }
}

// ========================== COUVERCLE ==========================
module lid_plate() {
  difference() {
    hull() {
      translate([0, 0, S]) rbox(ow, oh, lid_t - back_ch, r_out);
      translate([back_ch, back_ch, S + lid_t - 0.01]) rbox(ow - 2*back_ch, oh - 2*back_ch, 0.01, r_out - back_ch);
    }
    translate([ow/2, oh/2, S + lid_t - engrave_d]) linear_extrude(engrave_d + 0.01) rotate([0, 0, 180]) {
      translate([0, 4]) text("MINI", size = 2.8, font = font_r, halign = "center", valign = "center", spacing = 1.3);
      translate([0, -2]) text(logo, size = 4.4, font = font_b, halign = "center", valign = "center");
    }
  }
}

module couvercle() {
  lid_plate();
  for (side = [0, 1]) for (ty = tab_y) {
    x = side == 0 ? wall + 0.15 : ow - wall - 0.15 - tab_t;
    y0 = iy(ty) - tab_w/2;
    translate([x, y0, S - tab_len]) cube([tab_t, tab_w, tab_len + 0.01]);
    hx = side == 0 ? x - hook : x + tab_t;
    hull() {
      translate([hx, y0, S - 4.6]) cube([hook, tab_w, 1.2]);
      translate([side == 0 ? x - 0.01 : x + tab_t, y0, S - tab_len]) cube([0.01, tab_w, 0.01]);
    }
  }
  // colonnes : bandeau LED et ecran
  for (dx = [-1, 1]) translate([led_x0 + led_w/2 + dx*led_pitch*1.5, led_y0 + led_h/2 - 0.5, led_back]) cylinder(d = 3.6, h = S - led_back + 0.01);
  for (h = holes) translate([h[0], h[1], z_pcb_back]) cylinder(d = 4.4, h = S - z_pcb_back + 0.01);
  // ESP32-C3
  translate([c3_cx - 3, c3_y0 + 1, S - c3_raise]) cube([6, c3_l - 2, c3_raise + 0.01]);
  translate([c3_cx - 3.4, c3_y0 - 1.5, c3_top - 0.5]) cube([6.8, 1.2, S - c3_top + 0.51]);
  for (s = [-1, 1]) {
    board_hook(c3_cx + s*5.2, c3_y0, 90, c3_top, 2.4);
    translate([c3_cx + s*(c3_w/2 + 0.35) + (s < 0 ? -1.2 : 0), c3_y1 - 6, c3_top - 0.5]) cube([1.2, 6, S - c3_top + 0.51]);
  }
  // module CAN
  translate([can_x0 + 6, can_y0 + 2.5, S - can_raise]) cube([12, can_h - 5, can_raise + 0.01]);
  translate([can_x0 + can_w + 0.35, can_y0 + can_h/2 - 2, can_top - 0.5]) cube([1.2, 4, S - can_top + 0.51]);
  for (hx = [can_x0 + 5, can_x0 + 18]) board_hook(hx, can_y0, 90, can_top);
  for (hx = [can_x0 + 4, can_x0 + 9]) board_hook(hx, can_y0 + can_h, -90, can_top);
}

// ============================ SORTIE ============================
if (part == "coque") coque();
else if (part == "couvercle") translate([0, oh, S + lid_t]) rotate([180, 0, 0]) couvercle();
else if (part == "test_led") intersection() { coque(); translate([-1, -1, -1]) cube([ow + 2, led_y0 + led_h + 2, led_back + 2.6]); }
else if (part == "test_ecran") intersection() { coque(); translate([-1, my0 - 1.5, -1]) cube([ow + 2, pcb_w + 3, z_pcb_back + 2.6]); }
else if (part == "print") {
  coque();
  translate([ow + 6, oh, S + lid_t]) rotate([180, 0, 0]) couvercle();
} else if (part == "assembly") {
  color("#2b3a55") coque();
  color("#c9d3e6", 0.9) translate([0, 0, 4]) couvercle();
}
