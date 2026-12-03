// =====================================================================
//  Mini TiagDash  -  facade 1DIN qui se clipse dans l'emplacement du poste radio
//
//  [ 8 LED ]  [ ECRAN couche ]  [ 8 LED ]      (16 LED chainees, remplissage F1)
//
//  2 pieces :
//   - FACADE : cadre 1DIN + fourreau qui rentre dans le trou du poste, 4 clips qui
//     s'accrochent derriere le plastique de la planche de bord (panel_t, ~2 mm).
//     Ecran et bandeaux se posent dans leurs logements (cotes du boitier "ecran couche").
//   - DOS : se visse (6 vis M2 x 6) au fond du fourreau, plaque l'ecran et les bandeaux,
//     porte le C3 (derriere l'ecran, USB-C par le bas), le module CAN SN65HVD230 16.1 x 14.5
//     et le buck Mini 560 (12 V -> 5 V), sortie de cable.
//
//  AVANT TOUT : imprime test_clip.stl (3 clips pour 1.6 / 2.0 / 2.5 mm de plastique)
//  et test_cadre.stl (le cadre seul, pour verifier qu'il rentre dans ton trou 1DIN).
//
//  Logiciel : ecran a 90 deg (3 clics), page web -> Bandeau LED : 16 LED, mode
//  "exterieurs -> centre". Cablage : DOUT du bandeau gauche -> DIN du bandeau droit.
//  Bouton : TTP223 tactile cache en bas a gauche (pont A soude), on touche le rond grave.
//  STL : part = "facade", "dos", "test_clip", "test_cadre", "test_touch", "assembly".
//  Impression : facade face avant sur le plateau (PETG conseille pour les clips).
// =====================================================================

part = "assembly";

// ---------------- emplacement 1DIN (a mesurer sur ta voiture) ----------------
din_w   = 182;     // largeur du trou (norme ISO 7736)
din_h   = 53;      // hauteur du trou
panel_t = 2.0;     // epaisseur du plastique ou les clips s'accrochent
fit     = 0.4;     // jeu fourreau / trou, de chaque cote
bz_over = 3.0;     // le cadre deborde du trou de 3 mm tout autour

// ---------------- facade ----------------
front   = 2.4;     // epaisseur de la face avant
wall    = 2.0;     // parois du fourreau
S       = 20;      // profondeur du fourreau derriere la face (le dos s'y visse)
r_bz    = 3.0;
front_ch = 1.0;
win_ch  = 1.5;

// clips (languettes souples dans le haut et le bas du fourreau)
clip_w  = 10;   clip_len = 13;   clip_t = 1.4;   slit = 0.7;
hk_h    = 1.3;  hk_ramp  = 3.5;  hk_gap = 0.2;
clip_x  = [-48, 48];             // depuis le centre

// ---------------- ecran OLED (identique au boitier ecran couche) ----------------
clr = 0.3;
pcb_w = 34;  pcb_h = 47;  pcb_t = 1.6;  glass_t = 1.5;
va = 28.86;  va_x = 2.57;  va_y = 5.90;
hole_in = 2.6;

// ---------------- bandeaux LED (identique : cotes de ton support) ----------------
led_pk_w = 56.98;  led_pk_h = 12.28;
led_pin_d = 1.76;  led_pin_dx = 13.97;  led_pin_y = 9.49;  led_pin_sh = 3.0;
led_raise = 0.8;   led_t = 1.6;  led_n = 8;  led_pitch = 7.112;  led_pin_to_led = 4.84;
led_win = 6.27;    led_pocket_clr = 0.2;  led_pocket_wall = 0.6;
led_gap = 3.0;     // entre le bloc ecran et chaque bandeau

// ---------------- electronique (identique au boitier ecran couche) ----------------
c3_w = 18.0;  c3_l = 22.5;  c3_t = 1.0;  c3_raise = 1.5;
usb_rw = 9.2;  usb_rh = 3.4;  plug_w = 12.5;  plug_h = 7.0;
can_w = 16.1;  can_h = 14.5;  can_t = 1.6;  can_raise = 1.5;     // petit module SN65HVD230 (fils soudes, sans barrette)
dc_w = 30;  dc_h = 18;  dc_t = 1.6;                              // buck Mini 560 (version 5 V)
hk_w = 3;  hk_t = 1.0;  hk_lip = 0.45;  hk_gp = 0.35;  hk_up = 0.25;  hk_lead = 1.4;
lid_t = 2.0;

// ---------------- bouton tactile TTP223 (en bas a gauche, cache derriere la face) ----------------
tt_w = 15.0;  tt_h = 11.0;  tt_t = 1.6;    // A MESURER sur ton module (test_touch.stl)
tt_face = 1.2;                              // plastique restant devant le capteur
tt_pad_x = 5.5;                             // centre du rond TOUCH depuis le bout sans pastilles
tt_ring = 9;                                // repere grave devant
screw_d = 1.6;  screw_hole = 2.3;  boss_d = 6;
cable_w = 11;  cable_h = 6;     // sortie des fils (rectangle)

// ======================= valeurs calculees =======================
$fn = 40;
bw = din_w + 2*bz_over;  bh = din_h + 2*bz_over;      // cadre
sw = din_w - 2*fit;      sh = din_h - 2*fit;          // fourreau (exterieur)
sx0 = (bw - sw)/2;       sy0 = (bh - sh)/2;
ix0 = sx0 + wall;  iy0 = sy0 + wall;  iw = sw - 2*wall;  ih = sh - 2*wall;   // interieur
cx = bw/2;  cy = bh/2;
// ecran couche, zone visible centree ; connecteur du module a gauche
mx0 = cx - (va_y + va/2);
my0 = cy - (pcb_w - va_x - va) - va/2;
function P(xl, yl) = [mx0 + yl, my0 + (pcb_w - xl)];
holes = [P(hole_in, hole_in), P(pcb_w - hole_in, hole_in), P(hole_in, pcb_h - hole_in), P(pcb_w - hole_in, pcb_h - hole_in)];
va_x0 = cx - va/2;  va_y0 = cy - va/2;
z_pcb_back = front + glass_t + pcb_t;
// bandeaux : symetriques par rapport a la zone visible
led_w = led_pk_w - 2*led_pocket_clr;  led_h = led_pk_h - 2*led_pocket_clr;
scr_half = mx0 + pcb_h - cx;                                     // cote droit du module
bar_off = scr_half + led_gap + led_pocket_wall + led_pocket_clr + led_w/2;
bars = [cx - bar_off, cx + bar_off];                             // centres des bandeaux
pk_top = cy - (led_pin_y - led_pin_to_led);                      // LED a la hauteur du centre de l'ecran
led_y0 = pk_top + led_pocket_clr;
led_back = front + led_raise + led_t;
// electronique sur le dos
c3_top = S - c3_raise - c3_t;  usb_z = c3_top - usb_rh/2 + 0.1;
c3_y0 = iy0 + ih - 0.1 - c3_l;                                   // C3 derriere l'ecran, USB-C vers le bas
can_top = S - can_raise - can_t;
can_x0 = cx + bar_off - can_w/2;  can_y0 = cy + 6;              // derriere le bandeau droit
dc_x0 = ix0 + 8.5;  dc_y0 = iy0 + 4;                             // au-dessus du bandeau gauche
tt_x0 = ix0 + 9;  tt_y0 = iy0 + ih - 2 - tt_h;                     // pastilles a droite
bosses = [[ix0 + 3.5, iy0 + 3.5], [ix0 + iw - 3.5, iy0 + 3.5], [ix0 + 3.5, iy0 + ih - 3.5],
          [ix0 + iw - 3.5, iy0 + ih - 3.5], [cx - 24.5, iy0 + 3.5], [cx - 24.5, iy0 + ih - 3.5]];
assert(bar_off + led_w/2 + led_pocket_clr + led_pocket_wall <= iw/2, "les bandeaux ne rentrent pas en largeur");
assert(pcb_w + 2*clr <= ih, "l'ecran ne rentre pas en hauteur");

module rbox(w, h, d, r) { linear_extrude(d) offset(r = r) offset(delta = -r) square([w, h]); }

// crochet pour tenir un module sur le dos (meme forme que le boitier ecran couche)
module board_hook(ex, ey, ang, ztop, w = hk_w) {
  zl = ztop - hk_up;
  translate([ex, ey, 0]) rotate([0, 0, ang]) {
    translate([-hk_gp - hk_t, -w/2, zl - hk_lead]) cube([hk_t, w, S - zl + hk_lead + 0.01]);
    hull() {
      translate([-hk_gp - 0.01, -w/2, zl - 0.4]) cube([hk_lip + hk_gp + 0.01, w, 0.4]);
      translate([-hk_gp - 0.01, -w/2, zl - hk_lead]) cube([0.01, w, 0.01]);
    }
  }
}

// carte posee sur le dos (cote composants vers l'avant) : cale + crochets
//  hxs : crochets sur les bords haut/bas (positions en x) ; hys : sur les bords gauche/droit (en y)
module board_on_lid(x0, y0, w, h, t, hxs, hys) {
  ztop = S - 1.5 - t;
  translate([x0 + 3, y0 + 3, S - 1.5]) cube([w - 6, h - 6, 1.5 + 0.01]);
  for (hx = hxs) { board_hook(hx, y0, 90, ztop); board_hook(hx, y0 + h, -90, ztop); }
  for (hy = hys) { board_hook(x0, hy, 0, ztop); board_hook(x0 + w, hy, 180, ztop); }
}

// ---------------- clip : languette + crochet, sur la paroi du haut (top) ou du bas ----------------
z_catch = front + panel_t + hk_gap;
module clip_cut(x, top) {          // fente en U autour de la languette
  y = top ? sy0 : sy0 + sh - wall;
  translate([x - clip_w/2 - slit, y - 1, front]) cube([slit, wall + 2, clip_len + 0.6]);
  translate([x + clip_w/2, y - 1, front]) cube([slit, wall + 2, clip_len + 0.6]);
  translate([x - clip_w/2 - 0.01, y - 1, front]) cube([clip_w + 0.02, wall + 2, 0.6]);
  // languette amincie cote interieur
  translate([x - clip_w/2 - 0.01, top ? sy0 + clip_t : sy0 + sh - wall - 0.01, front + 0.6 - 0.01])
    cube([clip_w + 0.02, wall - clip_t + 0.01, clip_len + 0.01]);
}
module clip_hook(x, top, zc = z_catch) {
  s = top ? -1 : 1;                // vers l'exterieur
  y = top ? sy0 : sy0 + sh;
  translate([x - clip_w/2 + 1, y, 0]) rotate([90, 0, 90]) linear_extrude(clip_w - 2)
    polygon([[-s*0.3, zc - 0.4], [0, zc - 0.4], [s*hk_h, zc], [s*hk_h, zc + 0.3], [0, zc + hk_ramp], [-s*0.3, zc + hk_ramp]]);   // 0.3 dans la languette
}

module bezel_plate() {
  hull() {
    translate([front_ch, front_ch, 0]) rbox(bw - 2*front_ch, bh - 2*front_ch, 0.01, r_bz - front_ch);
    translate([0, 0, front_ch]) rbox(bw, bh, front - front_ch, r_bz);
  }
}

// ============================ FACADE ============================
module facade() {
  difference() {
    union() {
      bezel_plate();
      // fourreau
      difference() {
        translate([sx0, sy0, front - 0.01]) rbox(sw, sh, S - front + 0.01, 1.0);
        translate([ix0, iy0, front - 1]) cube([iw, ih, S + 2]);
      }
      // ecran : appuis + cales (identique au boitier ecran couche)
      for (h = holes) translate([h[0], h[1], front - 0.01]) cylinder(d = 4.4, h = glass_t + 0.01);
      for (side = [0, 1]) for (yy = [my0 + 8, my0 + 20])
        translate([side == 0 ? mx0 - 0.2 - 1.2 : mx0 + pcb_h + 0.2, yy, front - 0.01])
          cube([1.2, 6, z_pcb_back + 1.5 - front + 0.01]);
      // cales haut et bas (ici l'interieur est plus haut que l'ecran, il ne doit pas glisser)
      for (side = [0, 1]) for (xx = [mx0 + 10, mx0 + 31])
        translate([xx, side == 0 ? my0 - 0.2 - 1.2 : my0 + pcb_w + 0.2, front - 0.01])
          cube([6, 1.2, z_pcb_back + 1.5 - front + 0.01]);
      // bandeaux : pions a epaulement + cadre complet
      for (bx = bars) {
        for (dx = [-1, 1]) translate([bx + dx*led_pin_dx, pk_top + led_pin_y, front - 0.01]) {
          cylinder(d = led_pin_sh, h = led_raise + 0.01);
          cylinder(d = led_pin_d, h = led_raise + led_t + 1.5 + 0.01);
        }
        translate([0, 0, front - 0.01]) difference() {
          translate([bx - led_w/2 - led_pocket_clr - led_pocket_wall, pk_top - led_pocket_wall, 0])
            cube([led_w + 2*(led_pocket_clr + led_pocket_wall), led_pk_h + 2*led_pocket_wall, led_back - 0.6 - front + 0.01]);
          translate([bx - led_w/2 - led_pocket_clr, pk_top, -1]) cube([led_w + 2*led_pocket_clr, led_pk_h, 50]);
        }
      }
      // TTP223 : cadre autour du logement (ouvert cote pastilles pour les fils)
      translate([0, 0, tt_face]) difference() {
        translate([tt_x0 - 1.2, tt_y0 - 1.2, 0]) cube([tt_w + 1.2, tt_h + 2.4, front - tt_face + tt_t]);
        translate([tt_x0 - 0.2, tt_y0 - 0.2, -1]) cube([tt_w + 5, tt_h + 0.4, 10]);
      }
      // colonnes de vissage du dos
      for (b = bosses) translate([b[0], b[1], front - 0.01]) cylinder(d = boss_d, h = S - front + 0.01);
    }
    // fenetre ecran chanfreinee
    hull() {
      translate([va_x0, va_y0, front - 0.01]) cube([va, va, 0.02]);
      translate([va_x0 - win_ch, va_y0 - win_ch, -0.01]) cube([va + 2*win_ch, va + 2*win_ch, 0.02]);
    }
    // TTP223 : logement creuse par l'arriere + repere grave devant
    translate([tt_x0 - 0.2, tt_y0 - 0.2, tt_face]) cube([tt_w + 0.4, tt_h + 0.4, front]);
    translate([tt_x0 + tt_pad_x, tt_y0 + tt_h/2, -0.01]) rotate_extrude($fn = 64)
      polygon([[tt_ring/2 - 0.4, 0], [tt_ring/2 + 0.4, 0], [tt_ring/2, 0.6]]);   // rainure en V : sans support
    // fenetres des LED
    for (bx = bars) for (i = [0 : led_n - 1])
      translate([bx + (i - (led_n - 1)/2) * led_pitch - led_win/2, pk_top + led_pin_y - led_pin_to_led - led_win/2, -1])
        cube([led_win, led_win, front + 2]);
    // clips
    for (x = clip_x) for (top = [true, false]) clip_cut(cx + x, top);
    // USB-C du C3 (paroi du bas) : on reprogramme facade sortie du tableau de bord
    translate([cx - usb_rw/2, sy0 + sh - wall - 1, usb_z - usb_rh/2]) cube([usb_rw, wall + 2, usb_rh + 0.6]);
    // avant-trous des vis
    for (b = bosses) translate([b[0], b[1], front + 1]) cylinder(d = screw_d, h = S);
  }
  for (x = clip_x) for (top = [true, false]) clip_hook(cx + x, top);
}

// ============================== DOS ==============================
module dos() {
  difference() {
    translate([sx0, sy0, S]) rbox(sw, sh, lid_t, 1.0);
    for (b = bosses) translate([b[0], b[1], S - 1]) cylinder(d = screw_hole, h = lid_t + 2);
    for (b = bosses) translate([b[0], b[1], S + lid_t - 1.0]) cylinder(d1 = screw_hole, d2 = 4.2, h = 1.01);
    translate([cx - 30 - cable_w/2, cy + 12 - cable_h/2, S - 1]) cube([cable_w, cable_h, lid_t + 2]);  // sortie des fils
    translate([cx, cy, S + lid_t - 0.5]) linear_extrude(0.6) mirror([1, 0, 0])
      text("MINI TIAGDASH", size = 5, font = "Liberation Sans:style=Bold", halign = "center", valign = "center");
  }
  // colonnes : ecran et bandeaux
  for (h = holes) translate([h[0], h[1], z_pcb_back]) cylinder(d = 4.4, h = S - z_pcb_back + 0.01);
  for (bx = bars) for (dx = [-1, 1])
    translate([bx + dx*led_pitch*1.5, led_y0 + led_h/2 - 0.5, led_back]) cylinder(d = 3.6, h = S - led_back + 0.01);
  // ESP32-C3 derriere l'ecran, USB-C vers le bas (meme fixation que le boitier ecran couche)
  translate([cx, c3_y0, 0]) {
    translate([-3, 1, S - c3_raise]) cube([6, c3_l - 2, c3_raise + 0.01]);
    translate([-3.4, -1.5, c3_top - 0.5]) cube([6.8, 1.2, S - c3_top + 0.51]);
    for (s = [-1, 1]) {
      board_hook(s*5.2, 0, 90, c3_top, 2.4);
      translate([s*(c3_w/2 + 0.35) + (s < 0 ? -1.2 : 0), c3_l - 6, c3_top - 0.5]) cube([1.2, 6, S - c3_top + 0.51]);
    }
  }
  // module CAN : crochets sur les 2 petits cotes (les fils partent du cote des pastilles)
  board_on_lid(can_x0, can_y0, can_w, can_h, can_t, [], [can_y0 + can_h/2]);
  // buck Mini 560 : crochets sur les grands cotes, loin des 4 coins a souder
  board_on_lid(dc_x0, dc_y0, dc_w, dc_h, dc_t, [dc_x0 + 6, dc_x0 + 20], []);
}

// ===================== PIECES DE TEST (rapides) =====================
// 3 clips cote a cote pour 1.6 / 2.0 / 2.5 mm de plastique : garde celui qui tient bien
module test_clip() {
  tw = 3 * (clip_w + 8) + 4;
  for (k = [0 : 2]) {
    pt = [1.6, 2.0, 2.5][k];
    x = 2 + (clip_w + 8)/2 + k * (clip_w + 8);
    zc = front + pt + hk_gap;
    difference() {
      union() {
        translate([0, 0, 0]) cube([tw, 10, front]);                       // bout de cadre
        translate([x - clip_w/2 - 4, 6, 0]) cube([clip_w + 8, wall, clip_len + front + 2]);  // bout de fourreau
      }
      translate([x - clip_w/2 - slit, 5, front]) cube([slit, wall + 2, clip_len + 0.6]);
      translate([x + clip_w/2, 5, front]) cube([slit, wall + 2, clip_len + 0.6]);
      translate([x - clip_w/2 - 0.01, 5, front]) cube([clip_w + 0.02, wall + 2, 0.6]);
      translate([x - clip_w/2 - 0.01, 6 + clip_t, front + 0.6 - 0.01]) cube([clip_w + 0.02, wall, clip_len + 0.01]);
      translate([x, 2.5, front - 0.5]) linear_extrude(0.51) mirror([1, 0, 0])
        text(str(pt), size = 3.5, font = "Liberation Sans:style=Bold", halign = "center", valign = "center");
    }
    translate([x - clip_w/2 + 1, 6, 0]) rotate([90, 0, 90]) linear_extrude(clip_w - 2)
      polygon([[0.3, zc - 0.4], [0, zc - 0.4], [-hk_h, zc], [-hk_h, zc + 0.3], [0, zc + hk_ramp], [0.3, zc + hk_ramp]]);
  }
}
// coin de facade avec le logement du TTP223 : le module doit rentrer, et marcher a travers 1.2 mm
module test_touch() {
  intersection() { facade(); translate([tt_x0 - 5, tt_y0 - 5, -1]) cube([tt_w + 12, tt_h + 10, front + tt_t + 1]); }
}
// cadre + fourreau court avec ses 4 clips : verifie que ca rentre dans ton trou 1DIN
module test_cadre() {
  difference() {
    union() {
      bezel_plate();
      difference() {
        translate([sx0, sy0, front - 0.01]) rbox(sw, sh, clip_len + 3, 1.0);
        translate([ix0, iy0, front - 1]) cube([iw, ih, S + 2]);
      }
    }
    translate([sx0 + 6, sy0 + 6, -1]) cube([sw - 12, sh - 12, front + 2]);
    for (x = clip_x) for (top = [true, false]) clip_cut(cx + x, top);
  }
  for (x = clip_x) for (top = [true, false]) clip_hook(cx + x, top);
}

// ============================ SORTIE ============================
if (part == "facade") facade();
else if (part == "dos") translate([0, bh, S + lid_t]) rotate([180, 0, 0]) dos();
else if (part == "test_clip") test_clip();
else if (part == "test_cadre") test_cadre();
else if (part == "test_touch") test_touch();
else if (part == "assembly") {
  color("#2b3a55") facade();
  color("#c9d3e6", 0.9) translate([0, 0, 6]) dos();
}
