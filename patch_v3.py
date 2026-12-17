#!/usr/bin/env python3
# Patch audit Gemblong Kalcer v3.
# Pakai: python3 patch_v3.py index.html   -> hasil: index.patched.html (file asli tidak diubah)
# Setiap penggantian harus cocok TEPAT 1x. Jika ada yang gagal, tidak ada file yang ditulis.
import sys

path = sys.argv[1] if len(sys.argv) > 1 else "index.html"
src = open(path, encoding="utf-8").read()
fails = []


def rep(old, new, label):
    global src
    n = src.count(old)
    if n != 1:
        fails.append(f"[{label}] ditemukan {n}x (harus 1x)")
        return
    src = src.replace(old, new)


# ---------- A. QRIS / QR (P0: inti pembayaran) ----------
rep(r'''5910UJI COBA6005BOGOR6304''', r'''5908UJI COBA6005BOGOR6304''', "A1 panjang tag 59 pada payload uji")

rep(r'''if (isFunc[r][c]) continue;''',
    r'''if ((r === 6 && (c === 6 || c === pos[pos.length - 1])) || (c === 6 && r === pos[pos.length - 1])) continue;''',
    "A2 pola penjajaran (versi >= 7)")

rep(r'''for (let i = 0; i <= 5; i++) grid[8][i] = (bits >> i) & 1;''', r'''for (let i = 0; i <= 5; i++) grid[i][8] = (bits >> i) & 1;''', "A3a format")
rep(r'''grid[8][7] = (bits >> 6) & 1;''', r'''grid[7][8] = (bits >> 6) & 1;''', "A3b format")
rep(r'''grid[7][8] = (bits >> 8) & 1;''', r'''grid[8][7] = (bits >> 8) & 1;''', "A3c format")
rep(r'''for (let i = 9; i < 15; i++) grid[14 - i][8] = (bits >> i) & 1;''', r'''for (let i = 9; i < 15; i++) grid[8][14 - i] = (bits >> i) & 1;''', "A3d format")
rep(r'''for (let i = 0; i < 8; i++) grid[size - 1 - i][8] = (bits >> i) & 1;''', r'''for (let i = 0; i < 8; i++) grid[8][size - 1 - i] = (bits >> i) & 1;''', "A3e format")
rep(r'''for (let i = 8; i < 15; i++) grid[8][size - 15 + i] = (bits >> i) & 1;''', r'''for (let i = 8; i < 15; i++) grid[size - 15 + i][8] = (bits >> i) & 1;''', "A3f format")

rep(r'''return { encode, renderToCanvas };''', r'''return { encode, renderToCanvas, ALIGN };''', "A4 ekspor ALIGN")
rep(r'''canvas.style.height = cssPx + "px";''', r'''canvas.style.height = "auto";''', "A5 QR tidak gepeng")
rep(r'''canvas.style.width = cssPx + "px";''', r'''canvas.style.width = cssPx + "px"; canvas.style.maxWidth = "100%";''', "A5b")
rep(r'''const cv = $(".qr-card canvas");''', r'''const cv = $("#payContainer .qr-card canvas");''', "A6 selector simpan QR")

rep(r'''        return results;''', r'''        add("QR: info format (2 salinan), BCH, dan pola penjajaran", () => {
          const dyn = this.generateDynamic(sampleStatic, 15000);
          const g = QRMatrix.encode(dyn + dyn);
          const n = g.length;
          const rd = cells => cells.reduce((a, [r, c], i) => a | (g[r][c] << i), 0);
          const A = rd([[0,8],[1,8],[2,8],[3,8],[4,8],[5,8],[7,8],[8,8],[8,7],[8,5],[8,4],[8,3],[8,2],[8,1],[8,0]]);
          const B = rd([[8,n-1],[8,n-2],[8,n-3],[8,n-4],[8,n-5],[8,n-6],[8,n-7],[8,n-8],[n-7,8],[n-6,8],[n-5,8],[n-4,8],[n-3,8],[n-2,8],[n-1,8]]);
          if (A !== B) throw new Error("Dua salinan info format berbeda");
          let r = A ^ 0x5412;
          for (let i = 14; i >= 10; i--) if ((r >> i) & 1) r ^= 0x537 << (i - 10);
          if (r !== 0 || ((A ^ 0x5412) >> 13) !== 0) throw new Error("Info format bukan kode BCH ECC-M yang valid");
          const pos = QRMatrix.ALIGN[(n - 17) / 4];
          for (const a of pos) for (const b of pos) {
            if ((a === 6 && (b === 6 || b === pos[pos.length - 1])) || (b === 6 && a === pos[pos.length - 1])) continue;
            if (!(g[a][b] === 1 && g[a-1][b] === 0 && g[a-2][b] === 1 && g[a][b+1] === 0 && g[a][b+2] === 1)) throw new Error("Pola penjajaran (" + a + "," + b + ") rusak");
          }
        });
        return results;''', "A7 uji QR di Owner Check")

# ---------- B. Harga, keranjang, pesan ulang ----------
rep(r'''const formatRp = n => "Rp" + Math.round(Number(n) || 0).toLocaleString("id-ID");''',
    r'''const formatRp = n => { const v = Math.round(Number(n) || 0); return (v < 0 ? "-Rp" : "Rp") + String(Math.abs(v)).replace(/\B(?=(\d{3})+(?!\d))/g, "."); };''',
    "B1 format Rupiah tanpa bergantung ICU")

rep(r'''const rebuilt = { k: item.k, type: item.type, ref: item.ref || "", items: { ...item.items }, qty: item.qty, boxMeta: safeMeta };''',
    r'''const rebuilt = { k: item.k, type: item.type, ref: item.ref || "", items: { ...item.items }, qty: item.qty, boxMeta: safeMeta };
          if (item.type === "p") { rebuilt.items = { [item.ref]: 1 }; rebuilt.k = "p:" + item.ref; }
          else if (item.type === "b") { rebuilt.items = { ...bMap[item.ref].items }; rebuilt.k = "b:" + item.ref; }
          else if (!CONFIG.boxSizes.some(z => z.cap === Object.values(rebuilt.items).reduce((a, b) => a + b, 0))) continue;''',
    "B2 kanonikalisasi baris keranjang (anti-tamper localStorage)")

rep(r'''loadAndSanitize() {''', r'''sanitizeLine(item) {
        if (!item || !["p", "b", "x"].includes(item.type) || !item.items || typeof item.items !== "object") return null;
        let items, k;
        if (item.type === "p") {
          const p = Catalog.map[item.ref];
          if (!p || p.hidden) return null;
          items = { [item.ref]: 1 }; k = "p:" + item.ref;
        } else if (item.type === "b") {
          const b = Catalog.bundleMap()[item.ref];
          if (!b) return null;
          items = { ...b.items }; k = "b:" + item.ref;
        } else {
          items = {}; let tot = 0;
          for (const [id, n] of Object.entries(item.items)) {
            const p = Catalog.map[id];
            if (!p || p.hidden || p.allowInCustomBox === false || !Number.isInteger(n) || n < 1 || n > 10) return null;
            items[id] = n; tot += n;
          }
          if (!CONFIG.boxSizes.some(z => z.cap === tot)) return null;
          const m = item.boxMeta || {};
          const addons = Array.isArray(m.addons) ? m.addons.filter(a => CONFIG.boxAddons.some(x => x.id === a && x.active)) : [];
          const meta = { title: String(m.title || "").slice(0, 32), theme: CONFIG.boxThemes.includes(m.theme) ? m.theme : CONFIG.boxThemes[0], addons };
          k = "x:" + tot + ":" + Object.keys(items).sort().map(i => i + "=" + items[i]).join(",") + ":" + addons.join("+") + ":" + meta.theme + ":" + meta.title;
          return { k, type: "x", ref: "", items, boxMeta: meta };
        }
        return { k, type: item.type, ref: item.ref, items, boxMeta: null };
      },

      loadAndSanitize() {''', "B3 sanitizeLine")

rep(r'''if (Cart.addLine(item, item.qty)) added++;''',
    r'''{ const ln = Cart.sanitizeLine(item); if (ln && Cart.addLine(ln, Number(item && item.qty))) added++; }''',
    "B4 pesan ulang lewat sanitizer")
rep(r'''const reorderItems = State.orderSnapshot.lines.map(''', r'''const reorderItems = State.cart.map(''', "B5 pesan ulang menyimpan ref & boxMeta")
rep(r'''+ ":" + addons.join("+") + ":" + title;''', r'''+ ":" + addons.join("+") + ":" + theme + ":" + title;''', "B6 kunci kotak memuat tema")
rep(r'''if (s >= 1 && !State.cart.length) return;''', r'''if (s >= 1 && (!State.cart.length || $("#go").disabled)) return;''', "B7 minimal order ditegakkan")

# Validasi CONFIG saat start
rep(r'''const Catalog = {''', r'''const CONFIG_ISSUES = [];
    (function () {
      const seen = new Set();
      for (let i = 0; i < CONFIG.products.length; i++) {
        const p = CONFIG.products[i];
        if (!p || typeof p.id !== "string" || seen.has(p.id) || !Number.isFinite(p.price) || p.price < 0) {
          CONFIG_ISSUES.push("Produk dibuang (ID duplikat/harga tidak valid): " + (p && p.id));
          CONFIG.products.splice(i--, 1); continue;
        }
        seen.add(p.id);
      }
      Object.keys(CONFIG.vouchers).forEach(code => {
        const v = CONFIG.vouchers[code];
        if (!/^[A-Z0-9]+$/.test(code) || !(v.pct > 0 || v.flat > 0)) { CONFIG_ISSUES.push("Voucher tidak valid dinonaktifkan: " + code); v.active = false; }
      });
    })();

    const Catalog = {''', "B8 validasi CONFIG")
rep(r'''if (!CONFIG.launch.addressVerified) issues.push("Alamat toko belum terverifikasi (launch.addressVerified = false).");''',
    r'''if (!CONFIG.launch.addressVerified) issues.push("Alamat toko belum terverifikasi (launch.addressVerified = false).");
      CONFIG_ISSUES.forEach(t => issues.push(t));''', "B9 tampilkan temuan CONFIG")

# ---------- C. Pembayaran & WhatsApp ----------
rep(r'''function createOrderSnapshot() {''', r'''function cartSig() {
      return JSON.stringify(State.cart.map(l => [l.k, l.qty])) + "|" + PricingEngine.calculate(true, true).total;
    }

    function createOrderSnapshot() {''', "C1 tanda tangan keranjang")
rep(r'''date: $("#fulfilDate").value,''', r'''date: $("#fulfilDate").value,
        sig: cartSig(),''', "C2 simpan sig di snapshot")
rep(r'''unit: PricingEngine.unitPrice(l), items: { ...l.items } })),''', r'''unit: PricingEngine.unitPrice(l), items: { ...l.items }, boxMeta: l.boxMeta || null })),''', "C3 snapshot memuat boxMeta")
rep(r'''return `${base} (${sub})`;''', r'''const meta = l.boxMeta ? `; Tema: ${l.boxMeta.theme}${l.boxMeta.addons.length ? "; Tambahan: " + l.boxMeta.addons.map(a => (CONFIG.boxAddons.find(x => x.id === a) || {}).name || a).join(", ") : ""}` : "";
        return `${base} (${sub}${meta})`;''', "C4 pesan WA memuat tema/tambahan kotak")
rep(r'''if (!compact && full.length > 1500) return buildWhatsAppOrderText(snap, true);''',
    r'''if (!compact && encodeURIComponent(full).length > 1800) return buildWhatsAppOrderText(snap, true);''', "C5 batas URL berdasar panjang ter-encode")
rep(r'''$("#waWarn").hidden = waOk;''', r'''const tooLong = waOk && encodeURIComponent(msg).length > 1900;
      $("#waWarn").hidden = waOk && !tooLong;''', "C6a")
rep(r'''$("#waWarn").textContent = "Nomor WhatsApp toko belum dikonfigurasi.";''',
    r'''$("#waWarn").textContent = waOk ? "Pesan cukup panjang. Jika WhatsApp memotong isinya, pakai tombol Salin Pesan lalu tempel di chat." : "Nomor WhatsApp toko belum dikonfigurasi.";''', "C6b")
rep(r'''$("#waGo").addEventListener("click", () => {''', r'''$("#waGo").addEventListener("click", ev => {
      if (State.orderSnapshot && State.orderSnapshot.sig !== cartSig()) {
        ev.preventDefault(); enterPaymentAndSendStep();
        showToast("Isi keranjang berubah. Total dan pesan sudah diperbarui, periksa lalu kirim lagi.");
        return;
      }''', "C7 hitung ulang saat kirim")
rep(r'''State.paymentStatus = "Bukti dikirim ke WhatsApp (menunggu konfirmasi penjual)";''',
    r'''if (snap.sig !== cartSig()) { enterPaymentAndSendStep(); return showToast("Isi keranjang berubah. Nominal diperbarui, periksa lalu klik lagi."); }
        if (State.proofRef === snap.ref && !State.proofArmed) { State.proofArmed = true; $("#dupWarn").hidden = false; return showToast("Bukti untuk kode ini sudah dibuka. Klik sekali lagi bila memang perlu."); }
        State.proofRef = snap.ref; State.proofArmed = false;
        State.paymentStatus = "Bukti dikirim ke WhatsApp (menunggu konfirmasi penjual)";''', "C8 cegah buka bukti ganda")

# ---------- D. Tanggal WIB ----------
rep(r'''const now = new Date();''', r'''const now = new Date(Date.now() + 7 * 3600000); // geser ke WIB, baca pakai getUTC*''', "D1")
rep(r'''const wibHour = (now.getUTCHours() + 7) % 24;''', r'''const wibHour = now.getUTCHours();''', "D2")
rep(r'''dateInput.min = isoMin;''', r'''dateInput.min = isoMin;
      dateInput.max = new Date(now.getTime() + 90 * 86400000).toISOString().slice(0, 10);''', "D3")
rep(r'''if (CONFIG.fulfilment.blackoutDates.includes(chosenDate))''',
    r'''if ($("#fulfilDate").max && chosenDate > $("#fulfilDate").max) return ["fulfilDate", "Tanggal terlalu jauh. Pilih tanggal yang lebih dekat."];
      if (CONFIG.fulfilment.blackoutDates.includes(chosenDate))''', "D4")
rep(r'''const today = new Date().toISOString().slice(0, 10);''', r'''const today = new Date(Date.now() + 7 * 3600000).toISOString().slice(0, 10);''', "D5 banner PO memakai tanggal WIB")

# ---------- E. Interaksi, scroll, aksesibilitas ----------
rep(r'''function lockBodyScroll(lock) {''', r'''let scrollLocks = 0;
    function lockBodyScroll(lock) {
      if (lock ? scrollLocks++ > 0 : (scrollLocks = Math.max(0, scrollLocks - 1)) > 0) return;''', "E1 kunci scroll bertumpuk")
rep(r'''if ($("#drawer").hidden) return;''', r'''if ($("#drawer").hidden || !$("#drawer").classList.contains("open")) return;''', "E2 closeCart tidak ganda")
rep(r'''if (e.key === "Escape") { closeModal(); closeCart(); if ($("#hd").classList.contains("open")) Actions.menu(); }''',
    r'''if (e.key === "Escape") { if (!$("#modalWrap").hidden) closeModal(); else if ($("#drawer").classList.contains("open")) closeCart(); else if ($("#hd").classList.contains("open")) Actions.menu(); }''', "E3 Esc menutup satu lapisan")
rep(r'''} else if (e.key.toLowerCase() === "c") {''',
    r'''} else if (!e.ctrlKey && !e.metaKey && !e.altKey && $("#modalWrap").hidden && !$("#drawer").classList.contains("open") && String(e.key).toLowerCase() === "c") {''', "E4 Ctrl+C tidak membuka keranjang")
rep(r'''aria-label="Ubah ke Mode Gig Malam"''', r'''aria-label="Mode Gig Malam"''', "E5 label tombol tema")

rep(r'''
    init();
  </script>''', r'''
    $("#f").addEventListener("submit", e => e.preventDefault());
    $("#modalWrap").addEventListener("click", e => { if (e.target === e.currentTarget) closeModal(); });
    document.addEventListener("click", e => { if (e.target.closest("#tiltCard") && !e.target.closest("button")) Actions.flipSpot(); });
    init();
  </script>''', "E6 submit form, klik latar modal, ketuk kartu untuk balik")

# ---------- F. CSS tambahan, favicon, anti-kedip tema ----------
rep(r'''</head>''', r'''<style id="patch-v3">
    /* body tidak boleh overflow-x:hidden bersama html (merusak sticky di iOS 14-15) */
    body { overflow-x: visible !important; }
    /* scroll vertikal tetap jalan saat jari mulai dari area hero */
    .art { touch-action: pan-y pinch-zoom; }
    .st.out { color: var(--tx); opacity: .72; }
    /* pengganti inset:0 untuk Safari < 14.1 */
    #dim, .modal-wrap, #confettiCanvas { top: 0; right: 0; bottom: 0; left: 0; }
    @media (max-width: 380px) { .db { padding-left: 12px; padding-right: 12px; } #payContainer { padding: 8px; } .qr-card { padding: 8px; } }
    /* pengganti aspect-ratio untuk iOS 14 */
    @supports not (aspect-ratio: 1) {
      .pic::before { content: ""; grid-area: 1 / 1; padding-top: 80%; }
      .pic > * { grid-area: 1 / 1; }
      .art::before { content: ""; grid-area: 1 / 1; padding-top: 100%; }
      .art > #heroMedia { grid-area: 1 / 1; }
      .slot::before { content: ""; grid-area: 1 / 1; padding-top: 100%; }
      .slot > * { grid-area: 1 / 1; }
    }
  </style>
  <script>try{var t=JSON.parse(localStorage.getItem("gk_theme_v3"));if(t==="dark"||t==="light")document.documentElement.setAttribute("data-theme",t)}catch(e){}</script>
</head>''', "F1 CSS tambahan + anti-kedip tema")

import re
fav = '<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns=\'http://www.w3.org/2000/svg\' viewBox=\'0 0 100 100\'%3E%3Ccircle cx=\'50\' cy=\'50\' r=\'40\' fill=\'%23B65A32\' stroke=\'%2325221F\' stroke-width=\'8\'/%3E%3Ccircle cx=\'50\' cy=\'50\' r=\'14\' fill=\'%23F4E7CE\' stroke=\'%2325221F\' stroke-width=\'6\'/%3E%3C/svg%3E">\n'
new_src, n = re.subn(r'<link rel="icon" href="[^\n]*\n', lambda m: fav, src, count=1)
if n != 1:
    fails.append("[F2 favicon] tidak ditemukan")
else:
    src = new_src

if fails:
    print("GAGAL, tidak ada file ditulis:")
    for f in fails:
        print(" -", f)
    sys.exit(1)

out = path.rsplit(".", 1)[0] + ".patched.html"
open(out, "w", encoding="utf-8").write(src)
print("Selesai ->", out)
