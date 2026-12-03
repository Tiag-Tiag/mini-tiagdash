(() => {
  // Sur le dash : appels HTTP. Dans le simulateur : window.TD_API est fourni par la page.
  const API = window.TD_API || {
    get: () => fetch("/api/config").then(r => r.json()),
    save: c => fetch("/api/config", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(c) })
      .then(async r => { const j = await r.json(); if (!r.ok || !j.ok) throw new Error(j.err || "Erreur"); return j; }),
    reset: () => fetch("/api/default", { method: "POST" }).then(r => r.json()),
    live: () => fetch("/api/live").then(r => r.json()),
    off: () => fetch("/api/off", { method: "POST" }),
    ledtest: () => fetch("/api/ledtest", { method: "POST" }),
  };

  const $ = id => document.getElementById(id);
  const TYPES = [["rpm", "Régime + bargraph"], ["rows", "3 lignes"], ["big", "Grande valeur"], ["diag", "Diagnostic CAN"]];
  const SLOTS = { rpm: ["Valeur principale", "Bas gauche", "Bas droite"], rows: ["Ligne 1", "Ligne 2", "Ligne 3"], big: ["Valeur"], diag: [] };
  const GF = [
    ["rpm_max", "Fond d'échelle (tr/min)", "int", { min: 1000, max: 20000, step: 500 }],
    ["shift_rpm", "Shift light à (tr/min)", "int", { min: 500, max: 20000, step: 100 }],
    ["rpm_sig", "Signal régime (moteur tournant)", "sig"],
    ["bitrate", "Vitesse du bus CAN", "bitrate"],
    ["day", "Luminosité jour (1-255)", "int", { min: 1, max: 255 }],
    ["night", "Luminosité nuit (1-255)", "int", { min: 1, max: 255 }],
    ["wifi_pass", "Mot de passe WiFi", "text", { minlength: 8, maxlength: 23 }],
    ["wifi_min", "Coupure WiFi auto (min)", "int", { min: 1, max: 60 }],
  ];
  const SF = [
    ["label", "Nom", "text", { maxlength: 11 }],
    ["unit", "Unité", "text", { maxlength: 7 }],
    ["dec", "Décimales", "int", { min: 0, max: 3 }],
    ["id", "ID (hexa)", "hex"],
    ["ext", "ID 29 bits", "check"],
    ["start", "Bit de début", "int", { min: 0, max: 63 }],
    ["len", "Longueur (bits)", "int", { min: 1, max: 32 }],
    ["motorola", "Ordre des octets", "order"],
    ["signed", "Signé", "check"],
    ["factor", "Facteur", "num"],
    ["offset", "Offset", "num"],
    ["lo", "Alarme si inférieur à", "opt"],
    ["hi", "Alarme si supérieur à", "opt"],
    ["run", "Alarme seulement moteur tournant", "check"],
    ["timeout", "Perte du signal (ms)", "int", { min: 100, max: 60000, step: 100 }],
  ];

  const LF = [
    ["on", "Bandeau allumé", "check"],
    ["sig", "Signal suivi (vide = régime)", "sig"],
    ["min", "Début (1re LED)", "num"],
    ["max", "Plein (toutes les LED)", "num"],
    ["flash", "Clignote à partir de", "num"],
    ["mode", "Remplissage", "ledmode"],
    ["c1", "Couleur 1", "color"],
    ["z2", "Couleur 1 jusqu'à la LED n°", "int", { min: 0, max: 16 }],
    ["c2", "Couleur 2", "color"],
    ["z3", "Couleur 2 jusqu'à la LED n°", "int", { min: 0, max: 16 }],
    ["c3", "Couleur 3 (et clignotement)", "color"],
    ["bri_day", "Luminosité jour (1-255)", "int", { min: 1, max: 255 }],
    ["bri_night", "Luminosité nuit (1-255)", "int", { min: 1, max: 255 }],
    ["alarm", "Clignote en rouge sur alarme", "check"],
    ["count", "Nombre de LED", "int", { min: 1, max: 16 }],
  ];
  const LED_DEFAULT = { on: true, alarm: true, count: 16, mode: "out", sig: 0, min: 3500, max: 6300, flash: 6500,
    c1: "#00ff00", c2: "#ffb000", c3: "#ff0000", z2: 6, z3: 12, bri_day: 40, bri_night: 6 };

  let cfg = null, dirty = false;
  const esc = s => String(s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const ascii = s => s.normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/[^\x20-\x7e]/g, "");
  const attrs = o => Object.entries(o || {}).map(([k, v]) => ` ${k}="${v}"`).join("");

  function msg(text, kind) { const m = $("td-msg"); m.textContent = text || ""; m.dataset.kind = kind || ""; m.hidden = !text; }
  function setDirty(d) { dirty = d; $("td-save").disabled = !d; }

  function sigOptions(sel, none) {
    let h = none ? `<option value="-1"${sel < 0 ? " selected" : ""}>(vide)</option>` : "";
    cfg.signals.forEach((s, i) => { h += `<option value="${i}"${i === sel ? " selected" : ""}>${esc(s.label)}${s.unit ? " (" + esc(s.unit) + ")" : ""}</option>`; });
    return h;
  }

  // ---------- pages ----------
  function renderPages() {
    const box = $("td-pages");
    box.innerHTML = "";
    cfg.pages.forEach((p, i) => {
      const el = document.createElement("div");
      el.className = "td-card";
      const n = cfg.pages.length;
      el.innerHTML =
        `<div class="td-card-head"><span class="td-num">${i + 1}</span>
          <select data-k="type" aria-label="Type de la page ${i + 1}">${TYPES.map(([v, t]) => `<option value="${v}"${v === p.type ? " selected" : ""}>${t}</option>`).join("")}</select>
          <span class="td-tools">
            <button type="button" data-a="up" aria-label="Monter la page"${i === 0 ? " disabled" : ""}>↑</button>
            <button type="button" data-a="down" aria-label="Descendre la page"${i === n - 1 ? " disabled" : ""}>↓</button>
            <button type="button" data-a="del" aria-label="Supprimer la page"${n <= 1 ? " disabled" : ""}>✕</button>
          </span></div>
        <label class="td-f"><span>Nom</span><input data-k="title" maxlength="15" value="${esc(p.title)}"></label>
        ${(SLOTS[p.type] || []).map((t, k) => `<label class="td-f"><span>${t}</span><select data-slot="${k}">${sigOptions(p.s[k], true)}</select></label>`).join("")}`;
      el.addEventListener("input", e => {
        const t = e.target;
        if (t.dataset.k === "title") { p.title = ascii(t.value).toUpperCase(); setDirty(true); }
      });
      el.addEventListener("change", e => {
        const t = e.target;
        if (t.dataset.k === "type") { p.type = t.value; renderPages(); }
        else if (t.dataset.slot !== undefined) p.s[+t.dataset.slot] = +t.value;
        else if (t.dataset.k === "title") t.value = p.title;
        setDirty(true);
      });
      el.addEventListener("click", e => {
        const a = e.target.dataset && e.target.dataset.a;
        if (!a) return;
        const P = cfg.pages;
        if (a === "up" && i > 0) [P[i - 1], P[i]] = [P[i], P[i - 1]];
        if (a === "down" && i < P.length - 1) [P[i + 1], P[i]] = [P[i], P[i + 1]];
        if (a === "del" && P.length > 1) P.splice(i, 1);
        renderPages(); setDirty(true);
      });
      box.appendChild(el);
    });
    $("td-addpage").disabled = cfg.pages.length >= 8;
  }

  // ---------- champs génériques ----------
  function fieldHtml(key, label, type, opt, val, prefix) {
    const id = `${prefix}_${key}`;
    if (type === "check") return `<label class="td-f td-check" for="${id}"><span>${label}</span><input type="checkbox" id="${id}" data-f="${key}" data-t="check"${val ? " checked" : ""}></label>`;
    let input;
    if (type === "sig") input = `<select id="${id}" data-f="${key}" data-t="int">${sigOptions(val, true)}</select>`;
    else if (type === "bitrate") input = `<select id="${id}" data-f="${key}" data-t="int">${[125, 250, 500, 1000].map(b => `<option value="${b}"${b === val ? " selected" : ""}>${b} kbit/s</option>`).join("")}</select>`;
    else if (type === "color") input = `<input id="${id}" data-f="${key}" data-t="text" type="color" value="${esc(val)}">`;
    else if (type === "ledmode") input = `<select id="${id}" data-f="${key}" data-t="text">${[["lr", "Gauche → droite"], ["rl", "Droite → gauche"], ["out", "Extérieurs → centre (F1)"]].map(([v, l]) => `<option value="${v}"${v === val ? " selected" : ""}>${l}</option>`).join("")}</select>`;
    else if (type === "order") input = `<select id="${id}" data-f="${key}" data-t="order"><option value="intel"${!val ? " selected" : ""}>Intel (little endian)</option><option value="motorola"${val ? " selected" : ""}>Motorola (big endian)</option></select>`;
    else if (type === "hex") input = `<input id="${id}" data-f="${key}" data-t="hex" value="${val.toString(16).toUpperCase()}" pattern="[0-9A-Fa-f]{1,8}" autocapitalize="characters" spellcheck="false">`;
    else if (type === "opt") input = `<input id="${id}" data-f="${key}" data-t="opt" type="number" step="any" inputmode="decimal" placeholder="aucune" value="${val === null || val === undefined ? "" : val}">`;
    else if (type === "num") input = `<input id="${id}" data-f="${key}" data-t="num" type="number" step="any" inputmode="decimal" value="${val}">`;
    else if (type === "int") input = `<input id="${id}" data-f="${key}" data-t="int" type="number" inputmode="numeric"${attrs(opt)} value="${val}">`;
    else input = `<input id="${id}" data-f="${key}" data-t="text"${attrs(opt)} value="${esc(val)}" spellcheck="false">`;
    return `<label class="td-f" for="${id}"><span>${label}</span>${input}</label>`;
  }
  function readField(t) {
    const ty = t.dataset.t;
    if (ty === "check") return t.checked;
    if (ty === "order") return t.value === "motorola";
    if (ty === "hex") { const v = parseInt(t.value, 16); return isNaN(v) ? undefined : v; }
    if (ty === "opt") { if (t.value.trim() === "") return null; const v = parseFloat(t.value); return isNaN(v) ? undefined : v; }
    if (ty === "num") { const v = parseFloat(t.value); return isNaN(v) ? undefined : v; }
    if (ty === "int") { const v = parseInt(t.value, 10); return isNaN(v) ? undefined : v; }
    return ascii(t.value);
  }

  // ---------- réglages ----------
  function renderGeneral() {
    const box = $("td-general");
    box.innerHTML = GF.map(([k, l, t, o]) => fieldHtml(k, l, t, o, cfg[k], "g")).join("");
  }
  $("td-general").addEventListener("input", e => {
    const v = readField(e.target);
    if (v !== undefined) { cfg[e.target.dataset.f] = v; setDirty(true); }
  });
  $("td-general").addEventListener("change", e => {
    const v = readField(e.target);
    if (v !== undefined) { cfg[e.target.dataset.f] = v; setDirty(true); }
  });

  // ---------- alarmes (raccourci vers lo/hi de chaque signal) ----------
  const optVal = v => (v === null || v === undefined ? "" : v);
  function renderAlarms() {
    $("td-alarms").innerHTML =
      `<div class="td-al"><span></span><span class="td-al-h">si inférieur à</span><span class="td-al-h">si supérieur à</span></div>` +
      cfg.signals.map((s, i) =>
        `<div class="td-al"><span>${esc(s.label)}${s.unit ? ` <small>${esc(s.unit)}</small>` : ""}</span>` +
        `<input id="al${i}_lo" data-i="${i}" data-f="lo" data-t="opt" type="number" step="any" inputmode="decimal" placeholder="aucune" aria-label="${esc(s.label)} : alarme si inférieur à" value="${optVal(s.lo)}">` +
        `<input id="al${i}_hi" data-i="${i}" data-f="hi" data-t="opt" type="number" step="any" inputmode="decimal" placeholder="aucune" aria-label="${esc(s.label)} : alarme si supérieur à" value="${optVal(s.hi)}"></div>`
      ).join("");
  }
  $("td-alarms").addEventListener("input", e => {
    const t = e.target;
    if (t.dataset.i === undefined) return;
    const v = readField(t);
    if (v === undefined) return;
    const i = +t.dataset.i, f = t.dataset.f;
    cfg.signals[i][f] = v;
    const twin = $(`s${i}_${f}`);
    if (twin) twin.value = optVal(v);
    setDirty(true);
  });

  // ---------- bandeau LED ----------
  function renderLed() {
    $("td-led").innerHTML = LF.map(([k, l, t, o]) => fieldHtml(k, l, t, o, cfg.led[k], "l")).join("");
  }
  const ledInput = e => {
    const v = readField(e.target);
    if (v !== undefined && e.target.dataset.f) { cfg.led[e.target.dataset.f] = v; setDirty(true); }
  };
  $("td-led").addEventListener("input", ledInput);
  $("td-led").addEventListener("change", ledInput);
  $("td-ledtest").addEventListener("click", () => {
    if (API.ledtest) API.ledtest().then(() => msg("Test du bandeau : arc-en-ciel pendant 2 secondes.", "ok")).catch(e => msg(e.message, "err"));
  });

  // ---------- signaux ----------
  function renderSignals(openIdx) {
    const box = $("td-signals");
    const wasOpen = new Set([...box.querySelectorAll("details[open]")].map(d => +d.dataset.i));
    if (openIdx !== undefined) wasOpen.add(openIdx);
    box.innerHTML = "";
    cfg.signals.forEach((s, i) => {
      const d = document.createElement("details");
      d.dataset.i = i;
      if (wasOpen.has(i)) d.open = true;
      d.innerHTML =
        `<summary><b data-name>${esc(s.label)}</b><span class="td-id" data-idtxt>0x${s.id.toString(16).toUpperCase()}</span><span class="td-val" data-live="${i}">--</span></summary>
        <div class="td-sigbody">${SF.map(([k, l, t, o]) => fieldHtml(k, l, t, o, s[k], `s${i}`)).join("")}
        <button type="button" class="td-del"${cfg.signals.length <= 1 ? " disabled" : ""}>Supprimer ce signal</button></div>`;
      const upd = e => {
        const t = e.target;
        if (!t.dataset.f) return;
        const v = readField(t);
        if (v === undefined) return;
        s[t.dataset.f] = v;
        d.querySelector("[data-name]").textContent = s.label;
        d.querySelector("[data-idtxt]").textContent = "0x" + s.id.toString(16).toUpperCase();
        setDirty(true);
        if (t.dataset.f === "lo" || t.dataset.f === "hi") { const twin = $(`al${i}_${t.dataset.f}`); if (twin) twin.value = optVal(v); }
        if (e.type === "change" && (t.dataset.f === "label" || t.dataset.f === "unit")) { renderPages(); renderGeneral(); renderAlarms(); renderLed(); }
      };
      d.addEventListener("input", upd);
      d.addEventListener("change", upd);
      d.querySelector(".td-del").addEventListener("click", () => deleteSignal(i));
      box.appendChild(d);
    });
    $("td-addsig").disabled = cfg.signals.length >= 16;
  }
  function deleteSignal(k) {
    if (cfg.signals.length <= 1) return;
    cfg.signals.splice(k, 1);
    const fix = v => (v === k ? -1 : v > k ? v - 1 : v);
    cfg.pages.forEach(p => { p.s = p.s.map(fix); });
    cfg.rpm_sig = fix(cfg.rpm_sig);
    if (cfg.led) cfg.led.sig = fix(cfg.led.sig);
    renderAll(); setDirty(true);
  }
  $("td-addsig").addEventListener("click", () => {
    if (cfg.signals.length >= 16) return;
    cfg.signals.push({ label: "NOUVEAU", unit: "", dec: 0, id: 0x100, ext: false, start: 0, len: 8, motorola: false, signed: false, factor: 1, offset: 0, lo: null, hi: null, run: false, timeout: 2000 });
    renderSignals(cfg.signals.length - 1); renderPages(); renderAlarms(); renderGeneral(); renderLed(); setDirty(true);
  });
  $("td-addpage").addEventListener("click", () => {
    if (cfg.pages.length >= 8) return;
    cfg.pages.push({ type: "rows", title: "PAGE " + (cfg.pages.length + 1), s: [-1, -1, -1] });
    renderPages(); setDirty(true);
  });

  // ---------- préréglages calculateur ----------
  const PRESETS = window.TD_PRESETS || {};
  const PRESET_NAMES = { rusefi: "rusEFI (uaEFI)", maxxecu: "MaxxECU" };
  document.querySelectorAll("[data-preset]").forEach(b => b.addEventListener("click", () => {
    const p = PRESETS[b.dataset.preset];
    if (!p || !cfg) return;
    const c = JSON.parse(JSON.stringify(p));
    Object.assign(cfg, { ecu: c.ecu, signals: c.signals, pages: c.pages, rpm_sig: c.rpm_sig, bitrate: c.bitrate });
    renderAll(); setDirty(true);
    msg(`Préréglage ${PRESET_NAMES[b.dataset.preset]} chargé. Vérifie, puis Enregistrer.`, "ok");
  }));

  function renderAll() {
    cfg.led = Object.assign({}, LED_DEFAULT, cfg.led || {});
    renderPages(); renderAlarms(); renderLed(); renderGeneral(); renderSignals();
  }

  // ---------- actions ----------
  function save() {
    msg("");
    return API.save(cfg).then(() => { setDirty(false); msg("Enregistré. Le dash affiche les nouveaux réglages.", "ok"); });
  }
  $("td-save").addEventListener("click", () => save().catch(e => msg(e.message, "err")));
  $("td-off").addEventListener("click", () => {
    (dirty ? save() : Promise.resolve())
      .then(() => API.off())
      .then(() => { $("td-done").hidden = false; })
      .catch(e => msg(e.message, "err"));
  });
  let resetArmed = 0;
  $("td-reset").addEventListener("click", () => {
    const b = $("td-reset");
    if (Date.now() - resetArmed > 4000) {
      resetArmed = Date.now();
      b.textContent = "Confirmer : tout remettre d'usine ?";
      b.classList.add("td-warn");
      setTimeout(() => { b.textContent = "Remettre les réglages d'usine"; b.classList.remove("td-warn"); }, 4000);
      return;
    }
    resetArmed = 0;
    b.textContent = "Remettre les réglages d'usine"; b.classList.remove("td-warn");
    API.reset().then(c => { cfg = c; renderAll(); setDirty(false); msg("Réglages d'usine remis.", "ok"); }).catch(e => msg(e.message, "err"));
  });

  // ---------- valeurs en direct ----------
  function poll() {
    API.live().then(l => {
      $("td-live").textContent = `${l.fps} trames/s`;
      document.querySelectorAll("[data-live]").forEach(el => {
        const i = +el.dataset.live, v = l.vals[i], s = cfg && cfg.signals[i];
        el.textContent = v === null || v === undefined || !s ? "--" : `${(+v).toFixed(s.dec)} ${s.unit}`.trim();
      });
    }).catch(() => { $("td-live").textContent = "dash injoignable"; });
  }

  function load() {
    $("td-done").hidden = true;
    msg("");
    return API.get().then(c => { cfg = c; renderAll(); setDirty(false); }).catch(() => msg("Impossible de lire la config du dash.", "err"));
  }
  window.tdReload = load;
  load();
  setInterval(poll, 1000);
})();
