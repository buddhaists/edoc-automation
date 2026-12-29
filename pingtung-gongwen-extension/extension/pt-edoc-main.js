/*
 * 屏東縣電子公文系統（ode2022.pthg.gov.tw/ms/eDocM.html）MAIN world 橋接層
 * 直接對接帝緯公文系統前端物件：theSSO.MP.todolist.builder、theAOL、theCustom、WebFileIO、nsEditor。
 *
 * 【嚴格資安原則】
 * 1. 100% 瀏覽器本機運行，絕不呼叫任何外部 AI 或第三方伺服器。
 * 2. 絕不讀取、絕不儲存、絕不自動填入登入密碼或自然人憑證 PIN 碼（#pincodeText）。
 * 3. 既有便簽若已填寫不同內容，未經使用者確認絕不覆蓋。
 * 4. 絕不自動執行「退回」動作。
 */
(function () {
  'use strict';
  if (window.__PT_GW_MAIN_LOADED__) return;
  window.__PT_GW_MAIN_LOADED__ = true;

  const REQ_TAG = '__PT_GW_REQ__';
  const RES_TAG = '__PT_GW_RES__';

  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

  async function waitUntil(fn, timeoutMs = 8000, pollMs = 150) {
    const end = Date.now() + timeoutMs;
    while (Date.now() < end) {
      try {
        const v = fn();
        if (v) return v;
      } catch (e) { /* ignore */ }
      await sleep(pollMs);
    }
    return null;
  }

  function arrayBufferToBase64(buf) {
    const bytes = buf instanceof Uint8Array ? buf : new Uint8Array(buf);
    const chunk = 0x8000;
    const parts = [];
    for (let i = 0; i < bytes.length; i += chunk) {
      parts.push(String.fromCharCode.apply(null, bytes.subarray(i, i + chunk)));
    }
    return btoa(parts.join(''));
  }

  function guessMime(name) {
    const ext = String(name || '').split('.').pop().toLowerCase();
    const map = {
      pdf: 'application/pdf',
      doc: 'application/msword',
      docx: 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
      xls: 'application/vnd.ms-excel',
      xlsx: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
      ppt: 'application/vnd.ms-powerpoint',
      pptx: 'application/vnd.openxmlformats-officedocument.presentationml.presentation',
      odt: 'application/vnd.oasis.opendocument.text',
      ods: 'application/vnd.oasis.opendocument.spreadsheet',
      odp: 'application/vnd.oasis.opendocument.presentation',
      jpg: 'image/jpeg',
      jpeg: 'image/jpeg',
      png: 'image/png',
      gif: 'image/gif',
      csv: 'text/csv',
      txt: 'text/plain',
      zip: 'application/zip',
    };
    return map[ext] || 'application/octet-stream';
  }

  function formatSpeed(code) {
    const c = String(code || '').trim();
    if (c === '3' || /最速/.test(c)) return '最速件';
    if (c === '2' || /速件/.test(c)) return '速件';
    return '普通件';
  }

  function formatRocDate(raw) {
    const s = String(raw || '').replace(/\D/g, '');
    if (s.length === 7) return `${s.slice(0, 3)}/${s.slice(3, 5)}/${s.slice(5, 7)}`;
    return String(raw || '').trim();
  }

  // 展開擬辦範本內的動態變數：{今日}、{今日斜線}、{民國年}、{活動}、{時間}
  function expandTemplateVars(rawText, subject) {
    let text = String(rawText || '');
    const now = new Date();
    const rocY = now.getFullYear() - 1911;
    const mo = now.getMonth() + 1;
    const da = now.getDate();
    const todayZh = `${rocY}年${mo}月${da}日`;
    const todaySlash = `${rocY}/${String(mo).padStart(2, '0')}/${String(da).padStart(2, '0')}`;
    text = text
      .replace(/\{民國年\}/g, String(rocY))
      .replace(/\{今日斜線\}/g, todaySlash)
      .replace(/\{今日\}/g, todayZh);

    const subj = String(subject || '');
    // 擷取「...」中的活動名稱
    const actMatch = subj.match(/「([^」]{2,60})」/) || subj.match(/『([^』]{2,60})』/);
    const actName = actMatch ? actMatch[1].trim() : '';
    if (actName) {
      text = text.replace(/\{活動\}/g, actName);
    } else {
      text = text.replace(/「\{活動\}」|\{活動\}/g, '旨揭活動');
    }

    // 擷取時間（民國年月日或月日）
    const timeMatch = subj.match(/(?:1\d{2}年)?\d{1,2}月\d{1,2}日(?:[（(][一二三四五六日天][）)])?(?:(?:上午|下午)?\d{1,2}時(?:\d{1,2}分)?)?(?:至(?:1\d{2}年)?(?:\d{1,2}月)?\d{1,2}日)?/);
    if (timeMatch) {
      text = text.replace(/\{時間\}/g, timeMatch[0]);
    } else {
      text = text.replace(/[，,]?\s*(?:會議|活動|研習)?時間為?\{時間\}/g, '').replace(/\{時間\}/g, '');
    }
    return text.trim();
  }

  function getBuilder() {
    return (typeof window.theSSO !== 'undefined' && window.theSSO.MP && window.theSSO.MP.todolist)
      ? window.theSSO.MP.todolist.builder
      : null;
  }

  function getAolStatus() {
    const $ = window.$;
    const aolVis = !!($ && $('#aol:visible').length > 0);
    const folio = (typeof window.theAOL !== 'undefined' && window.theAOL.getCurrFolio)
      ? window.theAOL.getCurrFolio()
      : null;
    const docObj = (typeof window.theAOL !== 'undefined' && window.theAOL.docObj)
      ? window.theAOL.docObj
      : (folio && folio.getDocObj ? folio.getDocObj() : null);

    const chooseA = [];
    if ($ && $('#chooseA').length > 0) {
      $('#chooseA option').each(function () {
        chooseA.push({ val: this.value, text: $(this).text().trim() });
      });
    }
    const pinOpen = !!($ && $('#pincodeText:visible, #dlgPincode:visible').length > 0);
    return {
      aolVisible: aolVis && !!folio,
      docNo: docObj ? (docObj.docNo || '') : '',
      subject: docObj ? (docObj.subject || '') : '',
      fromOrg: docObj ? (docObj.fromOrg || '') : '',
      folder: docObj ? (docObj.folder || '') : '',
      subfolder: docObj ? (docObj.subfolder || '') : '',
      hasDraft: !!(folio && folio.getCurrDraftModel && folio.getCurrDraftModel()),
      chooseA,
      pinOpen,
    };
  }

  // 1. 取得待辦清單所有公文詮釋資料與目前畫面狀態
  function cmdGetDocsMeta() {
    const $ = window.$;
    const b = getBuilder();
    const docs = {};
    let folders = [];
    let selectedFolder = '';

    if (b) {
      selectedFolder = b.selectedFolder || '';
      try {
        if (typeof b.getFolderInfoList === 'function') folders = b.getFolderInfoList() || [];
      } catch (e) { /* ignore */ }

      if ($) {
        $('.sData #todolist_tb tbody tr, #todolist_tb tbody tr').each(function () {
          const dNo = $(this).find('td.docno').text().trim();
          if (!dNo || dNo === '[尚未取號]' || docs[dNo]) return;
          let s = null;
          try { s = b.getDocByDocNo ? b.getDocByDocNo(dNo) : null; } catch (e) { /* ignore */ }
          if (!s) return;
          docs[dNo] = {
            docNo: s.docNo || dNo,
            msgId: s.msgId || '',
            subject: s.subject || $(this).find('td.subject').text().trim() || '',
            fromOrg: s.fromOrg || '',
            dueDate: s.dueDate || '',
            rcvDate: s.rcvDate || '',
            speed: formatSpeed(s.speed),
            folder: s.folder || '',
            subfolder: s.subfolder || '',
            signType: s.signType || '',
            currLocate: s.currLocate || '',
            isDraft: !!s.isDraft,
            appUserName: s.appUserName || '',
            phyAttach: !!s.phyAttach,
          };
        });
      }
    }

    const user = (typeof window.theSSO !== 'undefined' && window.theSSO.User)
      ? { name: window.theSSO.User.name || '', account: window.theSSO.User.account || '' }
      : { name: '', account: '' };

    return {
      selectedFolder,
      folders,
      user,
      docs,
      aol: getAolStatus(),
    };
  }

  // 2. 純記憶體抓取公文本文 PDF 與所有附件（不觸發瀏覽器下載資料夾）
  function wfioDownload(fileIOWS, dirPath, fileName) {
    return new Promise((resolve) => {
      try {
        const wf = new window.WebFileIO(fileIOWS);
        wf.download(dirPath, fileName, {
          keepRawData: true,
          success: (data) => {
            if (!data || !(data.byteLength || data.length)) {
              resolve({ ok: false, error: '空檔案' });
              return;
            }
            resolve({ ok: true, data });
          },
          error: (err) => resolve({ ok: false, error: String(err || '下載失敗') }),
        });
      } catch (ex) {
        resolve({ ok: false, error: String(ex && ex.message || ex) });
      }
    });
  }

  function invokeGetDocAttach(docNo) {
    return new Promise((resolve) => {
      try {
        if (!window.theWebServices || !window.SSO_CONFIG) return resolve([]);
        window.theWebServices.invokeWS(
          window.SSO_CONFIG.getWSUrl('odlibws'),
          'GetDocAttach',
          null,
          { argArtifact: localStorage.Artifact, argDocNo: docNo },
          true,
          (res) => {
            try {
              if (!res || (res.ErrorClass && String(res.ErrorClass.IsErr) === 'true')) return resolve([]);
              let desc = (res.RtnField0 && res.RtnField0.string) || [];
              let names = (res.RtnField1 && res.RtnField1.string) || [];
              if (typeof desc === 'string') desc = [desc];
              if (typeof names === 'string') names = [names];
              const list = [];
              for (let i = 0; i < names.length; i++) {
                if (names[i]) list.push({ desc: String(desc[i] || ''), fileName: String(names[i]) });
              }
              resolve(list);
            } catch (e) { resolve([]); }
          }
        );
      } catch (e) { resolve([]); }
    });
  }

  async function cmdFetchDocFiles(payload) {
    const docNo = String((payload && payload.docNo) || '').trim();
    const b = getBuilder();
    let s = (docNo && b && b.getDocByDocNo) ? b.getDocByDocNo(docNo) : null;
    if (!s && typeof window.theAOL !== 'undefined' && window.theAOL.docObj && (!docNo || window.theAOL.docObj.docNo === docNo)) {
      s = window.theAOL.docObj;
    }
    if (!s) throw new Error(`找不到文號 ${docNo} 的公文資料，請先重新整理待辦清單`);
    if (!s.fileIOWS || !s.fileStoragePath || !s.fileSubDir) {
      throw new Error('此公文缺少檔案伺服器路徑資訊（可能尚未取號或為純紙本草稿）');
    }

    const rootDir = s.fileStoragePath + (s.fileStoragePath.endsWith('\\') ? '' : '\\') + s.fileSubDir;
    const rcvDir = rootDir + '\\Receive\\';
    const rootDirSlash = rootDir + '\\';

    const meta = {
      docNo: s.docNo || docNo,
      subject: s.subject || '',
      agency: s.fromOrg || '',
      date: formatRocDate(s.rcvDate || ''),
      speed: formatSpeed(s.speed),
    };

    const files = [];
    const seen = new Set();

    // A. 先呼叫 GetDocAttach 取得來文 R.PDF 與 Receive 內附件
    const attList = await invokeGetDocAttach(meta.docNo);
    const skipExt = /\.(di|sw|dm|xml|env|sig|p7s|xsl)$/i;

    for (const item of attList) {
      const fn = item.fileName;
      if (!fn || skipExt.test(fn)) continue;
      if (seen.has(fn.toLowerCase())) continue;

      let dl = await wfioDownload(s.fileIOWS, rcvDir, fn);
      if (!dl.ok) dl = await wfioDownload(s.fileIOWS, rootDirSlash, fn);
      if (dl.ok) {
        seen.add(fn.toLowerCase());
        const isRpdf = /^r\.pdf$/i.test(fn);
        const outName = isRpdf ? `${meta.docNo}_print.pdf` : fn;
        const b64 = arrayBufferToBase64(dl.data);
        files.push({
          name: outName,
          origName: fn,
          type: guessMime(outName),
          b64,
          size: dl.data.byteLength || dl.data.length || 0,
        });
      }
    }

    // B. 若此文號剛好正在編輯器開啟中，補充抓取 folio 來文獨立附件（非 .DI/.XML）
    try {
      const folio = (typeof window.theAOL !== 'undefined' && window.theAOL.getCurrFolio) ? window.theAOL.getCurrFolio() : null;
      if (folio && folio.getDocNo && folio.getDocNo() === meta.docNo && window.nsEditor && typeof window.nsEditor.getFromDocFileList === 'function') {
        const extraNames = window.nsEditor.getFromDocFileList(folio) || [];
        for (const fn of extraNames) {
          if (!fn || skipExt.test(fn) || seen.has(fn.toLowerCase())) continue;
          let dl = await wfioDownload(s.fileIOWS, rootDirSlash, fn);
          if (!dl.ok) dl = await wfioDownload(s.fileIOWS, rcvDir, fn);
          if (dl.ok) {
            seen.add(fn.toLowerCase());
            const b64 = arrayBufferToBase64(dl.data);
            files.push({
              name: fn,
              origName: fn,
              type: guessMime(fn),
              b64,
              size: dl.data.byteLength || dl.data.length || 0,
            });
          }
        }
      }
    } catch (e) { /* ignore */ }

    // C. 保底嘗試直接下載 R.PDF（某些已辦畢公文 GetDocAttach 不回傳但實體檔案仍在 Receive\R.PDF）
    if (!files.length) {
      let dl = await wfioDownload(s.fileIOWS, rcvDir, 'R.PDF');
      if (!dl.ok) dl = await wfioDownload(s.fileIOWS, rootDirSlash, 'R.PDF');
      if (dl.ok) {
        const outName = `${meta.docNo}_print.pdf`;
        files.push({
          name: outName,
          origName: 'R.PDF',
          type: 'application/pdf',
          b64: arrayBufferToBase64(dl.data),
          size: dl.data.byteLength || dl.data.length || 0,
        });
      }
    }

    if (!files.length) {
      throw new Error('查無可下載之電子本文 PDF 或附件（此件可能為純紙本收文或尚未產生電子檔）');
    }

    return { meta, files };
  }

  // 3. 開啟指定公文（若尚未開啟）
  async function ensureFolioOpen(docNo) {
    const $ = window.$;
    const cur = getAolStatus();
    if (cur.aolVisible && cur.docNo === docNo) return true;

    // 若開著其他公文，先安全關閉
    if (cur.aolVisible && cur.docNo && cur.docNo !== docNo) {
      try {
        if (window.theAOL && typeof window.theAOL.closeCurrFolio === 'function') {
          window.theAOL.closeCurrFolio();
          await sleep(400);
        }
      } catch (e) { /* ignore */ }
    }

    const b = getBuilder();
    const s = b && b.getDocByDocNo ? b.getDocByDocNo(docNo) : null;
    if (!s) throw new Error(`找不到文號 ${docNo}，請重新整理待辦清單`);

    window.theSSO.MP.openDocWithAOL(localStorage.Artifact, s, 'todolist', true);
    const ok = await waitUntil(() => {
      if (typeof window.theAOL === 'undefined' || !window.theAOL.getCurrFolio) return false;
      const f = window.theAOL.getCurrFolio();
      if (!f) return false;
      const d = window.theAOL.docObj || (f.getDocObj && f.getDocObj());
      return d && d.docNo === docNo && ($('a:contains("簡易簽辦")').length > 0 || $('#btnFolioCmds').length > 0);
    }, 10000, 200);

    if (!ok) throw new Error('等待開啟公文編輯視窗逾時，請手動確認網路連線');
    await sleep(450);
    return true;
  }

  // 4. 寫入分類號與保存年限（使用屏東驗證過之 theCustom.setValue + dm.text + span 同步）
  function applyClassification(clsNo, keepYear) {
    const $ = window.$;
    const cls = String(clsNo || '').trim();
    const keep = String(keepYear || '').trim();
    if (!cls) return { applied: false };

    const log = [];
    try {
      if (window.theAOL && window.theAOL.docObj && typeof window.theAOL.docObj.set2 === 'function') {
        const obj = { FILE_CLS: cls };
        if (keep) obj.KEEP_YEAR = keep;
        window.theAOL.docObj.set2('aol', 'ODWMSG', obj);
        log.push('ODWMSG');
      }
    } catch (e) { /* ignore */ }

    try {
      const folio = window.theAOL && window.theAOL.getCurrFolio ? window.theAOL.getCurrFolio() : null;
      const dm = folio && folio.getCurrDraftModel ? folio.getCurrDraftModel() : null;
      if (dm && typeof dm.text === 'function') {
        try { dm.text('/空白公文/分類號', cls); } catch (e) {}
        try { dm.text('//分類號', cls); } catch (e) {}
        if (keep) {
          try { dm.text('/空白公文/保存年限', keep); } catch (e) {}
          try { dm.text('//保存年限', keep); } catch (e) {}
        }
        log.push('dm');
      }
    } catch (e) { /* ignore */ }

    try {
      if (typeof window.theCustom !== 'undefined' && typeof window.theCustom.setValue === 'function') {
        window.theCustom.setValue('分類號', cls, true);
        if (keep) window.theCustom.setValue('保存年限', keep, true);
        log.push('theCustom');
      }
    } catch (e) { /* ignore */ }

    if ($) {
      const $spanCls = $('span[sync-path="/空白公文/分類號"], span[aid="分類號"]');
      if ($spanCls.length > 0) $spanCls.text(cls).trigger('input').trigger('change').trigger('apply');
      if (keep) {
        const $spanKeep = $('span[sync-path="/空白公文/保存年限"], span[aid="保存年限"]');
        if ($spanKeep.length > 0) $spanKeep.text(keep).trigger('input').trigger('change').trigger('apply');
      }
      if ($('#txClsNo').length > 0) $('#txClsNo').val(cls).trigger('input').trigger('change');
      if (keep && $('#txKeepYear').length > 0) $('#txKeepYear').val(keep).trigger('input').trigger('change');
    }

    return { applied: true, cls, keep, log };
  }

  // 追蹤使用者是否真的對指定文號點擊過「傳送（#btnSubmit）」，避免按「關閉」取消也被誤算為送出完成
  let lastSubmitClick = { docNo: '', ts: 0 };
  document.addEventListener('click', (ev) => {
    const btn = ev.target && ev.target.closest && ev.target.closest('#btnSubmit');
    if (!btn) return;
    const st = getAolStatus();
    if (st && st.docNo) {
      lastSubmitClick = { docNo: st.docNo, ts: Date.now() };
    }
  }, true);

  // 5. 選擇傳送動作（#chooseA）與呈核對象（絕不自動選「退回」，且嚴格動作絕不降級改選）
  function selectActionAndTarget(desiredAction, approverName, strictAction = false) {
    const $ = window.$;
    if (!$ || $('#chooseA').length === 0) {
      return desiredAction ? { chosen: '', actionMissing: true, wanted: String(desiredAction).trim(), available: [] } : { chosen: '' };
    }

    const act = String(desiredAction || '').trim();
    if (/退回/.test(act)) return { chosen: '', blocked: '安全規則禁止自動選擇退回' };

    const available = $('#chooseA option').map(function () { return $(this).text().trim(); }).get().filter(Boolean);
    const mustBeExact = strictAction || act === '歸檔';

    const preferred = mustBeExact
      ? [act]
      : (act ? [act, '送請簽核', '送一層核決', '歸檔', '辦畢'] : ['送請簽核', '歸檔', '辦畢']);

    let chosen = '';
    for (const candidate of preferred) {
      if (!candidate || /退回/.test(candidate)) continue;
      const $opt = $('#chooseA option').filter(function () {
        const t = $(this).text().trim();
        return mustBeExact ? (t === candidate || t.includes(candidate)) : (t === candidate || t.includes(candidate));
      });
      if ($opt.length > 0) {
        $('#chooseA').val($opt.first().val()).trigger('change');
        chosen = $opt.first().text().trim();
        break;
      }
    }

    if (!chosen && mustBeExact) {
      return { chosen: '', actionMissing: true, wanted: act, available };
    }

    if (approverName) {
      const selectors = ['#ddlApply', '#chooseD', '#chooseB', '#ddlReceiver'];
      for (const sel of selectors) {
        const $ddl = $(sel);
        if ($ddl.length > 0) {
          const $o = $ddl.find(`option:contains("${approverName}")`);
          if ($o.length > 0) $ddl.val($o.first().val()).trigger('change');
        }
      }
    }

    return { chosen };
  }

  // 6. 執行一鍵簡易簽辦填表（嚴守不碰憑證 PIN 碼、既有便簽確認防呆）
  async function cmdOpenAndSign(payload) {
    const $ = window.$;
    const docNo = String((payload && payload.docNo) || '').trim();
    if (docNo) await ensureFolioOpen(docNo);

    const folio = window.theAOL && window.theAOL.getCurrFolio ? window.theAOL.getCurrFolio() : null;
    if (!folio) throw new Error('尚未開啟任何公文編輯畫面');
    const docObj = window.theAOL.docObj || (folio.getDocObj && folio.getDocObj()) || {};
    const subject = docObj.subject || '';

    const rawOpinion = String((payload && payload.opinion) || '').trim();
    const expanded = expandTemplateVars(rawOpinion, subject);
    const opinionClean = expanded.replace(/[。.]$/, '');
    const opinionPara = opinionClean ? `${opinionClean}。` : '';
    const commentText = String((payload && payload.comment) || opinionClean).trim();

    // 確認是否需要開啟簡易簽辦
    const needDraft = payload.needDraft !== false && payload.action !== '歸檔';
    if (needDraft) {
      let dm = folio.getCurrDraftModel ? folio.getCurrDraftModel() : null;
      if (!dm) {
        const $simple = $('a:contains("簡易簽辦")');
        if ($simple.length > 0) {
          $simple.trigger('click');
          const $btn = $simple.find('button');
          if ($btn.length > 0) $btn.trigger('click');
          await waitUntil(() => {
            const f = window.theAOL && window.theAOL.getCurrFolio ? window.theAOL.getCurrFolio() : null;
            return !!(f && f.getCurrDraftModel && f.getCurrDraftModel());
          }, 7000, 200);
          await sleep(400);
          dm = folio.getCurrDraftModel ? folio.getCurrDraftModel() : null;
        }
      }

      // 既有便簽內容防呆檢查
      if (dm && opinionPara) {
        let existing = '';
        try { existing = String(dm.text('/空白公文/段落[2]/文字') || '').trim(); } catch (e) {}
        if (!existing) {
          existing = $('span[sync-path="/空白公文/段落[2]/文字"]').text().trim();
        }
        const norm = (s) => s.replace(/[\s。.,，、]/g, '');
        if (existing && norm(existing) !== norm(opinionPara) && !payload.overwriteConfirmed) {
          return {
            needOverwriteConfirm: true,
            existingText: existing,
            newText: opinionPara,
            docNo: docObj.docNo || docNo,
          };
        }

        // 寫入段落[1]主旨與段落[2]擬辦
        try {
          let curSubj = '';
          try { curSubj = String(dm.text('/空白公文/段落[1]/文字') || '').trim(); } catch (e) {}
          if (!curSubj && subject) {
            dm.text('/空白公文/段落[1]/文字', subject);
            $('span[sync-path="/空白公文/段落[1]/文字"]').text(subject).trigger('input').trigger('change');
          }
        } catch (e) { /* ignore */ }

        try { dm.text('/空白公文/段落[2]/文字', opinionPara); } catch (e) {}
        const $spanPara = $('span[sync-path="/空白公文/段落[2]/文字"]');
        if ($spanPara.length > 0) $spanPara.text(opinionPara).trigger('input').trigger('change');
      }
    }

    // 寫入簽核意見欄
    if (commentText && $) {
      const $ta = $('.signer_comment textarea');
      if ($ta.length > 0) $ta.val(commentText).trigger('input').trigger('change');
      $('.comment_text.editable').text(commentText);
    }

    // 寫入分類號與保存年限
    const clsRes = applyClassification(payload.clsNo, payload.keepYear);
    await sleep(250);

    // 重置此文號的傳送點擊紀錄，避免沿用先前舊紀錄
    const activeDocNo = docObj.docNo || docNo;
    if (lastSubmitClick.docNo === activeDocNo) lastSubmitClick = { docNo: '', ts: 0 };

    // 選擇傳送動作（送請簽核 / 送一層核決 / 歸檔；「歸檔」或明確 strictAction 找不到時絕不降級）
    const strictAction = !!(payload.strictAction || payload.action === '歸檔');
    const actRes = selectActionAndTarget(payload.action, payload.approverName, strictAction);
    if (actRes.actionMissing) {
      return {
        done: false,
        actionMissing: true,
        wantedAction: actRes.wanted,
        availableActions: actRes.available || [],
        docNo: activeDocNo,
        clsRes,
      };
    }
    await sleep(200);

    // 高亮「傳送」按鈕方便使用者核對後親自按送出與輸入自然人憑證 PIN
    let submitRect = null;
    if ($ && $('#btnSubmit:visible').length > 0) {
      const el = $('#btnSubmit:visible').get(0);
      el.scrollIntoView({ behavior: 'smooth', block: 'center' });
      const r = el.getBoundingClientRect();
      submitRect = { x: r.left + r.width / 2, y: r.top + r.height / 2 };
      // 若使用者明確要求於歸檔時觸發系統原生送出對話框（仍由使用者親自確認憑證 PIN，絕不自動填 PIN）
      if (payload.triggerSubmit && actRes.chosen && !/退回/.test(actRes.chosen)) {
        el.click();
      }
    }

    return {
      done: true,
      docNo: docObj.docNo || docNo,
      opinionFilled: opinionPara || commentText,
      clsRes,
      actionChosen: actRes.chosen,
      submitRect,
    };
  }

  // 7. 處室主任快速會辦／核稿意見填入（不自動送出「退回」）
  async function cmdFillReview(payload) {
    const $ = window.$;
    const docNo = String((payload && payload.docNo) || '').trim();
    if (docNo) await ensureFolioOpen(docNo);

    const commentText = String((payload && payload.comment) || '').trim();
    if (commentText && $) {
      const $ta = $('.signer_comment textarea');
      if ($ta.length > 0) $ta.val(commentText).trigger('input').trigger('change');
      $('.comment_text.editable').text(commentText);
    }

    if (payload.clsNo) applyClassification(payload.clsNo, payload.keepYear);
    const actRes = payload.action ? selectActionAndTarget(payload.action, payload.approverName) : { chosen: '' };

    if ($ && $('#btnSubmit:visible').length > 0) {
      $('#btnSubmit:visible').get(0).scrollIntoView({ behavior: 'smooth', block: 'center' });
    }
    return { done: true, docNo, commentText, actionChosen: actRes.chosen };
  }

  // 8. 檢查公文是否已送出關閉（供批次歸檔核對安全等待使用，含是否真有按過傳送）
  function cmdCheckFolioState(payload) {
    const st = getAolStatus();
    const targetDocNo = String((payload && payload.docNo) || '').trim();
    st.submitClickedForDoc = !!(
      targetDocNo &&
      lastSubmitClick.docNo === targetDocNo &&
      Date.now() - lastSubmitClick.ts < 5 * 60 * 1000
    );
    return st;
  }

  // 9. 重整待辦清單並驗證該公文是否已真正變更為已辦畢歸檔（讀不到清單或查無明確狀態一律列「待確認」）
  async function cmdVerifyDocArchived(payload) {
    const docNo = String((payload && payload.docNo) || '').trim();
    if (!docNo) return { confirmed: false, reason: '缺少文號' };
    try {
      const todolist = window.theSSO && window.theSSO.MP && window.theSSO.MP.todolist;
      if (!todolist || typeof todolist.load !== 'function') {
        return { confirmed: false, reason: '無法讀取待辦清單（清單模組未就緒），請至公文匣人工核對' };
      }
      todolist.load();
      const settled = await waitUntil(() => typeof window.$ === 'undefined' || window.$.active === 0, 8000, 200);
      if (!settled) {
        return { confirmed: false, reason: '待辦清單重整逾時，請至公文匣人工核對' };
      }
      await sleep(450);

      const b = getBuilder();
      if (!b || typeof b.getDocByDocNo !== 'function') {
        return { confirmed: false, reason: '無法讀取待辦清單資料，請至公文匣人工核對' };
      }
      let folderCount = 0;
      try {
        const fl = typeof b.getFolderInfoList === 'function' ? b.getFolderInfoList() : null;
        folderCount = Array.isArray(fl) ? fl.length : 0;
      } catch (e) { /* ignore */ }
      const rowCount = window.$ ? window.$('.sData #todolist_tb tbody tr, #todolist_tb tbody tr').length : 0;
      if (folderCount === 0 && rowCount === 0) {
        return { confirmed: false, reason: '無法讀取待辦清單內容，請至公文匣人工核對' };
      }

      const s = b.getDocByDocNo(docNo);
      if (!s) {
        return { confirmed: false, reason: '待辦清單查無此文號（未取得歸檔確認狀態），請至公文匣核對' };
      }
      if (s.folder === '已辦畢' || /已歸檔|歸檔/.test(s.subfolder || '') || /檔案室/.test(s.currLocate || '')) {
        return { confirmed: true, reason: `已變更為 ${s.folder || ''}/${s.subfolder || ''}` };
      }
      return { confirmed: false, reason: `目前仍在 ${s.folder || '待處理'}/${s.subfolder || ''}` };
    } catch (e) {
      return { confirmed: false, reason: String(e && e.message || e) };
    }
  }

  function cmdReloadTodolist() {
    try {
      if (window.theSSO && window.theSSO.MP && window.theSSO.MP.todolist && typeof window.theSSO.MP.todolist.load === 'function') {
        window.theSSO.MP.todolist.load();
        return { reloaded: true };
      }
    } catch (e) { /* ignore */ }
    return { reloaded: false };
  }

  // RPC 監聽器
  window.addEventListener('message', async (ev) => {
    if (ev.source !== window || !ev.data || ev.data.__tag !== REQ_TAG) return;
    const { id, cmd, payload } = ev.data;
    try {
      let data = null;
      if (cmd === 'GET_DOCS_META') data = cmdGetDocsMeta();
      else if (cmd === 'FETCH_DOC_FILES') data = await cmdFetchDocFiles(payload);
      else if (cmd === 'OPEN_AND_SIGN') data = await cmdOpenAndSign(payload);
      else if (cmd === 'FILL_REVIEW') data = await cmdFillReview(payload);
      else if (cmd === 'CHECK_FOLIO_STATE') data = cmdCheckFolioState(payload);
      else if (cmd === 'VERIFY_DOC_ARCHIVED') data = await cmdVerifyDocArchived(payload);
      else if (cmd === 'RELOAD_TODOLIST') data = cmdReloadTodolist();
      else throw new Error(`未知指令: ${cmd}`);
      window.postMessage({ __tag: RES_TAG, id, ok: true, data }, '*');
    } catch (err) {
      window.postMessage({ __tag: RES_TAG, id, ok: false, error: String(err && err.message || err) }, '*');
    }
  });
})();
