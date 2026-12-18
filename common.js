let DATA = null;

async function fetchScan(force=false){
  let d = null;
  try {
    const r = await fetch('/api/scan' + (force ? '?refresh=1' : ''));
    if (r.ok) d = await r.json();
  } catch(e) {}
  if (!d) {
    const r2 = await fetch('./latest_scan.json?t=' + Date.now());
    d = await r2.json();
  }
  DATA = d;
  const upd = document.getElementById('upd');
  if (upd) upd.textContent = 'Updated: ' + d.updated_at;
  return d;
}

function navBar(active){
  const items = [
    ['index.html', '🏠', 'Tools', 'home'],
    ['booster.html', '⚡', 'Booster', 'booster'],
    ['sectors.html', '🔄', 'Sectors', 'sectors'],
    ['swing.html', '📈', 'Swing', 'swing'],
    ['bigmoney.html', '🏦', 'Money', 'money'],
  ];
  return `<nav class="bnav">` + items.map(([href, ico, lbl, k]) =>
    `<a href="${href}" class="${active===k?'active':''}"><span style="font-size:16px">${ico}</span><span>${lbl}</span></a>`
  ).join('') + `</nav>`;
}

function stockBadgeHtml(s){
  let out = '';
  if (s.sl_hunt === 'HUNT_BUY') out += `<span class="pill p-g">SL HUNT BUY</span>`;
  if (s.sl_hunt === 'HUNT_SELL') out += `<span class="pill p-r">SL HUNT SELL</span>`;
  if (s.smart_money === 'INFLOW') out += `<span class="pill p-b">BIG MONEY+</span>`;
  if (s.smart_money === 'OUTFLOW') out += `<span class="pill p-y">MONEY OUT</span>`;
  return out;
}

function openStockModal(name, mode='AUTO'){
  const s = (DATA?.all_stocks || []).find(x => x.name === name);
  if (!s) return;
  const isSwing = mode === 'SWING';
  const isBull = isSwing ? true : (mode === 'BEAR' ? false : (mode === 'BULL' ? true : s.chg >= 0));
  const sl = isSwing ? (s.swing_sl || s.bull_sl) : (isBull ? s.bull_sl : s.bear_sl);
  const t1 = isSwing ? (s.swing_t1 || s.bull_t1) : (isBull ? s.bull_t1 : s.bear_t1);
  const t2 = isSwing ? (s.swing_t2 || s.bull_t2) : (isBull ? s.bull_t2 : s.bear_t2);

  let title = isBull ? '🟢 INTRADAY BUY SETUP' : '🔴 INTRADAY SELL SETUP';
  let msg = isBull ? `VWAP ₹${s.vwap} ke upar momentum.` : `VWAP ₹${s.vwap} ke neeche kamzori.`;
  let cls = isBull ? 'p-g' : 'p-r';

  if (isSwing) {
    title = '📈 1–2 DAY SWING / BTST';
    msg = `5D Trend: ${s.chg_5d>=0?'+':''}${s.chg_5d||0}% · Target +4% se +7.5% (Strict SL ke saath).`;
    cls = 'p-b';
  } else if (s.sl_hunt === 'HUNT_BUY') {
    title = '🎯 SL HUNT BUY (Trap Reversal)';
    msg = `Logon ke SL (PDL ₹${s.pdl}) kaat kar price wapas upar palta hai!`;
    cls = 'p-g';
  } else if (s.sl_hunt === 'HUNT_SELL') {
    title = '🎯 SL HUNT SELL (Trap Reversal)';
    msg = `Logon ke SL (PDH ₹${s.pdh}) kaat kar price wapas neeche aaya hai!`;
    cls = 'p-r';
  }

  let bg = document.getElementById('mbg');
  if (!bg) {
    bg = document.createElement('div');
    bg.id = 'mbg';
    bg.className = 'modal-bg';
    bg.onclick = e => { if (e.target === bg) bg.style.display = 'none'; };
    bg.innerHTML = '<div class="modal" id="mbody"></div>';
    document.body.appendChild(bg);
  }
  document.getElementById('mbody').innerHTML = `
    <div style="display:flex;justify-content:space-between;align-items:center">
      <div>
        <div style="font-size:17px;font-weight:800">${s.name} <span class="pill p-b">${s.sector}</span></div>
        <div style="font-size:11px;color:var(--m)">${s.full_name}</div>
      </div>
      <div style="text-align:right;font-weight:800;font-size:15px" class="${s.chg>=0?'up':'dn'}">${s.chg>=0?'+':''}${s.chg}%</div>
    </div>
    <div class="pill ${cls}" style="display:block;padding:10px;margin-top:10px;border-radius:10px">
      <div style="font-weight:800;font-size:13px">${title}</div>
      <div style="font-size:11px;margin-top:2px;font-weight:600">${msg}</div>
    </div>
    <div class="m-grid">
      <div class="m-box"><div class="m-lbl">CURRENT / VWAP</div><div class="m-val">₹${s.price}</div><div class="sub">VWAP: ₹${s.vwap}</div></div>
      <div class="m-box"><div class="m-lbl">STOP-LOSS (SL)</div><div class="m-val dn">₹${sl}</div><div class="sub">PDL: ₹${s.pdl||'-'}</div></div>
      <div class="m-box"><div class="m-lbl">TARGET 1</div><div class="m-val up">₹${t1}</div><div class="sub">PDH: ₹${s.pdh||'-'}</div></div>
      <div class="m-box"><div class="m-lbl">TARGET 2</div><div class="m-val up">₹${t2}</div><div class="sub">Vol: ${s.rvol}x · ₹${s.turnover_cr}Cr</div></div>
    </div>
    <button class="btn" style="width:100%;padding:10px" onclick="document.getElementById('mbg').style.display='none'">Close</button>`;
  bg.style.display = 'flex';
}
