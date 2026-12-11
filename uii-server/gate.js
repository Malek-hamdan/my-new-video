// ---- Gate log: the security guard records the trucks loaded ----
// The date and time are the server's (Ghana time) at the moment of saving. A guard with no other work sees only this
// screen; the administrator opens it from the Gate button, can look at any day, and can delete an entry.
(function () {
  "use strict";
  var API = "/api/gate/", S = { boot: null, v: {}, off: 0, tab: "load", day: "", data: null }, root = null, screen = null, dlg = null, dlgCard = null, btn = null, tick = null;
  var DAYN = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"], MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  function el(tag, cls, text) { var e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }
  function api(method, path, data) {
    return fetch(API + path, { method: method, credentials: "same-origin", cache: "no-store",
      headers: data !== undefined ? { "Content-Type": "application/json", "X-UII": "1" } : { "X-UII": "1" },
      body: data !== undefined ? JSON.stringify(data) : undefined
    }).then(function (r) { return r.json().catch(function () { return {}; }).then(function (j) { if (!r.ok) throw { status: r.status }; return j; }); });
  }
  function say(t, k) { if (window.uiiSay) window.uiiSay(t, k); }
  function num(n) { return Number(n).toLocaleString("en-US", { maximumFractionDigits: 2 }); }
  function p2(n) { return (n < 10 ? "0" : "") + n; }
  // Ghana time is UTC; the clock follows the server's
  function gNow() { return new Date(Date.now() + S.off); }
  function hm(d) { return p2(d.getUTCHours()) + ":" + p2(d.getUTCMinutes()); }
  function dayLong(d) { return DAYN[d.getUTCDay()] + " " + d.getUTCDate() + " " + MON[d.getUTCMonth()] + " " + d.getUTCFullYear(); }
  function today() { return gNow().toISOString().slice(0, 10); }
  function load() {
    return api("GET", "day" + (S.v.admin && S.day ? "?d=" + S.day : "")).then(function (j) { S.off = j.now - Date.now(); S.data = j; if (j.trucks) S.boot.trucks = j.trucks; if (j.wa !== undefined) S.boot.wa = j.wa; render(); }, function () { render("Could not load. Check the connection."); });
  }
  function field(lab, input) { var w = el("div", "gt-f"); w.appendChild(el("label", null, lab)); w.appendChild(input); return w; }
  function inp(ph, mode, max) { var i = el("input", "gt-in"); i.placeholder = ph || ""; if (mode) i.inputMode = mode; if (max) i.maxLength = max; i.autocomplete = "off"; return i; }
  function render(err) {
    var host = root.querySelector(".gt-body"); host.textContent = "";
    var d = gNow(), isToday = !S.v.admin || !S.day || S.day === today();
    // the clock
    var clock = el("div", "gt-clock"); clock.appendChild(el("b", "gt-date", dayLong(d))); clock.appendChild(el("span", "gt-time", hm(d)));
    clock.appendChild(el("span", "gt-tz", "Ghana time"));
    host.appendChild(clock);
    if (S.v.admin) {
      var pick = el("div", "gt-pick"), di = el("input", "gt-in"); di.type = "date"; di.value = S.day || today(); di.max = today();
      di.addEventListener("change", function () { S.day = di.value; load(); });
      pick.appendChild(el("span", null, "Day")); pick.appendChild(di); host.appendChild(pick);
    }
    if (err) { host.appendChild(el("p", "gt-err", err)); return; }
    var j = S.data || { loads: [], mass: [] };
    if (isToday && (S.v.guard || S.v.admin)) host.appendChild(loadForm());
    var list = j.loads, sum = el("div", "gt-sum");
    function tile(v, l) { var t = el("div"); t.appendChild(el("b", null, v)); t.appendChild(el("span", null, l)); sum.appendChild(t); }
    var when = isToday ? " today" : "";
    if (S.tab === "load") { tile(String(list.length), (list.length === 1 ? "truck" : "trucks") + when); tile(num(list.reduce(function (a, x) { return a + (x.pallets || 0) + (x.parts ? x.parts.length : 0); }, 0)), "pallets" + when);
      tile(num(list.reduce(function (a, x) { return a + x.cartons; }, 0)), "cartons" + when); tile(num(Math.round(list.reduce(function (a, x) { return a + (x.kg || 0); }, 0) / 10) / 100) + " t", "weight" + when); }
    host.appendChild(sum);
    var card = el("div", "gt-card"); card.appendChild(el("h3", null, isToday ? "Today" : dayLong(new Date(S.day + "T12:00:00Z"))));
    if (!list.length) card.appendChild(el("p", "gt-mu", "Nothing recorded."));
    list.forEach(function (x) {
      var it = el("div", "gt-it"), l = el("div"), t = new Date(x.ts);
      if (S.tab === "load") { l.appendChild(el("b", null, x.truck + " \u00B7 " + x.product + (x.batch && !(x.lines && x.lines.length) ? " \u00B7 Batch " + bt(x.batch) : ""))); l.appendChild(el("div", "gt-mu", hm(t) + (x.driver ? " \u00B7 " + x.driver : "") + " \u00B7 by " + x.name));
        if (x.lines && x.lines.length) x.lines.forEach(function (ln) { l.appendChild(el("div", "gt-mu", (ln.product ? ln.product + " \u00B7 " : "") + bt(ln.batch) + ": " + num(ln.pallets) + (ln.pallets === 1 ? " pallet" : " pallets") + ln.parts.map(function (p) { return " + " + num(p); }).join(""))); });
        else if (x.pallets != null) l.appendChild(el("div", "gt-mu", num(x.pallets) + (x.pallets === 1 ? " pallet" : " pallets") + (x.parts && x.parts.length ? x.parts.map(function (p) { return " + " + num(p); }).join("") : x.loose ? " + " + num(x.loose) + " loose" : "")));
        l.appendChild(el("div", "gt-mu", num(x.kg) + " kg")); }
      it.appendChild(l);
      var r = el("div", "gt-r"); r.appendChild(el("span", "gt-v", num(x.cartons) + " ctn"));
      var waRow = null;
      if (S.boot.wa) {
        // WhatsApp opens on the set number with the message written; the guard only presses Send
        var wa = el("a", "gt-wa", "Send on WhatsApp"); wa.href = "https://wa.me/" + S.boot.wa + "?text=" + encodeURIComponent(waText(x)); wa.target = "_blank"; wa.rel = "noopener";
        waRow = wa;
      }
      if (S.v.admin) {
        var del = el("button", "gt-del", "Delete"); del.type = "button";
        del.addEventListener("click", function () {
          if (!window.confirm("Delete this entry?")) return;
          api("POST", "del", { kind: S.tab, id: x.id }).then(function () { say("Gate entry deleted"); load(); }, function () { say("Not deleted. Try again.", "error"); });
        });
        r.appendChild(del);
      }
      it.appendChild(r); if (S.boot.wa && waRow) it.appendChild(waRow); card.appendChild(it);
    });
    host.appendChild(card);
    if (S.v.admin) { host.appendChild(waCard()); host.appendChild(truckCard()); }
  }
  // the message sent on WhatsApp for one loading
  // a batch shows as one number: 63151489 (older entries were saved as 6315 1489)
  function bt(b) { return String(b || "").replace(/(\d) (\d)/g, "$1$2"); }
  function waText(x) {
    // WhatsApp shows *text* in bold; one block for the truck, one for each batch, one for the totals
    var t = new Date(x.ts), out = ["*UII – TRUCK LOADED*", "", "*Date:* " + dayLong(t) + ", " + hm(t), "*Truck:* " + x.truck];
    if (x.driver) out.push("*Driver:* " + x.driver);
    var ls = x.lines && x.lines.length ? x.lines : [{ product: x.product, batch: x.batch, pallets: x.pallets || 0, parts: x.parts || [], cartons: x.cartons }];
    ls.forEach(function (ln) {
      out.push("");
      out.push("*" + (ln.product ? ln.product + " – " : "") + "Batch " + bt(ln.batch) + "*");
      out.push(num(ln.pallets) + (ln.pallets === 1 ? " pallet" : " pallets") + (ln.parts || []).map(function (p) { return " + " + num(p); }).join("") + " = " + num(ln.cartons) + " cartons");
    });
    out.push(""); out.push("*Total:* " + num(x.cartons) + " cartons"); out.push("*Weight:* " + num(x.kg) + " kg");
    return out.join("\n");
  }
  // the administrator: the WhatsApp number loadings are sent to
  function waCard() {
    var c = el("div", "gt-card"); c.appendChild(el("h3", null, "WhatsApp number"));
    c.appendChild(el("p", "gt-mu", S.boot.wa ? "Each loading has a Send on WhatsApp button that opens this number with the message written." : "Not set: the Send on WhatsApp button does not show yet."));
    var n = inp("e.g. 233241234567", "tel", 20), msg = el("p", "gt-err"); n.value = S.boot.wa || "";
    var row = el("div", "gt-row"); row.appendChild(field("Number with country code (no + or 0 in front)", n)); c.appendChild(row);
    var b = saveBtn("Save number", function () {
      b.disabled = true; msg.textContent = "";
      api("POST", "whatsapp", { number: n.value }).then(function (j) { S.boot.wa = j.wa; say(j.wa ? "WhatsApp number saved" : "WhatsApp number removed"); render(); },
        function () { b.disabled = false; msg.textContent = "Write the number with the country code, e.g. 233241234567."; });
    });
    b.classList.add("gt-save2"); c.appendChild(b); c.appendChild(msg); return c;
  }
  // the administrator's list of trucks (the guard picks from it)
  function truckCard() {
    var c = el("div", "gt-card"); c.appendChild(el("h3", null, "Trucks"));
    if (!S.boot.trucks.length) c.appendChild(el("p", "gt-mu", "No trucks yet. Add them below."));
    S.boot.trucks.forEach(function (t) {
      var it = el("div", "gt-it"), l = el("div"); l.appendChild(el("b", null, t.truck)); l.appendChild(el("div", "gt-mu", t.owner)); it.appendChild(l);
      var del = el("button", "gt-del", "Remove"); del.type = "button";
      del.addEventListener("click", function () {
        if (!window.confirm("Remove " + t.truck + " (" + t.owner + ") from the list? Its past loadings stay.")) return;
        api("POST", "truck-del", { id: t.id }).then(function (j) { S.boot.trucks = j.trucks; render(); }, function () { say("Not removed. Try again.", "error"); });
      });
      var r = el("div", "gt-r"); r.appendChild(del); it.appendChild(r); c.appendChild(it);
    });
    var pl = inp("e.g. GT-9385", "", 30), ow = inp("e.g. Moses", "", 60), msg = el("p", "gt-err");
    var row = el("div", "gt-row gt-add"); row.appendChild(field("Truck number", pl)); row.appendChild(field("Owner", ow)); c.appendChild(row);
    var b = saveBtn("Add truck", function () {
      msg.textContent = "";
      if (!pl.value.trim() || !ow.value.trim()) { msg.textContent = "Write the truck number and its owner."; return; }
      b.disabled = true;
      api("POST", "truck", { truck: pl.value, owner: ow.value }).then(function (j) { S.boot.trucks = j.trucks; say("Truck added"); render(); },
        function (e) { b.disabled = false; msg.textContent = e && e.status === 409 ? "That truck is already in the list." : "Not added. Try again."; });
    });
    b.classList.add("gt-save2"); c.appendChild(b); c.appendChild(msg);
    // many at once: paste lines like "Moses GT-9385" (the owner, then the truck number)
    var pl2 = el("textarea", "gt-in gt-paste"); pl2.rows = 4; pl2.placeholder = "Paste a list, one truck a line:\nMoses GT-9385\nJohn GT-9162";
    var msg2 = el("p", "gt-err"), b2 = saveBtn("Add all", function () {
      var rows = pl2.value.split(/\n+/).map(function (l) { return l.trim(); }).filter(Boolean), items = [], bad = [];
      rows.forEach(function (l) {
        var m = l.match(/^(.*?)[\s,:-]+([A-Za-z]{1,3}[\s-]?\d[\w-]*)$/);
        if (m && m[1].trim()) items.push({ owner: m[1].trim(), truck: m[2].toUpperCase().replace(/\s+/g, "-") }); else bad.push(l);
      });
      if (!items.length) { msg2.textContent = "Write each truck as: owner, then truck number."; return; }
      b2.disabled = true; msg2.textContent = "";
      var added = 0, skipped = [];
      items.reduce(function (pr, it) {
        return pr.then(function () { return api("POST", "truck", it).then(function (j) { added++; S.boot.trucks = j.trucks; }, function () { skipped.push(it.truck); }); });
      }, Promise.resolve()).then(function () {
        say(added + (added === 1 ? " truck added" : " trucks added")); render();
        var m2 = root.querySelector(".gt-paste-msg"); if (m2 && (skipped.length || bad.length)) m2.textContent = (skipped.length ? "Already in the list: " + skipped.join(", ") + ". " : "") + (bad.length ? "Not understood: " + bad.join(" | ") : "");
      });
    });
    b2.classList.add("gt-save2"); msg2.className = "gt-err gt-paste-msg";
    c.appendChild(el("h3", "gt-h3b", "Add many at once")); c.appendChild(pl2); c.appendChild(b2); c.appendChild(msg2);
    return c;
  }
  function saveBtn(label, go) { var b = el("button", "gt-save", label); b.type = "button"; b.addEventListener("click", go); return b; }
  // part pallets: two digits each, the + is put in by itself (5 cartons is written 05); deleting takes it away again
  function autoPlus(input, after) {
    input.addEventListener("input", function (e) {
      var del = !!(e && e.inputType && e.inputType.indexOf("delete") === 0), out = [];
      input.value.replace(/[^\d+]/g, "").split("+").forEach(function (g) { while (g.length > 2) { out.push(g.slice(0, 2)); g = g.slice(2); } out.push(g); });
      var v = out.filter(function (g, i) { return g !== "" || i === out.length - 1; }).join("+");
      if (del) v = v.replace(/\+$/, ""); else if (/\d\d$/.test(v)) v += "+";
      input.value = v; after();
    });
  }
  // one batch on the truck: its code (the middle part), its full pallets and its part pallets
  function batchLine(n, onChange, onRemove, product) {
    var box = el("div", "gt-bl"), head = el("div", "gt-bl-h"), y = String(gNow().getUTCFullYear() % 10), pr = el("select", "gt-in");
    S.boot.products.forEach(function (p) { var o = el("option", null, p); o.value = p; pr.appendChild(o); });
    if (product) pr.value = product;
    var code = inp("e.g. 210", "numeric", 6), full = el("b", "gt-bl-full", ""), pa = inp("0", "numeric", 4), lo = inp("e.g. 20 12", "numeric", 60), lp = el("div", "gt-parts");
    head.appendChild(el("span", "gt-bl-n", "Batch " + n)); head.appendChild(full);
    if (onRemove) { var rm = el("button", "gt-del", "Remove"); rm.type = "button"; rm.addEventListener("click", function () { box.remove(); onRemove(); }); head.appendChild(rm); }
    box.appendChild(head);
    var r0 = el("div", "gt-row"); r0.appendChild(field("Product", pr)); box.appendChild(r0);
    var r = el("div", "gt-row"); r.appendChild(field("Batch code", code)); r.appendChild(field("Pallets (" + S.boot.perPallet + ")", pa)); box.appendChild(r);
    var r2 = el("div", "gt-row"), pf = field("Part pallets (cartons each)", lo); pf.appendChild(lp); r2.appendChild(pf); box.appendChild(r2);
    function parts() { return String(lo.value).split("+").map(function (x) { return parseInt(x, 10) || 0; }).filter(function (x) { return x > 0; }); }
    function upd() {
      code.value = code.value.replace(/\D/g, ""); pa.value = pa.value.replace(/\D/g, "");
      full.textContent = code.value ? y + code.value + S.boot.batchEnd : "";
      lp.textContent = ""; parts().forEach(function (x, i) { lp.appendChild(el("span", "gt-part", "Pallet " + (i + 1) + ": " + x)); });
      onChange();
    }
    code.addEventListener("input", upd); pa.addEventListener("input", upd); autoPlus(lo, upd);
    box.data = function () { return { product: pr.value, code: code.value, pallets: parseInt(pa.value, 10) || 0, parts: parts() }; };
    box.focusCode = function () { code.focus(); };
    return box;
  }
  function loadForm() {
    var c = el("div", "gt-card"); c.appendChild(el("h3", null, "New loading"));
    var tr = el("select", "gt-in"), ow = el("div", "gt-own", ""), calc = el("div", "gt-tot"), msg = el("p", "gt-err"), lines = el("div", "gt-lines");
    var t0 = el("option", null, S.boot.trucks.length ? "Choose the truck" : "No trucks yet"); t0.value = ""; tr.appendChild(t0);
    S.boot.trucks.forEach(function (t) { var o = el("option", null, t.truck + " · " + t.owner); o.value = t.id; tr.appendChild(o); });
    tr.addEventListener("change", function () { var t = S.boot.trucks.filter(function (x) { return x.id === tr.value; })[0]; ow.textContent = t ? "Owner: " + t.owner : ""; });
    function all() { return Array.prototype.map.call(lines.children, function (b) { return b.data(); }); }
    function cartons() { return all().reduce(function (a, d) { return a + d.pallets * S.boot.perPallet + d.parts.reduce(function (x, y) { return x + y; }, 0); }, 0); }
    function upd() { var k = cartons(); calc.textContent = num(k) + " cartons · " + num(Math.round(k * S.boot.cartonKg * 100) / 100) + " kg"; }
    function renumber() { Array.prototype.forEach.call(lines.children, function (b, i) { b.querySelector(".gt-bl-n").textContent = "Batch " + (i + 1); }); upd(); }
    // a new batch starts with the product of the one before it
    function addLine(first) { var prev = lines.lastElementChild, b = batchLine(lines.children.length + 1, upd, first ? null : renumber, prev ? prev.data().product : ""); lines.appendChild(b); upd(); return b; }
    var r1 = el("div", "gt-row"), tf = field("Truck", tr); tf.appendChild(ow); r1.appendChild(tf); c.appendChild(r1);
    c.appendChild(lines); addLine(true);
    var more = el("button", "gt-more", "+ Another batch"); more.type = "button";
    more.addEventListener("click", function () { addLine(false).focusCode(); });
    c.appendChild(more);
    var r4 = el("div", "gt-row"); r4.appendChild(field("Total (" + S.boot.cartonKg + " kg a carton)", calc)); c.appendChild(r4);
    var b = saveBtn("Save loading", function () {
      msg.textContent = "";
      var d = all();
      if (!tr.value) { msg.textContent = "Choose the truck."; tr.focus(); return; }
      for (var i = 0; i < d.length; i++) {
        if (!d[i].code) { msg.textContent = "Batch " + (i + 1) + ": write the batch code."; lines.children[i].focusCode(); return; }
        if (!(d[i].pallets || d[i].parts.length)) { msg.textContent = "Batch " + (i + 1) + ": write the pallets."; return; }
      }
      b.disabled = true;
      api("POST", "load", { truckId: tr.value, lines: d }).then(function () {
        say("Loading saved"); load();
      }, function () { b.disabled = false; msg.textContent = "Not saved. Check the connection and try again."; });
    });
    c.appendChild(b); c.appendChild(msg); return c;
  }
  // the clock moves on by itself; the list follows the day
  function startTick() {
    if (tick) return;
    var lastDay = today();
    tick = setInterval(function () {
      var shown = root && (S.v.only || (dlg && !dlg.hidden));
      if (!shown) return;
      var d = gNow(), t = root.querySelector(".gt-time"), dt = root.querySelector(".gt-date");
      if (t) t.textContent = hm(d); if (dt) dt.textContent = dayLong(d);
      if (today() !== lastDay) { lastDay = today(); if (!S.day || S.v.only) load(); }
    }, 5000);
  }
  // what the page shows follows the account open in it: when the administrator opens the guard's account,
  // they see exactly the guard's screen (the server still checks the real sign-in)
  var MAIN = ["receive", "transfer", "edit", "editRef", "delete", "order", "export", "backup", "activity", "users", "approve", "fixQty"];
  function view() {
    var u = window.uiiPageUser ? window.uiiPageUser() : null, p = u ? u.perms || {} : null;
    if (!p) return { admin: !!S.boot.admin, guard: !!S.boot.guard, only: !!S.boot.only, name: S.boot.name, acting: "" };
    var guard = !!p.security, admin = !!p.users;
    return { admin: admin, guard: guard, only: guard && !admin && !MAIN.some(function (k) { return p[k]; }), name: u.name || u.username, acting: u.acting || "" };
  }
  function buildScreen() {
    screen = el("div", "gt-screen"); screen.id = "gateScreen";
    var top = el("div", "gt-top"), l = el("div"); l.appendChild(el("b", null, "UII Gate")); l.appendChild(el("span", "gt-who", "")); top.appendChild(l);
    var out = el("button", "gt-out", "Sign out"); out.type = "button";
    out.addEventListener("click", function () {
      // inside someone's account: back to the administrator; otherwise sign out
      var back = document.querySelector(".imp-bar:not([hidden]) button");
      if (back) back.click(); else { var so = document.getElementById("signOut"); if (so) so.click(); }
    });
    top.appendChild(out); screen.appendChild(top); screen.appendChild(el("div", "gt-body"));
    document.body.appendChild(screen);
  }
  function buildDialog() {
    dlg = el("div", "confirm gt-dlg"); dlg.hidden = true; dlg.setAttribute("role", "dialog"); dlg.setAttribute("aria-modal", "true"); dlg.setAttribute("aria-label", "Gate log");
    dlgCard = el("div", "confirm-card gt-card-dlg");
    var head = el("div", "gt-dhead"); head.appendChild(el("strong", null, "Gate log")); var cl = el("button", "btn", "Close"); cl.type = "button";
    cl.addEventListener("click", function () { dlg.hidden = true; }); head.appendChild(cl); dlgCard.appendChild(head); dlgCard.appendChild(el("div", "gt-body"));
    dlg.appendChild(dlgCard); document.body.appendChild(dlg);
    dlg.addEventListener("keydown", function (e) { if (e.key === "Escape") dlg.hidden = true; });
    btn = el("button", "btn gt-btn", "Gate"); btn.type = "button"; btn.id = "gateBtn"; btn.hidden = true;
    btn.addEventListener("click", function () { S.day = ""; root = dlgCard; dlg.hidden = false; render(); load(); });
    var host = document.querySelector("header .header-actions"), theme = document.getElementById("themeBtn");
    if (host) host.insertBefore(btn, theme || host.firstChild);
  }
  function apply() {
    S.v = view();
    if (S.v.only) {
      if (!screen) buildScreen();
      screen.querySelector(".gt-who").textContent = "Security \u00B7 " + S.v.name;
      screen.querySelector(".gt-out").textContent = S.v.acting ? "Back to " + S.v.acting : "Sign out";
      screen.hidden = false; document.body.classList.add("gate-only");
      if (dlg) dlg.hidden = true; if (btn) btn.hidden = true;
      root = screen; S.day = ""; render(); load();
    } else {
      document.body.classList.remove("gate-only"); if (screen) screen.hidden = true;
      if (!dlg) buildDialog();
      btn.hidden = !(S.v.admin || S.v.guard); if (btn.hidden) dlg.hidden = true;
      root = dlgCard;
    }
  }
  function init() {
    api("GET", "boot").then(function (b) {
      S.boot = b; S.off = b.now - Date.now();
      if (!b.admin && !b.guard) return;
      apply(); startTick();
    }, function () {});
  }
  // the administrator opening someone's account (or going back) changes what is shown; the page may say so
  // before or after the gate has asked the server who is signed in
  window.addEventListener("uii-user", function () { if (S.boot && (S.boot.admin || S.boot.guard)) apply(); });
  if (window.claude && window.claude.use) window.claude.use("db").then(init);
})();
