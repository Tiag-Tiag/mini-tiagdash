// =====================================================================
//  Boitier Mini TiagDash  (v8 compact : bouton deporte sur fil, bandeau 8 LED sur pions)
//  OLED SH1107 1.5" (PCB 34 x 47) + ESP32-C3 SuperMini (18 x 22.5)
//  + module SN65HVD230 Waveshare (23.24 x 10.24) + bouton a visser M7
//  + bandeau 8 LED WS2812 (54 x 10) au-dessus de l'ecran, derriere un DIFFUSEUR
//    (3e piece, a imprimer en blanc ou translucide). Le bandeau se colle dans son emplacement.
//
//  2 pieces qui se clipsent : COQUE (face avant + parois) et COUVERCLE (dos).
//  - le C3 et le module CAN se clipsent sur le couvercle (crochets souples),
//    la prise USB-C du C3 s'emboite dans une encoche ajustee de la paroi ;
//  - le bouton se visse en FACADE, dans le "menton" sous l'ecran, avec son ecrou ;
//  - l'ecran se pose sur 4 appuis et est plaque par 4 colonnes du couvercle ;
//
//  STL : part = "coque", "couvercle" ou "diffuseur", F6 puis F7.
//  Impression : coque face avant sur le plateau, couvercle plaque sur le
//  plateau (deja retourne). PLA/PETG 0.2 mm, sans supports.
// =====================================================================

part = "assembly";   // "assembly", "coque", "couvercle", "print"

// ---------------- jeux et epaisseurs ----------------
clr    = 0.3;    // jeu autour du PCB de l'ecran
wall   = 1.6;    // parois
front  = 1.6;    // face avant
lid_t  = 1.6;    // couvercle
depth  = 14;     // profondeur de la coque (face avant -> bord arriere) : ecran + C3, au plus juste
btn_on = false;   // true = bouton monte dans le boitier (il faut alors depth = 19.6)
r_out  = 4.5;    // arrondi exterieur

// ---------------- finitions ----------------
front_ch  = 2.0;    // chanfrein du bord avant (comme ton support LED)
panel_d   = 0.6;    // panneau creuse autour de l'ecran et des LED
panel_in  = 3.2;    // retrait du panneau par rapport au bord
panel_r   = 2.5;    // arrondi du panneau
back_ch   = 1.2;    // chanfrein du bord du couvercle
win_ch    = 1.5;    // chanfrein de la fenetre de l'ecran
engrave_d = 0.5;    // profondeur des gravures
font_b    = "Liberation Sans:style=Bold";
font_r    = "Liberation Sans";
logo      = "TIAGDASH";

// ---------------- ecran OLED ----------------
pcb_w = 34;  pcb_h = 47;  pcb_t = 1.6;
glass_t = 1.5;
va_w = 28.86;  va_h = 28.86;  va_x = 2.57;  va_y = 5.90;   // zone visible / coin haut gauche du PCB
hole_d = 3.1;  hole_in = 2.6;     // trous du module, centre depuis les bords (A VERIFIER)
use_pins = false;                 // pions de centrage dans les trous du module (retires : trop gros)
oled_back = 3.0;                  // composants au dos de l'ecran

// ---------------- ESP32-C3 SuperMini ----------------
c3_w = 18.0;  c3_l = 22.5;  c3_t = 1.0;
c3_raise = 1.5;                   // cale sous la carte (soudures)
usb_rw = 9.2;  usb_rh = 3.4;      // prise USB-C de la carte (+ jeu)
usb_over = 0.8;                   // depassement de la prise hors de la carte
plug_w = 12.5; plug_h = 7.0;      // surmoulage de la fiche du cable
c3_x = 8.3;                       // bord gauche de la carte (interieur)

// ---------------- module CAN SN65HVD230 (Waveshare) ----------------
can_w = 23.24;  can_h = 10.24;  can_t = 1.6;   // PCB sans les broches
can_pins = 3.68;                  // broches coudees qui depassent a gauche
can_raise = 1.5;
can_x = 1.6 + can_pins;           // bord gauche du PCB (interieur)
can_y = 5.5;                      // bord haut du PCB (interieur)

// ---------------- bouton a visser (trou 7 mm) ----------------
btn_hole   = 7.2;    // trou de la platine (filetage M7)
btn_cap_d  = 5.6;    // capuchon du bouton
btn_l      = 12.4;   // collerette -> haut du capuchon, bouton relache (A MESURER sur ton bouton)
btn_out    = 3.0;    // le capuchon depasse de la facade de 3 mm (course 1.5 mm)
btn_front_d = 7.8;   // trou en facade (le filetage M7 arrive juste derriere le capuchon)
btn_plate_t = 2.0;   // epaisseur de la platine interne
btn_nut    = 2.0;    // epaisseur de l'ecrou
btn_flange = 8.5;    // collerette cote interieur
btn_len    = 14.8;   // profondeur du bouton derriere la facade (corps 8.3 + cosses 6.5)
chin       = 0;      // pas de menton : le bouton est a droite de l'ecran
btn_y      = 22;     // centre du bouton depuis le haut du PCB de l'ecran

// ---------------- bandeau LED WS2812 x8 ----------------
// cotes reprises de ton support "Neopixel Stick Bar 8 - Base" : le PCB se pose dans la feuillure
// de 56.98 x 12.28 x 1.65 (la cavite de 55.44 x 9.64 en dessous n'est que le degagement des soudures)
led_pk_w = 56.98;  led_pk_h = 12.28;     // emplacement du PCB du bandeau
led_pin_d = 1.76;  led_pin_dx = 13.97;  // pions : diametre, demi-entraxe (27.94 mm)
led_pin_y = 9.49;                        // pions : depuis le bord HAUT de l'emplacement (2.79 du bord bas)
led_t = 1.6;
led_n = 8;   led_pitch = 7.112;           // entraxe des LED (mesure sur ton couvercle "Neopixel Stick Bar 8 - Top")
led_pin_to_led = 4.84;                   // du centre des pions au centre des LED (couvercle Top)
// position des LED reprise du couvercle "Top" de ton support
led_sz = 5.0;          // LED 5050
led_zone = led_pk_h + 2.6;   // hauteur reservee au-dessus de l'ecran (1.2 mm de marge en haut pour la ligne)
led_side = 2.0;        // marge de chaque cote : les LED des bouts restent dans le panneau, loin du chanfrein
led_win = 6.27;        // fenetres devant chaque LED : 6.27 x 6.27 comme sur ton couvercle
led_win_h = 6.27;
dif_t = 0.8;           // epaisseur de la plaque du diffuseur (derriere la facade)
dif_clr = 0.15;        // jeu des plots du diffuseur dans les fenetres
led_pocket_clr = 0.2;  // jeu du bandeau dans son emplacement
led_w = led_pk_w - 2*led_pocket_clr;  led_h = led_pk_h - 2*led_pocket_clr;   // PCB du bandeau
led_pocket_wall = 1.0; // paroi de l'emplacement

// ---------------- sortie de cable (paroi du haut) ----------------
cable_w = 7;  cable_h = 3;
cable_x = 27;        // centre, depuis la gauche de l'interieur

// ---------------- clips du couvercle ----------------
tab_w = 6;  tab_t = 1.2;  tab_len = 5.5;  hook = 0.6;
tab_y = [10, 34];

// ---------------- crochets des cartes ----------------
hk_w = 3;  hk_t = 1.0;  hk_lip = 0.45;  hk_gap = 0.35;   // crochets : epaisseur, debord de la levre, jeu au bord
hk_up = 0.25;                                          // jeu au-dessus de la carte
hk_lead = 1.4;                                         // hauteur de la rampe d'entree

// ======================= valeurs calculees =======================
$fn = 48;
iw = max(pcb_w + 2*clr, led_w + 0.6 + 2*led_side);   ih = led_zone + pcb_h + 2*clr + chin;
ox = (iw - pcb_w - 2*clr) / 2;          // decalage de l'ecran (centre) dans l'interieur
oy = led_zone;
ow = iw + 2*wall;     oh = ih + 2*wall;
S  = depth;
function ix(x) = wall + x;
function iy(y) = wall + y;
px = ix(ox + clr);  py = iy(oy + clr);
z_pcb_back = front + glass_t + pcb_t;
holes = [[px+hole_in, py+hole_in], [px+pcb_w-hole_in, py+hole_in],
         [px+hole_in, py+pcb_h-hole_in], [px+pcb_w-hole_in, py+pcb_h-hole_in]];
// C3 : USB vers le bas, la prise rentre dans la paroi
c3_x0 = ix(ox + c3_x);  c3_cx = c3_x0 + c3_w/2;
c3_y1 = iy(ih) - 0.1;  c3_y0 = c3_y1 - c3_l;
c3_top = S - c3_raise - c3_t;                 // face composants du C3
usb_z = c3_top - usb_rh/2 + 0.1;              // centre de la prise USB-C
// CAN
can_x0 = ix(ox + can_x);  can_y0 = iy(oy + can_y);
can_top = S - can_raise - can_t;
// bouton
btn_cx = ix(iw - ox/2);  btn_cy = iy(oy + clr + btn_y);      // au milieu de la bande libre a droite de l'ecran
btn_pw = min(ox - 0.4, 10.4);                               // largeur de la platine
// bandeau LED : PCB centre en x dans la zone du haut, LED contre la plaque du diffuseur
led_x0 = ix((iw - led_w) / 2);  led_y0 = iy(led_zone - led_h - 1.0);
led_front = front + dif_t + 1.6;   // face avant du PCB (LED de 1.6 mm de haut contre le diffuseur)
led_back = led_front + led_t;
function led_cx(i) = led_x0 + led_w/2 + (i - (led_n - 1)/2) * led_pitch;
dif_w = (led_n - 1) * led_pitch + led_win + 3;
led_pin_cy = led_y0 - led_pocket_clr + led_pin_y;                               // y des pions
led_wy = led_pin_cy - led_pin_to_led;                                // centre des LED
dif_h = min(led_win_h + 0.6, 2*(led_pin_cy - led_pin_d/2 - 0.2 - led_wy));  // plaque du diffuseur entre les pions et le bord
// bouton monte en interne : capuchon a -btn_out, collerette contre l'arriere de la platine
btn_collar_z = -btn_out + btn_l;
btn_plate_z0 = btn_collar_z - btn_plate_t;
// Axes : x vers la droite, y vers le bas, z vers l'arriere (vu de face).

module rbox(w, h, d, r) { linear_extrude(d) offset(r = r) offset(delta = -r) square([w, h]); }

// crochet souple qui pince le bord d'une carte. (ex, ey) = point sur le bord,
// ang = direction vers la carte (0 = +x, 90 = +y...), ztop = face superieure de la carte.
module board_hook(ex, ey, ang, ztop, w = hk_w) {
  zl = ztop - hk_up;                          // dessous de la levre
  translate([ex, ey, 0]) rotate([0, 0, ang]) {
    translate([-hk_gap - hk_t, -w/2, zl - hk_lead]) cube([hk_t, w, S - zl + hk_lead + 0.01]);
    hull() {
      translate([-hk_gap - 0.01, -w/2, zl - 0.4]) cube([hk_lip + hk_gap + 0.01, w, 0.4]);
      translate([-hk_gap - 0.01, -w/2, zl - hk_lead]) cube([0.01, w, 0.01]);
    }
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
      // cales laterales de l'ecran : 2 de chaque cote du PCB (0.2 mm de jeu), il ne bouge plus de gauche a droite
      for (sx = [0, 1]) for (yy = [py + 9, py + 30])
        translate([sx == 0 ? px - 0.2 - 1.2 : px + pcb_w + 0.2, yy, front - 0.01]) cube([1.2, 9, z_pcb_back + 1.5 - front + 0.01]);
      // pions du bandeau LED (comme sur ton support) : ils traversent les trous du PCB
      for (dx = [-1, 1]) translate([led_x0 + led_w/2 + dx*led_pin_dx, led_pin_cy, front - 0.01])
        cylinder(d = led_pin_d, h = led_back + 1.5 - front + 0.01);
      // platine du bouton : le bouton se visse dessus par l'arriere, ecrou devant la platine
      if (btn_on) {
        for (sy = [-1, 1]) translate([btn_cx - btn_pw/2, btn_cy + sy*7.2 - 0.8, front - 0.01]) cube([btn_pw, 1.6, btn_collar_z - front + 0.01]);
        translate([btn_cx - btn_pw/2, btn_cy - 8, btn_plate_z0]) cube([btn_pw, 16, btn_plate_t]);
      }
      // emplacement du bandeau LED : cadre autour du PCB (LED contre le diffuseur)
      translate([0, 0, front - 0.01]) difference() {
        translate([led_x0 - led_pocket_clr - led_pocket_wall, led_y0 - led_pocket_clr - led_pocket_wall, 0])
          cube([led_w + 2*(led_pocket_clr + led_pocket_wall), led_h + 2*(led_pocket_clr + led_pocket_wall), led_back - 0.6 - front + 0.01]);
        translate([led_x0 - led_pocket_clr, led_y0 - led_pocket_clr, -1]) cube([led_w + 2*led_pocket_clr, led_h + 2*led_pocket_clr, 50]);
      }
      for (h = holes) translate([h[0], h[1], front - 0.01]) {
        cylinder(d = 4.4, h = glass_t + 0.01);
        if (use_pins) cylinder(d = hole_d - 0.4, h = glass_t + pcb_t - 0.2);
      }
    }
    // fenetre ecran chanfreinee
    hull() {
      translate([px + va_x, py + va_y, front - 0.01]) cube([va_w, va_h, 0.02]);
      translate([px + va_x - win_ch, py + va_y - win_ch, -0.01]) cube([va_w + 2*win_ch, va_h + 2*win_ch, 0.02]);
    }
    // fenetres des LED
    for (i = [0 : led_n - 1]) translate([led_cx(i) - led_win/2, led_wy - led_win_h/2, -1]) cube([led_win, led_win_h, front + 2]);
    // panneau creuse qui encadre les LED et l'ecran (les plots du diffuseur ressortent en relief)
    translate([panel_in, panel_in, -0.01]) rbox(ow - 2*panel_in, py + va_y + va_h + win_ch + 3 - panel_in, panel_d + 0.01, panel_r);
    // gravure verticale dans la bande a gauche de l'ecran (se lit de bas en haut)
    translate([ix(ox/2), btn_cy, -0.01]) linear_extrude(panel_d + engrave_d + 0.01) mirror([0, 1, 0]) rotate([0, 0, 90])
      text(logo, size = 3.2, font = font_b, halign = "center", valign = "center");
    // USB-C : encoche ajustee a la prise (ouverte vers l'arriere) + passage du surmoulage
    translate([c3_cx - usb_rw/2, oh - wall - 0.01, usb_z - usb_rh/2]) cube([usb_rw, usb_over + 0.01, S]);
    hull() for (dx = [-1, 1])
      translate([c3_cx + dx*(plug_w/2 - plug_h/2), oh - wall + usb_over, usb_z]) rotate([-90, 0, 0]) cylinder(d = plug_h, h = wall);
    // sortie de cable 7 x 3 (paroi du haut, fermee par le couvercle)
    translate([ix(ox + cable_x) - cable_w/2, -1, S - cable_h]) cube([cable_w, wall + 2, cable_h + 1]);
    // bouton a visser en facade
    if (btn_on) {
      translate([btn_cx, btn_cy, -1]) cylinder(d = btn_front_d, h = front + 2);
      translate([btn_cx, btn_cy, -0.01]) cylinder(d1 = btn_front_d + 1.2, d2 = btn_front_d, h = 0.6);   // petit chanfrein
      translate([btn_cx, btn_cy, btn_plate_z0 - 1]) cylinder(d = btn_hole, h = btn_plate_t + 2);         // trou de la platine
    }
    // fenetres des clips
    for (x = [-1, ow - wall - 1]) for (ty = tab_y)
      translate([x, iy(oy + ty) - tab_w/2 - 0.2, S - tab_len - 0.2]) cube([wall + 2, tab_w + 0.4, tab_len - 3.2 + 0.2]);
  }
}

// ========================== COUVERCLE ==========================
module outer_shell() {
  hull() {
    translate([front_ch, front_ch, 0]) rbox(ow - 2*front_ch, oh - 2*front_ch, 0.01, r_out - front_ch);
    translate([0, 0, front_ch]) rbox(ow, oh, S - front_ch, r_out);
  }
}

module lid_plate() {
  difference() {
    hull() {
      translate([0, 0, S]) rbox(ow, oh, lid_t - back_ch, r_out);
      translate([back_ch, back_ch, S + lid_t - 0.01]) rbox(ow - 2*back_ch, oh - 2*back_ch, 0.01, r_out - back_ch);
    }
    // gravure au dos (se lit boitier vu de derriere, haut en haut)
    translate([ow/2, oh/2, S + lid_t - engrave_d]) linear_extrude(engrave_d + 0.01) rotate([0, 0, 180]) {
      translate([0, 5]) text("MINI", size = 3, font = font_r, halign = "center", valign = "center", spacing = 1.3);
      translate([0, -1]) text(logo, size = 4.6, font = font_b, halign = "center", valign = "center");
      translate([0, -7]) text("CAN DASH", size = 2, font = font_r, halign = "center", valign = "center", spacing = 1.3);
    }
  }
}

module couvercle() {
  lid_plate();
  // clips
  for (side = [0, 1]) for (ty = tab_y) {
    x = side == 0 ? wall + 0.15 : ow - wall - 0.15 - tab_t;
    y0 = iy(oy + ty) - tab_w/2;
    translate([x, y0, S - tab_len]) cube([tab_t, tab_w, tab_len + 0.01]);
    hx = side == 0 ? x - hook : x + tab_t;
    hull() {
      translate([hx, y0, S - 4.6]) cube([hook, tab_w, 1.2]);
      translate([side == 0 ? x - 0.01 : x + tab_t, y0, S - tab_len]) cube([0.01, tab_w, 0.01]);
    }
  }

  // colonnes qui plaquent le bandeau LED contre le diffuseur
  for (dx = [-1, 1]) translate([led_x0 + led_w/2 + dx*led_pitch*1.5, led_y0 + led_h/2 - 0.5, led_back]) cylinder(d = 3.6, h = S - led_back + 0.01);
  // colonnes qui plaquent l'ecran
  for (h = holes) translate([h[0], h[1], z_pcb_back]) cylinder(d = 4.4, h = S - z_pcb_back + 0.01);

  // ----- ESP32-C3 -----
  translate([c3_cx - 3, c3_y0 + 1, S - c3_raise]) cube([6, c3_l - 2, c3_raise + 0.01]);      // cale
  translate([c3_cx - 3.4, c3_y0 - 1.5, c3_top - 0.5]) cube([6.8, 1.2, S - c3_top + 0.51]);        // butee haut
  for (s = [-1, 1]) {
    board_hook(c3_cx + s*5.2, c3_y0, 90, c3_top, 2.4);   // crochets cote antenne (entre l'antenne et les pastilles)
    translate([c3_cx + s*(c3_w/2 + 0.35) + (s < 0 ? -1.2 : 0), c3_y1 - 6, c3_top - 0.5])      // guides cote USB
      cube([1.2, 6, S - c3_top + 0.51]);
  }

  // ----- module CAN -----
  translate([can_x0 + 6, can_y0 + 2.5, S - can_raise]) cube([12, can_h - 5, can_raise + 0.01]);  // cale
  translate([can_x0 + can_w + 0.35, can_y0 + can_h/2 - 2, can_top - 0.5])                        // butee droite
    cube([1.2, 4, S - can_top + 0.51]);
  for (hx = [ix(ox + 11), ix(ox + 24)]) board_hook(hx, can_y0, 90, can_top);                              // bord haut
  for (hx = [ix(ox + 10), ix(ox + 17)]) board_hook(hx, can_y0 + can_h, -90, can_top);                      // bord bas
}

// ========================== DIFFUSEUR ==========================
// Plaque posee contre l'interieur de la facade + un plot dans chaque fenetre de LED.
// A imprimer en PLA/PETG blanc ou translucide.
module diffuseur() {
  dw = min(led_w - 0.4, dif_w);
  translate([led_x0 + led_w/2 - dw/2, led_wy - dif_h/2, front]) cube([dw, dif_h, dif_t]);
  for (i = [0 : led_n - 1])
    translate([led_cx(i) - led_win/2 + dif_clr, led_wy - led_win_h/2 + dif_clr, 0])
      cube([led_win - 2*dif_clr, led_win_h - 2*dif_clr, front + 0.01]);
}

// ============================ SORTIE ============================
if (part == "coque") coque();
else if (part == "couvercle") translate([0, oh, S + lid_t]) rotate([180, 0, 0]) couvercle();
else if (part == "diffuseur") translate([0, 0, front + dif_t]) rotate([180, 0, 0]) diffuseur();
// pieces de test rapides (quelques minutes) a imprimer AVANT la coque complete
else if (part == "test_led") intersection() { coque(); translate([-1, -1, -1]) cube([ow + 2, led_y0 + led_h + led_pocket_clr + led_pocket_wall + 1.5, led_back + 2.6]); }
else if (part == "test_ecran") intersection() { coque(); translate([-1, py - 1.5, -1]) cube([ow + 2, pcb_h + 3, z_pcb_back + 2.6]); }
else if (part == "print") {
  coque();
  translate([ow + 6, oh, S + lid_t]) rotate([180, 0, 0]) couvercle();
  translate([0, -6, front + dif_t]) rotate([180, 0, 0]) diffuseur();
} else if (part == "assembly") {
  color("#2b3a55") coque();
  color("#f4f6fa") diffuseur();
  color("#c9d3e6", 0.9) translate([0, 0, 4]) couvercle();
}
