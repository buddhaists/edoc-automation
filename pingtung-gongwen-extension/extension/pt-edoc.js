/*
 * 屏東縣電子公文系統（ode2022.pthg.gov.tw/ms/eDocM.html）ISOLATED world 介面與流程控制器
 * 整合共用模組：edition.js、sign-templates.js、background.js（parser.js / NSS 校網 / 純本機轉寄 / 存檔）。
 *
 * 【嚴格資安原則】
 * 1. 100% 瀏覽器本機運行、零外部 AI、絕不上傳公文內容。
 * 2. 絕不讀取、不儲存、不代填自然人憑證 PIN 碼或登入密碼。
 * 3. 既有便簽內容覆蓋前必先確認；批次歸檔開窗預設全部不勾選；「退回」永遠不自動送出。
 */
(function () {
  'use strict';
  if (window.__PT_GW_ISOLATED_LOADED__) return;
  window.__PT_GW_ISOLATED_LOADED__ = true;

  const REQ_TAG = '__PT_GW_REQ__';
  const RES_TAG = '__PT_GW_RES__';

  // ---------- 跨世界 RPC 橋接（ISOLATED <-> MAIN） ----------
  let reqSeq = 0;
  const pendingRpc = new Map();

  window.addEventListener('message', (ev) => {
    if (ev.source !== window || !ev.data || ev.data.__tag !== RES_TAG) return;
    const item = pendingRpc.get(ev.data.id);
    if (!item) return;
    pendingRpc.delete(ev.data.id);
    clearTimeout(item.timer);
    if (ev.data.ok) item.resolve(ev.data.data);
    else item.reject(new Error(ev.data.error || '執行失敗'));
  });

  function callMain(cmd, payload = {}, timeoutMs = 25000) {
    return new Promise((resolve, reject) => {
      const id = `ptgw_${++reqSeq}_${Date.now()}`;
      const timer = setTimeout(() => {
        pendingRpc.delete(id);
        reject(new Error(`操作逾時（${cmd}），請確認公文頁面是否正常回應`));
      }, timeoutMs);
      pendingRpc.set(id, { resolve, reject, timer });
      window.postMessage({ __tag: REQ_TAG, id, cmd, payload }, '*');
    });
  }

  function sendBg(msg) {
    return new Promise((resolve, reject) => {
      try {
        if (!chrome || !chrome.runtime || !chrome.runtime.sendMessage) {
          return reject(new Error('擴充功能已更新，請重新整理本分頁'));
        }
        chrome.runtime.sendMessage(msg, (res) => {
          const err = chrome.runtime.lastError;
          if (err) {
            if (/context invalidated/i.test(err.message || '')) showReloadBanner();
            return reject(new Error(err.message || '背景服務無回應'));
          }
          if (!res || res.ok === false) return reject(new Error((res && res.error) || '作業失敗'));
          resolve(res);
        });
      } catch (e) {
        if (/context invalidated/i.test(String(e))) showReloadBanner();
        reject(e);
      }
    });
  }

  // ---------- 樣式注入 ----------
  function injectStyles() {
    if (document.getElementById('ptgw-style')) return;
    const style = document.createElement('style');
    style.id = 'ptgw-style';
    style.textContent = `
      .ptgw-rowbar { display:flex; flex-wrap:wrap; gap:3px; margin-top:4px; align-items:center; }
      .ptgw-btn {
        appearance:none; border:1px solid transparent; border-radius:5px; padding:2px 6px;
        font-size:11px; line-height:1.35; font-weight:600; cursor:pointer; white-space:nowrap;
        font-family:"Microsoft JhengHei","Noto Sans TC",sans-serif; transition:filter .12s, transform .08s;
      }
      .ptgw-btn:hover { filter:brightness(0.93); }
      .ptgw-btn:active { transform:translateY(0.5px); }
      .ptgw-btn:disabled { opacity:.55; cursor:wait; }
      .ptgw-btn-sign { background:#7c2d12; color:#fff; }
      .ptgw-btn-review { background:#6d28d9; color:#fff; }
      .ptgw-btn-arch { background:#1d4ed8; color:#fff; }
      .ptgw-btn-post { background:#047857; color:#fff; }
      .ptgw-btn-save { background:#0f766e; color:#fff; }
      .ptgw-btn-email { background:#0369a1; color:#fff; }
      .ptgw-btn-ghost { background:#f8fafc; color:#1e293b; border-color:#cbd5e1; }

      .ptgw-due { display:inline-block; margin-left:4px; padding:1px 5px; border-radius:99px; font-size:10px; font-weight:700; vertical-align:middle; }
      .ptgw-due-red { background:#fee2e2; color:#991b1b; border:1px solid #fca5a5; }
      .ptgw-due-orange { background:#ffedd5; color:#9a3412; border:1px solid #fdba74; }
      .ptgw-due-yellow { background:#fef9c3; color:#854d0e; border:1px solid #fde047; }

      #ptgw-topbar, #ptgw-aolbar {
        position:fixed; z-index:99990; display:flex; flex-wrap:wrap; gap:6px; align-items:center;
        padding:6px 10px; border-radius:10px; background:rgba(255,255,255,0.97);
        border:1px solid #cbd5e1; box-shadow:0 6px 20px rgba(15,23,42,0.16);
        font-family:"Microsoft JhengHei","Noto Sans TC",sans-serif; font-size:12px; color:#0f172a;
      }
      #ptgw-topbar { top:54px; right:16px; }
      #ptgw-aolbar { top:54px; right:16px; border-color:#93c5fd; background:rgba(239,246,255,0.97); }
      .ptgw-brand { font-weight:800; color:#0f766e; font-size:12px; margin-right:2px; }
      .ptgw-stat-pill { background:#ecfdf5; color:#065f46; border:1px solid #a7f3d0; border-radius:99px; padding:2px 8px; font-size:11px; font-weight:700; cursor:pointer; }

      .ptgw-popover {
        position:fixed; z-index:100020; width:360px; max-width:92vw; max-height:82vh; overflow:auto;
        background:#fff; border:1px solid #cbd5e1; border-radius:12px;
        box-shadow:0 16px 36px rgba(15,23,42,0.24); padding:12px;
        font-family:"Microsoft JhengHei","Noto Sans TC",sans-serif; color:#0f172a; font-size:13px;
      }
      .ptgw-pop-head { display:flex; justify-content:space-between; align-items:center; margin-bottom:8px; padding-bottom:6px; border-bottom:1px solid #e2e8f0; }
      .ptgw-pop-title { font-weight:800; font-size:14px; color:#0f172a; }
      .ptgw-pop-close { border:none; background:#f1f5f9; border-radius:6px; padding:2px 8px; cursor:pointer; font-weight:700; }
      .ptgw-pop-sec { margin:8px 0; }
      .ptgw-pop-lbl { font-size:11px; font-weight:700; color:#475569; margin-bottom:4px; display:block; }
      .ptgw-chips { display:flex; flex-wrap:wrap; gap:5px; align-items:center; }
      .ptgw-chip {
        border:1px solid #cbd5e1; background:#f8fafc; color:#334155; border-radius:99px;
        padding:3px 9px; font-size:12px; cursor:pointer; font-weight:600;
      }
      .ptgw-chip.active { background:#0f766e; color:#fff; border-color:#0f766e; }
      .ptgw-cls-custom { width:68px; padding:3px 6px; border:1px solid #cbd5e1; border-radius:6px; font-size:12px; }
      .ptgw-tpl-item {
        display:block; width:100%; text-align:left; margin:4px 0; padding:7px 9px;
        border:1px solid #e2e8f0; border-radius:8px; background:#fff; cursor:pointer;
      }
      .ptgw-tpl-item:hover { background:#f0fdfa; border-color:#5eead4; }
      .ptgw-tpl-item.rec { background:#fffbeb; border-color:#f59e0b; }
      .ptgw-rec-badge { display:inline-block; background:#f59e0b; color:#fff; font-size:10px; font-weight:800; padding:1px 6px; border-radius:99px; margin-left:5px; }
      .ptgw-tpl-sub { display:block; font-size:11px; color:#64748b; margin-top:2px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }

      .ptgw-modal-back {
        position:fixed; inset:0; z-index:100050; background:rgba(15,23,42,0.5);
        display:flex; align-items:center; justify-content:center; padding:16px;
        font-family:"Microsoft JhengHei","Noto Sans TC",sans-serif;
      }
      .ptgw-modal {
        background:#fff; border-radius:14px; width:640px; max-width:96vw; max-height:88vh;
        display:flex; flex-direction:column; overflow:hidden; box-shadow:0 20px 48px rgba(15,23,42,0.3);
      }
      .ptgw-modal-hd { padding:12px 16px; background:#f8fafc; border-bottom:1px solid #e2e8f0; display:flex; justify-content:space-between; align-items:center; }
      .ptgw-modal-hd h3 { margin:0; font-size:15px; font-weight:800; color:#0f172a; }
      .ptgw-modal-bd { padding:14px 16px; overflow:auto; flex:1; font-size:13px; color:#1e293b; }
      .ptgw-modal-ft { padding:10px 16px; background:#f8fafc; border-top:1px solid #e2e8f0; display:flex; flex-wrap:wrap; gap:8px; justify-content:flex-end; align-items:center; }
      .ptgw-input, .ptgw-textarea {
        width:100%; box-sizing:border-box; border:1px solid #cbd5e1; border-radius:8px;
        padding:7px 9px; font-size:13px; font-family:inherit;
      }
      .ptgw-textarea { min-height:150px; resize:vertical; line-height:1.5; }
      .ptgw-arch-row { display:flex; gap:8px; align-items:flex-start; padding:7px 8px; border-bottom:1px solid #f1f5f9; }
      .ptgw-arch-row:hover { background:#f8fafc; }

      #ptgw-toast {
        position:fixed; right:18px; bottom:18px; z-index:100090; max-width:420px;
        padding:10px 14px; border-radius:10px; font-size:13px; font-weight:600;
        box-shadow:0 10px 28px rgba(15,23,42,0.25); display:none;
        font-family:"Microsoft JhengHei","Noto Sans TC",sans-serif; line-height:1.45;
      }
      #ptgw-toast.info { background:#1e293b; color:#fff; }
      #ptgw-toast.ok { background:#065f46; color:#fff; }
      #ptgw-toast.err { background:#991b1b; color:#fff; }
    `;
    document.head.appendChild(style);
  }

  let toastTimer = null;
  function showToast(text, kind = 'info', ms = 4200) {
    let el = document.getElementById('ptgw-toast');
    if (!el) {
      el = document.createElement('div');
      el.id = 'ptgw-toast';
      document.body.appendChild(el);
    }
    el.className = kind;
    el.textContent = text;
    el.style.display = 'block';
    clearTimeout(toastTimer);
    if (ms > 0) toastTimer = setTimeout(() => { el.style.display = 'none'; }, ms);
  }

  function showReloadBanner() {
    if (document.getElementById('ptgw-reload-banner')) return;
    const bar = document.createElement('div');
    bar.id = 'ptgw-reload-banner';
    bar.style.cssText = 'position:fixed;top:12px;left:50%;transform:translateX(-50%);z-index:100100;background:#fef3c7;border:2px solid #f59e0b;color:#78350f;padding:10px 16px;border-radius:10px;font-weight:700;font-family:"Microsoft JhengHei",sans-serif;box-shadow:0 8px 24px rgba(0,0,0,0.2);display:flex;gap:10px;align-items:center;';
    bar.innerHTML = '<span>⚡ 屏東公文小幫手已更新版本，請重新整理此分頁以啟用最新版！</span>';
    const btn = document.createElement('button');
    btn.className = 'ptgw-btn ptgw-btn-sign';
    btn.textContent = '🔄 立即重整';
    btn.onclick = () => location.reload();
    bar.appendChild(btn);
    document.body.appendChild(bar);
  }

  // ---------- 純本機本月省時統計 ----------
  async function bumpStat(kind) {
    try {
      const ym = `${new Date().getFullYear()}-${String(new Date().getMonth() + 1).padStart(2, '0')}`;
      const r = await chrome.storage.local.get('gwStats');
      const cur = (r && r.gwStats && r.gwStats.ym === ym)
        ? r.gwStats
        : { ym, sign: 0, archive: 0, post: 0, email: 0, save: 0 };
      cur[kind] = (Number(cur[kind]) || 0) + 1;
      await chrome.storage.local.set({ gwStats: cur });
      refreshStatPill(cur);
    } catch (e) { /* ignore */ }
  }

  function calcSavedMinutes(st) {
    if (!st) return 0;
    return Math.round((st.sign || 0) * 1.5 + (st.archive || 0) * 1 + (st.post || 0) * 4 + (st.email || 0) * 2 + (st.save || 0) * 1);
  }

  function refreshStatPill(st) {
    const pill = document.getElementById('ptgw-stat-pill');
    if (!pill) return;
    const m = calcSavedMinutes(st);
    pill.textContent = m > 0 ? `⏱ 本月省 ${m} 分` : '⏱ 省時統計';
  }

  async function loadStatPill() {
    try {
      const r = await chrome.storage.local.get('gwStats');
      refreshStatPill(r && r.gwStats);
    } catch (e) { /* ignore */ }
  }

  // ---------- 屏東分類號與保存年限輔助 ----------
  const IT_KWS = ['資訊', '網路', '資安', '無障礙', '電腦', '系統', '網站', '軟體', '硬體', '伺服器', '無線網路', 'Wi-Fi', '帳號', '個資', '數位', 'AI', '人工智慧', '平板', '生生用平板'];

  function getKeepYear(cls) {
    const map = window.GW_PT_KEEP_YEARS || (window.GW_EDITION && window.GW_EDITION.keepYears) || {};
    return map[String(cls || '').trim()] || '5';
  }

  function getUserClasses() {
    const configured = Array.isArray(window.GW_FILE_CLASSES) ? window.GW_FILE_CLASSES.filter((c) => c && c.cls) : [];
    if (configured.length) return configured;
    return [
      { cls: '415', name: '總務經常性業務', caseNo: '01' },
      { cls: '611', name: '資訊業務', caseNo: '01' },
      { cls: '113', name: '研習培訓', caseNo: '01' },
    ];
  }

  function guessDefaultClass(subject) {
    const list = getUserClasses();
    const subj = String(subject || '');
    if (IT_KWS.some((k) => subj.includes(k))) {
      const has611 = list.find((c) => c.cls === '611');
      if (has611) return has611.cls;
      return '611';
    }
    return list[0].cls;
  }

  // ---------- 限辦日期計算（民國 YYYMMDD -> 急迫標籤） ----------
  function parseRocDueDays(raw) {
    const s = String(raw || '').replace(/\D/g, '');
    if (s.length !== 7) return null;
    const y = Number(s.slice(0, 3)) + 1911;
    const m = Number(s.slice(3, 5)) - 1;
    const d = Number(s.slice(5, 7));
    if (m < 0 || m > 11 || d < 1 || d > 31) return null;
    const due = new Date(y, m, d);
    const now = new Date();
    const today = new Date(now.getFullYear(), now.getMonth(), now.getDate());
    return Math.round((due - today) / 86400000);
  }

  // ---------- 浮動選單管理 ----------
  let activePopover = null;
  function closePopover() {
    if (activePopover) {
      activePopover.remove();
      activePopover = null;
    }
  }
  document.addEventListener('click', (e) => {
    if (activePopover && !activePopover.contains(e.target) && !e.target.closest('.ptgw-btn-sign, .ptgw-btn-review')) {
      closePopover();
    }
  }, true);

  function positionPopover(pop, anchorEl) {
    const r = anchorEl.getBoundingClientRect();
    const pw = 360;
    let left = r.left;
    if (left + pw > window.innerWidth - 12) left = Math.max(12, window.innerWidth - pw - 12);
    let top = r.bottom + 6;
    if (top + 380 > window.innerHeight - 12) top = Math.max(12, r.top - 380);
    pop.style.left = `${left}px`;
    pop.style.top = `${top}px`;
  }

  // ---------- 核心流程 1：簽辦彈出選單（智慧推薦＋分類號＋簡易簽辦） ----------
  function openSignPopover(anchorEl, docMeta) {
    closePopover();
    const pop = document.createElement('div');
    pop.className = 'ptgw-popover';

    const subject = docMeta.subject || '';
    const classes = getUserClasses();
    let chosenCls = guessDefaultClass(subject);
    let chosenAction = '送請簽核';

    const templates = (Array.isArray(window.GW_SIGN_TEMPLATES) && window.GW_SIGN_TEMPLATES.length)
      ? window.GW_SIGN_TEMPLATES
      : (window.GW_SUGGESTED_TEMPLATES || [{ label: '文存查', text: '文存查。', level: '第二層決行' }]);

    const rec = typeof window.GW_RECOMMEND_TEMPLATE === 'function'
      ? window.GW_RECOMMEND_TEMPLATE(templates, subject)
      : null;

    const hd = document.createElement('div');
    hd.className = 'ptgw-pop-head';
    hd.innerHTML = `<span class="ptgw-pop-title">✍ 一鍵簡易簽辦｜${docMeta.docNo || ''}</span>`;
    const btnX = document.createElement('button');
    btnX.className = 'ptgw-pop-close';
    btnX.textContent = '✕';
    btnX.onclick = closePopover;
    hd.appendChild(btnX);
    pop.appendChild(hd);

    // 1. 分類號選擇區
    const secCls = document.createElement('div');
    secCls.className = 'ptgw-pop-sec';
    secCls.innerHTML = `<span class="ptgw-pop-lbl">🏷️ 分類號與保存年限（自動寫入簡易簽辦稿件）</span>`;
    const chipBox = document.createElement('div');
    chipBox.className = 'ptgw-chips';

    const customInp = document.createElement('input');
    customInp.type = 'text';
    customInp.className = 'ptgw-cls-custom';
    customInp.placeholder = '自訂3碼';
    customInp.maxLength = 6;

    const keepPreview = document.createElement('span');
    keepPreview.style.cssText = 'font-size:11px;color:#0f766e;font-weight:700;';
    const updateKeepPreview = () => {
      const k = getKeepYear(chosenCls);
      keepPreview.textContent = chosenCls ? `→ ${chosenCls}（${k === '永久' ? '永久' : k + '年'}）` : '';
    };

    const allChips = [];
    const displayClasses = [...classes];
    if (!displayClasses.some((c) => c.cls === chosenCls)) {
      displayClasses.unshift({ cls: chosenCls, name: chosenCls === '611' ? '資訊業務' : '智慧預判' });
    }
    displayClasses.forEach((c) => {
      const ch = document.createElement('button');
      ch.type = 'button';
      ch.className = 'ptgw-chip' + (c.cls === chosenCls ? ' active' : '');
      const yr = getKeepYear(c.cls);
      ch.textContent = `${c.cls}${c.name ? ' ' + c.name.slice(0, 6) : ''} (${yr === '永久' ? '永久' : yr + '年'})`;
      ch.onclick = () => {
        chosenCls = c.cls;
        customInp.value = '';
        allChips.forEach((x) => x.classList.remove('active'));
        ch.classList.add('active');
        updateKeepPreview();
      };
      allChips.push(ch);
      chipBox.appendChild(ch);
    });
    customInp.addEventListener('input', () => {
      const v = customInp.value.trim();
      if (/^\d{1,6}$/.test(v)) {
        chosenCls = v;
        allChips.forEach((x) => x.classList.remove('active'));
        updateKeepPreview();
      }
    });
    chipBox.appendChild(customInp);
    chipBox.appendChild(keepPreview);
    updateKeepPreview();
    secCls.appendChild(chipBox);
    pop.appendChild(secCls);

    // 2. 處理動作選擇
    const secAct = document.createElement('div');
    secAct.className = 'ptgw-pop-sec';
    secAct.innerHTML = `<span class="ptgw-pop-lbl">📬 傳送方式（填妥後由您親自核對並輸入憑證 PIN 送出）</span>`;
    const actBox = document.createElement('div');
    actBox.className = 'ptgw-chips';
    ['送請簽核', '送一層核決', '歸檔'].forEach((act) => {
      const b = document.createElement('button');
      b.type = 'button';
      b.className = 'ptgw-chip' + (act === chosenAction ? ' active' : '');
      b.textContent = act;
      b.onclick = () => {
        chosenAction = act;
        actBox.querySelectorAll('.ptgw-chip').forEach((x) => x.classList.remove('active'));
        b.classList.add('active');
      };
      actBox.appendChild(b);
    });
    secAct.appendChild(actBox);
    pop.appendChild(secAct);

    // 3. 擬辦範本列表（含智慧推薦置頂）
    const secTpl = document.createElement('div');
    secTpl.className = 'ptgw-pop-sec';
    secTpl.innerHTML = `<span class="ptgw-pop-lbl">📝 點選擬辦範本立即帶入${rec ? `（⭐ 依主旨推薦：${rec.reason}）` : ''}</span>`;

    const order = templates.map((t, i) => ({ t, i }));
    if (rec && rec.index >= 0) {
      order.sort((a, b) => (a.i === rec.index ? -1 : b.i === rec.index ? 1 : a.i - b.i));
    }

    order.forEach(({ t, i }) => {
      const isRec = rec && rec.index === i;
      const item = document.createElement('button');
      item.type = 'button';
      item.className = 'ptgw-tpl-item' + (isRec ? ' rec' : '');
      const coText = typeof window.GW_CO_SUMMARY === 'function' ? window.GW_CO_SUMMARY(t) : '';
      item.innerHTML = `
        <strong>${escapeHtml(t.label)}${coText ? ` <span style="color:#6d28d9;font-size:11px">${escapeHtml(coText)}</span>` : ''}${isRec ? '<span class="ptgw-rec-badge">⭐ 推薦</span>' : ''}</strong>
        <span class="ptgw-tpl-sub">${escapeHtml(t.text)}</span>
      `;
      item.onclick = () => {
        closePopover();
        const actToUse = (chosenAction === '送請簽核' && t.level === '第一層決行') ? '送請簽核' : chosenAction;
        runSignFlow(docMeta.docNo, t.text, chosenCls, getKeepYear(chosenCls), actToUse);
      };
      secTpl.appendChild(item);
    });

    // 自訂即時擬辦輸入框
    const customOpWrap = document.createElement('div');
    customOpWrap.style.cssText = 'display:flex;gap:6px;margin-top:8px;';
    const customOpInp = document.createElement('input');
    customOpInp.type = 'text';
    customOpInp.className = 'ptgw-input';
    customOpInp.placeholder = '或直接輸入自訂擬辦內文按 Enter…';
    const customOpBtn = document.createElement('button');
    customOpBtn.type = 'button';
    customOpBtn.className = 'ptgw-btn ptgw-btn-sign';
    customOpBtn.textContent = '帶入';
    const goCustom = () => {
      const txt = customOpInp.value.trim();
      if (!txt) return;
      closePopover();
      runSignFlow(docMeta.docNo, txt, chosenCls, getKeepYear(chosenCls), chosenAction);
    };
    customOpBtn.onclick = goCustom;
    customOpInp.addEventListener('keydown', (e) => { if (e.key === 'Enter') goCustom(); });
    customOpWrap.append(customOpInp, customOpBtn);
    secTpl.appendChild(customOpWrap);

    pop.appendChild(secTpl);
    document.body.appendChild(pop);
    positionPopover(pop, anchorEl);
    activePopover = pop;
  }

  async function runSignFlow(docNo, opinionText, clsNo, keepYear, action, overwriteConfirmed = false) {
    showToast(`✍ 正在開啟 ${docNo || '公文'} 並自動填入擬辦與分類號 [${clsNo}]…`, 'info', 0);
    try {
      const res = await callMain('OPEN_AND_SIGN', {
        docNo,
        opinion: opinionText,
        comment: opinionText.replace(/[。.]$/, ''),
        clsNo,
        keepYear,
        action,
        overwriteConfirmed,
      });

      if (res && res.needOverwriteConfirm) {
        showToast('⏸ 偵測到文稿已有擬辦內容，等待您的確認…', 'info', 3000);
        const ok = window.confirm(
          `公文 ${res.docNo} 的簡易簽辦文稿已經寫了不同內容：\n\n` +
          `【原本內容】\n${res.existingText}\n\n` +
          `【要換成的新內容】\n${res.newText}\n\n` +
          `確定要覆蓋成新內容嗎？（按「取消」將完全不動、也不會送出）`
        );
        if (!ok) {
          showToast('已保留原本擬辦內容，未做任何修改。', 'info');
          return;
        }
        return runSignFlow(docNo, opinionText, clsNo, keepYear, action, true);
      }

      if (res && res.actionMissing) {
        const avail = (res.availableActions || []).join('、') || '無';
        showToast(
          `⚠️ 文號 ${res.docNo || docNo} 目前選單無「${res.wantedAction}」選項（可用：${avail}），已停下並未變更處理方式，請人工確認！`,
          'err',
          7500
        );
        return;
      }

      await bumpStat('sign');
      showToast(
        `✅ 已填妥文稿擬辦、分類號 ${clsNo}（${keepYear === '永久' ? '永久' : keepYear + '年'}）與動作「${res.actionChosen || action}」！請核對無誤後親自點「傳送」並輸入自然人憑證 PIN 碼。`,
        'ok',
        6500
      );
    } catch (err) {
      showToast(`❌ 簽辦帶入失敗：${err.message}`, 'err', 6000);
    }
  }

  // ---------- 核心流程 2：處室主任會辦／核稿選單 ----------
  function openReviewPopover(anchorEl, docMeta) {
    closePopover();
    const pop = document.createElement('div');
    pop.className = 'ptgw-popover';

    const hd = document.createElement('div');
    hd.className = 'ptgw-pop-head';
    hd.innerHTML = `<span class="ptgw-pop-title">💜 快速會辦／核稿意見｜${docMeta.docNo || ''}</span>`;
    const btnX = document.createElement('button');
    btnX.className = 'ptgw-pop-close';
    btnX.textContent = '✕';
    btnX.onclick = closePopover;
    hd.appendChild(btnX);
    pop.appendChild(hd);

    const rv = window.GW_REVIEW_TEMPLATES;
    const groups = rv
      ? [{ name: '會辦意見', items: rv.co || [] }, { name: '核稿意見', items: rv.check || [] }]
      : [{ name: '常用會辦意見', items: window.GW_DEFAULT_REVIEW_TEMPLATES || [] }];

    groups.forEach((g) => {
      if (!g.items.length) return;
      const sec = document.createElement('div');
      sec.className = 'ptgw-pop-sec';
      sec.innerHTML = `<span class="ptgw-pop-lbl">${escapeHtml(g.name)}</span>`;
      g.items.forEach((t) => {
        const b = document.createElement('button');
        b.type = 'button';
        b.className = 'ptgw-tpl-item';
        b.innerHTML = `<strong>${escapeHtml(t.label)}</strong><span class="ptgw-tpl-sub">${escapeHtml(t.text)}</span>`;
        b.onclick = async () => {
          closePopover();
          showToast(`💜 正在帶入會辦／核稿意見至 ${docMeta.docNo}…`, 'info', 0);
          try {
            await callMain('FILL_REVIEW', { docNo: docMeta.docNo, comment: t.text });
            if (res && res.actionMissing) {
        const avail = (res.availableActions || []).join('、') || '無';
        showToast(
          `⚠️ 文號 ${res.docNo || docNo} 目前選單無「${res.wantedAction}」選項（可用：${avail}），已停下並未變更處理方式，請人工確認！`,
          'err',
          7500
        );
        return;
      }

      await bumpStat('sign');
            showToast(`✅ 已填入意見「${t.label}」，請核對後親自按下「傳送」！`, 'ok', 5000);
          } catch (e) {
            showToast(`❌ 帶入失敗：${e.message}`, 'err', 5000);
          }
        };
        sec.appendChild(b);
      });
      pop.appendChild(sec);
    });

    document.body.appendChild(pop);
    positionPopover(pop, anchorEl);
    activePopover = pop;
  }

  // ---------- 核心流程 3：單筆歸檔 ----------
  async function runSingleArchive(docMeta) {
    const clsNo = guessDefaultClass(docMeta.subject);
    const keepYear = getKeepYear(clsNo);
    showToast(`🗄 正在開啟 ${docMeta.docNo} 並切換為「歸檔」…`, 'info', 0);
    try {
      const res = await callMain('OPEN_AND_SIGN', {
        docNo: docMeta.docNo,
        opinion: '',
        comment: '',
        needDraft: false,
        clsNo,
        keepYear,
        action: '歸檔',
        strictAction: true,
      });
      if (res && res.actionMissing) {
        const avail = (res.availableActions || []).join('、') || '無';
        showToast(
          `⚠️ 文號 ${docMeta.docNo} 目前選單沒有「歸檔」選項（可能尚未決行；目前可用：${avail}），已安全停下且不會改選送請簽核！`,
          'err',
          7500
        );
        return;
      }
      showToast(
        `✅ 已切至「${res.actionChosen || '歸檔'}」（分類號 ${clsNo}），請核對畫面後親自點「傳送」完成歸檔！`,
        'ok',
        6000
      );
    } catch (err) {
      showToast(`❌ 歸檔準備失敗：${err.message}`, 'err', 5000);
    }
  }

  // ---------- 核心流程 4：送校網（NSS / XOOPS WCAG 2.2 無障礙） & 下載存檔 ----------
  async function runHandoff(docNo, action) {
    const label = action === 'post' ? '📤 送校網（WCAG 2.2 無障礙公告）' : '📥 中文語意存檔';
    showToast(`${label}：正在從公文系統記憶體抓取 ${docNo} 本文 PDF 與附件…`, 'info', 0);
    try {
      const pkg = await callMain('FETCH_DOC_FILES', { docNo }, 35000);
      showToast(`${label}：已取得 ${pkg.files.length} 個檔案，正在解析並交接…`, 'info', 0);
      const res = await sendBg({ type: 'GW_HANDOFF', action, meta: pkg.meta, files: pkg.files });
      await bumpStat(action === 'post' ? 'post' : 'save');
      if (action === 'post') {
        showToast(`✅ 已開啟貴校校網公告頁並帶入 ${pkg.files.length} 個檔案！請核對畫面後再自行按發布。`, 'ok', 6000);
      } else {
        showToast(`✅ 已存檔 ${res.saved || pkg.files.length} 個檔案至「下載/${res.folder || '公文'}」！`, 'ok', 6000);
      }
    } catch (err) {
      showToast(`❌ ${label} 失敗：${err.message}`, 'err', 7000);
    }
  }

  // ---------- 核心流程 5：純本機轉寄 Email ＋ 一鍵加入 Google 日曆 ----------
  async function runEmailForward(docNo) {
    showToast(`✉ 正在抓取 ${docNo} 本文與附件並於本機產生轉寄草稿…`, 'info', 0);
    try {
      const pkg = await callMain('FETCH_DOC_FILES', { docNo }, 35000);
      const prep = await sendBg({ type: 'GW_PREPARE_EMAIL', meta: pkg.meta, files: pkg.files });
      showToast('✅ 本機解析完成！', 'ok', 1800);
      openEmailModal(pkg, prep);
    } catch (err) {
      showToast(`❌ 轉寄草稿產生失敗：${err.message}`, 'err', 6000);
    }
  }

  function openEmailModal(pkg, prep) {
    const draft = prep.draft || {};
    const bodyText = draft.plainBody || draft.body || '';
    const calUrl = (draft.calendar && draft.calendar.url) || draft.calendarUrl || '';
    const a11yHtml = draft.a11yHtml || draft.htmlBody || '';
    const renamedFiles = prep.files || [];
    const groups = Array.isArray(window.GW_EMAIL_GROUPS) ? window.GW_EMAIL_GROUPS : [];

    const back = document.createElement('div');
    back.className = 'ptgw-modal-back';
    const modal = document.createElement('div');
    modal.className = 'ptgw-modal';

    modal.innerHTML = `
      <div class="ptgw-modal-hd">
        <h3>✉ 純本機公文轉寄＆無障礙公告＆行事曆｜${escapeHtml(pkg.meta.docNo || '')}</h3>
        <button type="button" class="ptgw-pop-close" id="ptgw-em-close">✕</button>
      </div>
      <div class="ptgw-modal-bd">
        <div class="ptgw-pop-sec">
          <span class="ptgw-pop-lbl">收件人（可點選常用群組，多個信箱以逗號隔開）</span>
          <div class="ptgw-chips" id="ptgw-em-groups" style="margin-bottom:6px"></div>
          <input type="text" class="ptgw-input" id="ptgw-em-to" placeholder="例如：teacher1@school.ptc.edu.tw, teacher2@school.ptc.edu.tw">
        </div>
        <div class="ptgw-pop-sec">
          <span class="ptgw-pop-lbl">信件主旨</span>
          <input type="text" class="ptgw-input" id="ptgw-em-subj" value="${escapeAttr(draft.subject || pkg.meta.subject || '')}">
        </div>
        <div class="ptgw-pop-sec">
          <span class="ptgw-pop-lbl">信件內文（100% 本機從 PDF 解析，絕不上傳雲端）</span>
          <textarea class="ptgw-textarea" id="ptgw-em-body">${escapeHtml(bodyText)}</textarea>
        </div>
        <div class="ptgw-pop-sec">
          <span class="ptgw-pop-lbl">附件清單（共 ${renamedFiles.length} 檔，已自動語意命名與過濾雜訊檔）</span>
          <div id="ptgw-em-files" style="font-size:12px;color:#334155;background:#f8fafc;border:1px solid #e2e8f0;border-radius:8px;padding:8px;"></div>
        </div>
      </div>
      <div class="ptgw-modal-ft">
        ${calUrl ? `<a class="ptgw-btn ptgw-btn-post" href="${escapeAttr(calUrl)}" target="_blank" rel="noopener noreferrer" style="text-decoration:none;padding:6px 10px;">📅 加入 Google 日曆</a>` : ''}
        ${a11yHtml ? `<button type="button" class="ptgw-btn ptgw-btn-post" id="ptgw-em-a11y" style="padding:6px 10px;">&lt;/&gt; 複製無障礙 HTML</button>` : ''}
        <button type="button" class="ptgw-btn ptgw-btn-save" id="ptgw-em-dl" style="padding:6px 10px;">⬇ 下載轉寄附件</button>
        <button type="button" class="ptgw-btn ptgw-btn-ghost" id="ptgw-em-copy" style="padding:6px 10px;">📋 複製內文</button>
        <button type="button" class="ptgw-btn ptgw-btn-email" id="ptgw-em-gmail" style="padding:6px 10px;">✉ 開啟 Gmail</button>
        <button type="button" class="ptgw-btn ptgw-btn-arch" id="ptgw-em-mailto" style="padding:6px 10px;">📧 系統郵件</button>
      </div>
    `;
    back.appendChild(modal);
    document.body.appendChild(back);

    const close = () => back.remove();
    modal.querySelector('#ptgw-em-close').onclick = close;
    back.addEventListener('click', (e) => { if (e.target === back) close(); });

    // 填入常用收件人群組
    const grpBox = modal.querySelector('#ptgw-em-groups');
    const toInp = modal.querySelector('#ptgw-em-to');
    if (groups.length) {
      groups.forEach((g) => {
        const chip = document.createElement('button');
        chip.type = 'button';
        chip.className = 'ptgw-chip';
        chip.textContent = `＋ ${g.name}`;
        chip.onclick = () => {
          const cur = toInp.value.trim();
          toInp.value = cur ? `${cur}, ${g.to}` : g.to;
        };
        grpBox.appendChild(chip);
      });
    } else {
      grpBox.innerHTML = '<span style="font-size:11px;color:#64748b">提示：可在「⚙ 我的設定」預存常用轉寄群組（例如：各班導師、行政團隊）</span>';
    }

    // 填入附件勾選清單
    const fileBox = modal.querySelector('#ptgw-em-files');
    const fileChecks = [];
    renamedFiles.forEach((rf) => {
      const src = pkg.files.find((x) => x.name === rf.origName) || pkg.files[0];
      const row = document.createElement('label');
      row.style.cssText = 'display:flex;gap:6px;align-items:center;margin:3px 0;cursor:pointer;';
      const cb = document.createElement('input');
      cb.type = 'checkbox';
      cb.checked = true;
      fileChecks.push({ cb, rf, src });
      const kb = rf.size ? ` (${Math.max(1, Math.round(rf.size / 1024))} KB)` : '';
      row.append(cb, document.createTextNode(`${rf.name}${kb}`));
      fileBox.appendChild(row);
    });

    modal.querySelector('#ptgw-em-dl').onclick = async () => {
      const picked = fileChecks
        .filter((x) => x.cb.checked && x.src)
        .map((x) => ({ name: x.rf.name, type: x.rf.type, b64: x.src.b64 }));
      if (!picked.length) return showToast('請至少勾選一個附件', 'err');
      try {
        const res = await sendBg({
          type: 'GW_SAVE_EMAIL_FILES',
          subject: modal.querySelector('#ptgw-em-subj').value,
          files: picked,
        });
        await bumpStat('email');
        showToast(`✅ 已下載 ${res.saved} 個附件至「下載/${res.folder}」，拖進信件視窗即可寄出！`, 'ok', 6000);
      } catch (e) {
        showToast(`❌ 附件下載失敗：${e.message}`, 'err');
      }
    };

    const btnA11y = modal.querySelector('#ptgw-em-a11y');
    if (btnA11y) {
      btnA11y.onclick = async () => {
        await navigator.clipboard.writeText(a11yHtml);
        await bumpStat('post');
        showToast('✅ 已複製 WCAG 2.2 無障礙 HTML 原始碼，可直接貼到任意校網編輯器！', 'ok', 5000);
      };
    }

    modal.querySelector('#ptgw-em-copy').onclick = async () => {
      const txt = `主旨：${modal.querySelector('#ptgw-em-subj').value}\n\n${modal.querySelector('#ptgw-em-body').value}`;
      await navigator.clipboard.writeText(txt);
      await bumpStat('email');
      showToast('✅ 已複製信件主旨與內文！', 'ok');
    };

    modal.querySelector('#ptgw-em-gmail').onclick = async () => {
      const to = encodeURIComponent(toInp.value.trim());
      const su = encodeURIComponent(modal.querySelector('#ptgw-em-subj').value.trim());
      const body = encodeURIComponent(modal.querySelector('#ptgw-em-body').value.trim());
      window.open(`https://mail.google.com/mail/?view=cm&fs=1&to=${to}&su=${su}&body=${body}`, '_blank', 'noopener');
      await bumpStat('email');
    };

    modal.querySelector('#ptgw-em-mailto').onclick = async () => {
      const to = encodeURIComponent(toInp.value.trim());
      const su = encodeURIComponent(modal.querySelector('#ptgw-em-subj').value.trim());
      const body = encodeURIComponent(modal.querySelector('#ptgw-em-body').value.trim());
      window.location.href = `mailto:${to}?subject=${su}&body=${body}`;
      await bumpStat('email');
    };
  }

  // ---------- 核心流程 6：批次歸檔核對視窗（預設全部不勾選、遇憑證視窗自動暫停） ----------
  async function openBatchArchiveModal() {
    let meta;
    try {
      meta = await callMain('GET_DOCS_META');
    } catch (e) {
      return showToast(`❌ 無法讀取公文清單：${e.message}`, 'err');
    }

    const candidates = Object.values(meta.docs || {}).filter((d) =>
      d.folder !== '已辦畢' && d.docNo && d.docNo !== '[尚未取號]'
    );

    const back = document.createElement('div');
    back.className = 'ptgw-modal-back';
    const modal = document.createElement('div');
    modal.className = 'ptgw-modal';
    modal.innerHTML = `
      <div class="ptgw-modal-hd">
        <h3>🗄 批次歸檔核對（安全原則：開窗預設全部不勾選）</h3>
        <button type="button" class="ptgw-pop-close" id="ptgw-ba-close">✕</button>
      </div>
      <div class="ptgw-modal-bd">
        <div style="display:flex;gap:8px;margin-bottom:10px;align-items:center;flex-wrap:wrap;">
          <input type="text" class="ptgw-input" id="ptgw-ba-search" placeholder="🔎 搜尋文號、機關或主旨…" style="flex:1;min-width:180px;">
          <button type="button" class="ptgw-btn ptgw-btn-ghost" id="ptgw-ba-all" style="padding:5px 9px;">全選可見列</button>
          <button type="button" class="ptgw-btn ptgw-btn-ghost" id="ptgw-ba-none" style="padding:5px 9px;">取消全選</button>
        </div>
        <div style="font-size:12px;color:#475569;background:#eff6ff;border:1px solid #bfdbfe;border-radius:8px;padding:8px 10px;margin-bottom:10px;">
          🛡️ <b>逐件安全核對流程</b>：勾選欲歸檔之公文後按「開始逐件歸檔」，外掛會依序開啟公文、帶入分類號並切至「歸檔」；<b>每一件都等待您親自確認與完成自然人憑證簽章關閉視窗後</b>，才會開啟下一件，絕不代填 PIN 碼。
        </div>
        <div id="ptgw-ba-list" style="max-height:360px;overflow:auto;border:1px solid #e2e8f0;border-radius:8px;"></div>
        <div id="ptgw-ba-status" style="margin-top:10px;font-size:12px;font-weight:700;color:#0f766e;"></div>
      </div>
      <div class="ptgw-modal-ft">
        <button type="button" class="ptgw-btn ptgw-btn-ghost" id="ptgw-ba-cancel" style="padding:6px 12px;">關閉</button>
        <button type="button" class="ptgw-btn ptgw-btn-arch" id="ptgw-ba-start" style="padding:6px 14px;">🚀 開始逐件歸檔（0 件）</button>
      </div>
    `;
    back.appendChild(modal);
    document.body.appendChild(back);

    const listEl = modal.querySelector('#ptgw-ba-list');
    const searchEl = modal.querySelector('#ptgw-ba-search');
    const startBtn = modal.querySelector('#ptgw-ba-start');
    const statusEl = modal.querySelector('#ptgw-ba-status');

    const rows = [];
    if (!candidates.length) {
      listEl.innerHTML = '<div style="padding:20px;text-align:center;color:#64748b;">目前清單中無待處理／待歸檔公文。</div>';
    } else {
      candidates.forEach((d) => {
        const row = document.createElement('label');
        row.className = 'ptgw-arch-row';
        row.style.cursor = 'pointer';
        const cb = document.createElement('input');
        cb.type = 'checkbox';
        cb.checked = false; // 安全鐵律：預設全部不勾選
        const cls = guessDefaultClass(d.subject);
        const info = document.createElement('div');
        info.innerHTML = `
          <div><b>${escapeHtml(d.docNo)}</b> <span style="font-size:11px;color:#0f766e">[${escapeHtml(d.folder || '')}/${escapeHtml(d.subfolder || '')}] 預判分類 ${cls}</span></div>
          <div style="font-size:12px;color:#334155;margin-top:2px">${escapeHtml(d.subject || '')}</div>
          <div style="font-size:11px;color:#64748b">${escapeHtml(d.fromOrg || '')}｜期限：${escapeHtml(d.dueDate || '無')}</div>
        `;
        row.append(cb, info);
        listEl.appendChild(row);
        rows.push({ row, cb, doc: d, hay: `${d.docNo} ${d.fromOrg} ${d.subject}`.toLowerCase() });
      });
    }

    const updateCount = () => {
      const cnt = rows.filter((r) => r.cb.checked).length;
      startBtn.textContent = `🚀 開始逐件歸檔（${cnt} 件）`;
      startBtn.disabled = cnt === 0;
    };
    rows.forEach((r) => r.cb.addEventListener('change', updateCount));
    updateCount();

    searchEl.addEventListener('input', () => {
      const q = searchEl.value.trim().toLowerCase();
      rows.forEach((r) => { r.row.style.display = (!q || r.hay.includes(q)) ? 'flex' : 'none'; });
    });
    modal.querySelector('#ptgw-ba-all').onclick = () => {
      rows.forEach((r) => { if (r.row.style.display !== 'none') r.cb.checked = true; });
      updateCount();
    };
    modal.querySelector('#ptgw-ba-none').onclick = () => {
      rows.forEach((r) => { r.cb.checked = false; });
      updateCount();
    };

    let aborted = false;
    const close = () => { aborted = true; back.remove(); };
    modal.querySelector('#ptgw-ba-close').onclick = close;
    modal.querySelector('#ptgw-ba-cancel').onclick = close;

    startBtn.onclick = async () => {
      const picked = rows.filter((r) => r.cb.checked).map((r) => r.doc);
      if (!picked.length) return;
      back.style.display = 'none'; // 暫時隱藏核對窗讓使用者操作原公文編輯器

      let doneCnt = 0;
      const skippedList = [];
      const pendingConfirm = [];

      for (let i = 0; i < picked.length; i++) {
        if (aborted) break;
        const d = picked[i];
        const clsNo = guessDefaultClass(d.subject);
        const keepYear = getKeepYear(clsNo);
        showToast(`🗄 批次歸檔 (${i + 1}/${picked.length})：開啟 ${d.docNo} 並檢查「歸檔」選項…`, 'info', 0);

        let openRes = null;
        try {
          openRes = await callMain('OPEN_AND_SIGN', {
            docNo: d.docNo,
            needDraft: false,
            clsNo,
            keepYear,
            action: '歸檔',
            strictAction: true,
          });
        } catch (err) {
          pendingConfirm.push(`${d.docNo}（開啟失敗：${err.message}）`);
          continue;
        }

        // 若選單沒有「歸檔」選項，絕不改選送請簽核，立刻停下提醒使用者
        if (openRes && openRes.actionMissing) {
          const avail = (openRes.availableActions || []).join('、') || '無';
          skippedList.push(`${d.docNo}（無「歸檔」選項，可用：${avail}）`);
          showToast(`⚠️ 文號 ${d.docNo} 無「歸檔」選項（可能尚未決行），已停下提醒！`, 'err', 7000);
          break;
        }

        showToast(`🗄 批次歸檔 (${i + 1}/${picked.length})：已切至「歸檔」，請親自核對並點「傳送」完成憑證簽章（若按關閉將視為略過）`, 'info', 0);

        // 等待使用者親自點傳送＋完成憑證簽章並關閉編輯視窗（最多等 3 分鐘）
        let closedCleanly = false;
        let submitClicked = false;
        const deadline = Date.now() + 180000;
        while (Date.now() < deadline && !aborted) {
          await new Promise((r) => setTimeout(r, 800));
          try {
            const st = await callMain('CHECK_FOLIO_STATE', { docNo: d.docNo }, 5000);
            if (st.submitClickedForDoc) submitClicked = true;
            if (!st.aolVisible && !st.pinOpen) {
              closedCleanly = true;
              break;
            }
          } catch (e) { /* ignore */ }
        }
        if (!closedCleanly) {
          pendingConfirm.push(`${d.docNo}（尚未關閉或等待逾時）`);
          break;
        }
        if (!submitClicked) {
          // 視窗被手動關閉但從未點過「傳送」：絕不計為歸檔完成
          skippedList.push(`${d.docNo}（已關閉未送出）`);
          showToast(`ℹ️ 文號 ${d.docNo} 未按傳送即關閉，已略過不計入完成。`, 'info', 4000);
          continue;
        }

        // 有按下傳送且視窗已關閉：重整清單雙重核對是否已真正離匣／歸檔
        const verify = await callMain('VERIFY_DOC_ARCHIVED', { docNo: d.docNo }, 12000).catch(() => ({ confirmed: false, reason: '核對逾時' }));
        if (verify && verify.confirmed) {
          doneCnt++;
          await bumpStat('archive');
        } else {
          pendingConfirm.push(`${d.docNo}（已按傳送但待確認：${(verify && verify.reason) || '請至公文匣核對'}）`);
        }
      }

      try { await callMain('RELOAD_TODOLIST'); } catch (e) { /* ignore */ }
      back.style.display = 'flex';
      const parts = [`完成 ${doneCnt} 件`];
      if (skippedList.length) parts.push(`略過／停下：${skippedList.join('、')}`);
      if (pendingConfirm.length) parts.push(`待確認：${pendingConfirm.join('、')}`);
      statusEl.textContent = (skippedList.length || pendingConfirm.length)
        ? parts.join('；')
        : `✅ 本次批次歸檔已全數核對完成（共 ${doneCnt} 件）！`;
      showToast(statusEl.textContent, (skippedList.length || pendingConfirm.length) ? 'info' : 'ok', 6500);
    };
  }

  // ---------- 複製可見清單 ----------
  async function copyVisibleList() {
    const lines = [];
    let idx = 0;
    document.querySelectorAll('.sData #todolist_tb tbody tr, #todolist_tb tbody tr').forEach((tr) => {
      if (tr.offsetParent === null) return;
      const docTd = tr.querySelector('td.docno');
      const subjTd = tr.querySelector('td.subject');
      if (!docTd || !subjTd) return;
      const docNo = (docTd.dataset.ptgwDocno || docTd.textContent || '').trim().split(/\s+/)[0];
      if (!docNo || docNo === '[尚未取號]') return;
      const subj = subjTd.textContent.trim();
      const cells = tr.querySelectorAll('td');
      const due = cells[8] ? cells[8].textContent.trim().split(/\s+/)[0] : '';
      const org = cells[13] ? cells[13].textContent.trim() : '';
      idx++;
      lines.push(`${idx}. [${docNo}]${due ? ` (限辦:${due})` : ''}${org ? ` ${org}｜` : ' '}${subj}`);
    });
    if (!lines.length) return showToast('目前沒有可複製的公文清單', 'err');
    await navigator.clipboard.writeText(lines.join('\n'));
    showToast(`✅ 已複製 ${lines.length} 筆公文清單至剪貼簿！`, 'ok');
  }

  // ---------- 頂部工具列 & 編輯器輔助列 ----------
  function ensureTopBars() {
    if (!document.getElementById('ptgw-topbar')) {
      const bar = document.createElement('div');
      bar.id = 'ptgw-topbar';
      bar.style.display = 'none';

      const brand = document.createElement('span');
      brand.className = 'ptgw-brand';
      brand.textContent = '🌿 屏東公文小幫手';

      const btnArch = document.createElement('button');
      btnArch.className = 'ptgw-btn ptgw-btn-arch';
      btnArch.textContent = '🗄 批次歸檔核對';
      btnArch.onclick = openBatchArchiveModal;

      const btnCopy = document.createElement('button');
      btnCopy.className = 'ptgw-btn ptgw-btn-ghost';
      btnCopy.textContent = '📋 複製清單';
      btnCopy.onclick = copyVisibleList;

      const btnOpt = document.createElement('button');
      btnOpt.className = 'ptgw-btn ptgw-btn-ghost';
      btnOpt.textContent = '⚙ 我的設定';
      btnOpt.onclick = () => sendBg({ type: 'GW_OPEN_OPTIONS' }).catch(() => {});

      const statPill = document.createElement('span');
      statPill.id = 'ptgw-stat-pill';
      statPill.className = 'ptgw-stat-pill';
      statPill.textContent = '⏱ 省時統計';
      statPill.title = '純本機統計，點擊開啟設定頁查看明細';
      statPill.onclick = () => sendBg({ type: 'GW_OPEN_OPTIONS' }).catch(() => {});

      bar.append(brand, btnArch, btnCopy, btnOpt, statPill);
      document.body.appendChild(bar);
      loadStatPill();
    }

    if (!document.getElementById('ptgw-aolbar')) {
      const aolBar = document.createElement('div');
      aolBar.id = 'ptgw-aolbar';
      aolBar.style.display = 'none';

      const lbl = document.createElement('span');
      lbl.id = 'ptgw-aol-doc';
      lbl.className = 'ptgw-brand';
      lbl.textContent = '🌿 公文輔助';

      const bSign = document.createElement('button');
      bSign.className = 'ptgw-btn ptgw-btn-sign';
      bSign.textContent = '✍ 套用擬辦＋分類號';
      bSign.onclick = () => openSignPopover(bSign, latestAolDoc);

      const bRev = document.createElement('button');
      bRev.id = 'ptgw-aol-rev';
      bRev.className = 'ptgw-btn ptgw-btn-review';
      bRev.textContent = '💜 會辦／核稿';
      bRev.onclick = () => openReviewPopover(bRev, latestAolDoc);

      const bPost = document.createElement('button');
      bPost.className = 'ptgw-btn ptgw-btn-post';
      bPost.textContent = '📤 送校網';
      bPost.onclick = () => runHandoff(latestAolDoc.docNo, 'post');

      const bSave = document.createElement('button');
      bSave.className = 'ptgw-btn ptgw-btn-save';
      bSave.textContent = '📥 存檔';
      bSave.onclick = () => runHandoff(latestAolDoc.docNo, 'save');

      const bEmail = document.createElement('button');
      bEmail.className = 'ptgw-btn ptgw-btn-email';
      bEmail.textContent = '✉ 轉寄';
      bEmail.onclick = () => runEmailForward(latestAolDoc.docNo);

      const bOpt = document.createElement('button');
      bOpt.className = 'ptgw-btn ptgw-btn-ghost';
      bOpt.textContent = '⚙';
      bOpt.title = '開啟設定頁';
      bOpt.onclick = () => sendBg({ type: 'GW_OPEN_OPTIONS' }).catch(() => {});

      aolBar.append(lbl, bSign, bRev, bPost, bSave, bEmail, bOpt);
      document.body.appendChild(aolBar);
    }
  }

  // ---------- 掃描與掛載待辦清單每列按鈕 ----------
  let latestDocsMap = {};
  let latestAolDoc = { docNo: '', subject: '' };
  let decorating = false;

  async function decoratePage() {
    if (decorating) return;
    decorating = true;
    try {
      ensureTopBars();
      const meta = await callMain('GET_DOCS_META', {}, 8000);
      latestDocsMap = meta.docs || {};
      const aol = meta.aol || {};

      const topbar = document.getElementById('ptgw-topbar');
      const aolbar = document.getElementById('ptgw-aolbar');
      const listTableVisible = !!document.querySelector('#todolist_tb') && !aol.aolVisible;

      if (topbar) topbar.style.display = listTableVisible ? 'flex' : 'none';
      if (aolbar) {
        aolbar.style.display = aol.aolVisible ? 'flex' : 'none';
        if (aol.aolVisible) {
          latestAolDoc = { docNo: aol.docNo || '', subject: aol.subject || '', fromOrg: aol.fromOrg || '' };
          const docLbl = document.getElementById('ptgw-aol-doc');
          if (docLbl) docLbl.textContent = `🌿 ${aol.docNo || '編輯中'}`;
          const revBtn = document.getElementById('ptgw-aol-rev');
          if (revBtn) revBtn.style.display = window.GW_REVIEW_TEMPLATES ? 'inline-block' : 'none';
        }
      }

      if (!listTableVisible) return;

      const btnsCfg = window.GW_UI_BUTTONS || { post: true, save: true, email: true, sign: true, archive: true };
      const rows = document.querySelectorAll('.sData #todolist_tb tbody tr, #todolist_tb tbody tr');
      rows.forEach((tr) => {
        if (tr.querySelector('table')) return; // 巢狀表格防護
        const docTd = tr.querySelector('td.docno');
        if (!docTd) return;

        // 取出原始純文號
        let docNo = docTd.dataset.ptgwDocno;
        if (!docNo) {
          const clone = docTd.cloneNode(true);
          clone.querySelectorAll('.ptgw-rowbar').forEach((n) => n.remove());
          docNo = clone.textContent.trim();
          if (!docNo || docNo === '[尚未取號]') return;
          docTd.dataset.ptgwDocno = docNo;
        }

        const docMeta = latestDocsMap[docNo] || {
          docNo,
          subject: (tr.querySelector('td.subject') && tr.querySelector('td.subject').textContent.trim()) || '',
          folder: '',
        };

        // 1. 辦理期限色標（僅針對明確未辦畢公文：folder 為「待處理」或「草稿」）
        const cells = tr.querySelectorAll('td');
        const dueTd = cells[8];
        const isPendingOrDraft = docMeta.folder && docMeta.folder !== '已辦畢';
        if (dueTd && !dueTd.dataset.ptgwDue && isPendingOrDraft) {
          const days = parseRocDueDays(docMeta.dueDate || dueTd.textContent);
          if (days !== null && days <= 7) {
            const badge = document.createElement('span');
            if (days < 0) {
              badge.className = 'ptgw-due ptgw-due-red';
              badge.textContent = `逾期${Math.abs(days)}天`;
            } else if (days <= 1) {
              badge.className = 'ptgw-due ptgw-due-red';
              badge.textContent = days === 0 ? '今日到期' : '明日到期';
            } else if (days <= 3) {
              badge.className = 'ptgw-due ptgw-due-orange';
              badge.textContent = `剩${days}天`;
            } else {
              badge.className = 'ptgw-due ptgw-due-yellow';
              badge.textContent = `剩${days}天`;
            }
            dueTd.appendChild(badge);
            dueTd.dataset.ptgwDue = '1';
          }
        }

        // 2. 掛載每列操作列（避免重複建立）
        if (docTd.querySelector('.ptgw-rowbar')) return;
        const rowbar = document.createElement('div');
        rowbar.className = 'ptgw-rowbar';
        rowbar.addEventListener('click', (e) => e.stopPropagation());

        const isDone = docMeta.folder === '已辦畢';

        if (btnsCfg.sign && !isDone) {
          const b = document.createElement('button');
          b.type = 'button';
          b.className = 'ptgw-btn ptgw-btn-sign';
          b.textContent = '✍ 簽辦';
          b.title = '一鍵開啟簡易簽辦、帶入擬辦與分類號';
          b.onclick = (e) => { e.stopPropagation(); openSignPopover(b, docMeta); };
          rowbar.appendChild(b);
        }

        if (window.GW_REVIEW_TEMPLATES && !isDone) {
          const b = document.createElement('button');
          b.type = 'button';
          b.className = 'ptgw-btn ptgw-btn-review';
          b.textContent = '💜 會辦';
          b.title = '處室主任快速會辦／核稿意見';
          b.onclick = (e) => { e.stopPropagation(); openReviewPopover(b, docMeta); };
          rowbar.appendChild(b);
        }

        if (btnsCfg.archive && !isDone) {
          const b = document.createElement('button');
          b.type = 'button';
          b.className = 'ptgw-btn ptgw-btn-arch';
          b.textContent = '🗄 歸檔';
          b.title = '開啟並切換至歸檔（由您核對後點傳送）';
          b.onclick = (e) => { e.stopPropagation(); runSingleArchive(docMeta); };
          rowbar.appendChild(b);
        }

        if (btnsCfg.post) {
          const b = document.createElement('button');
          b.type = 'button';
          b.className = 'ptgw-btn ptgw-btn-post';
          b.textContent = '📤 送校網';
          b.title = '免手動下載 PDF，自動轉 WCAG 2.2 無障礙格式送往貴校 NSS／XOOPS 公告頁';
          b.onclick = (e) => { e.stopPropagation(); runHandoff(docNo, 'post'); };
          rowbar.appendChild(b);
        }

        if (btnsCfg.save) {
          const b = document.createElement('button');
          b.type = 'button';
          b.className = 'ptgw-btn ptgw-btn-save';
          b.textContent = '📥 存檔';
          b.title = '下載公文本文與附件並自動依中文標題整理存檔';
          b.onclick = (e) => { e.stopPropagation(); runHandoff(docNo, 'save'); };
          rowbar.appendChild(b);
        }

        if (btnsCfg.email) {
          const b = document.createElement('button');
          b.type = 'button';
          b.className = 'ptgw-btn ptgw-btn-email';
          b.textContent = '✉ 轉寄';
          b.title = '純本機解析公文轉寄同仁＋一鍵加入 Google 日曆';
          b.onclick = (e) => { e.stopPropagation(); runEmailForward(docNo); };
          rowbar.appendChild(b);
        }

        docTd.appendChild(rowbar);
      });
    } catch (e) {
      // 尚未登入或公文夾尚未載入時靜默略過
    } finally {
      decorating = false;
    }
  }

  function escapeHtml(s) {
    return String(s || '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  }
  function escapeAttr(s) {
    return escapeHtml(s).replace(/'/g, '&#39;');
  }

  // ---------- 快捷鍵 Alt+Shift+E：編輯中一鍵轉寄 ----------
  document.addEventListener('keydown', (e) => {
    if (e.altKey && e.shiftKey && (e.key === 'E' || e.key === 'e')) {
      if (latestAolDoc && latestAolDoc.docNo) {
        e.preventDefault();
        runEmailForward(latestAolDoc.docNo);
      }
    }
  });

  // ---------- 設定變更即時重繪 ----------
  window.addEventListener('gw-config-changed', () => {
    document.querySelectorAll('.ptgw-rowbar').forEach((n) => n.remove());
    decoratePage();
  });

  // ---------- 啟動監聽 ----------
  async function boot() {
    injectStyles();
    if (window.GW_CONFIG_READY) await window.GW_CONFIG_READY;

    let timer = null;
    const scheduleDecorate = () => {
      clearTimeout(timer);
      timer = setTimeout(decoratePage, 350);
    };

    const obs = new MutationObserver(scheduleDecorate);
    obs.observe(document.body, { childList: true, subtree: true, attributes: true, attributeFilter: ['style', 'class'] });

    setInterval(decoratePage, 2500);
    setTimeout(decoratePage, 800);
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', boot);
  } else {
    boot();
  }
})();
