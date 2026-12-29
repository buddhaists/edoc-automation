/*
 * 版本設定（屏東縣各校通用版）
 * 改裝自桃園市石門國小阿凱老師開源專案 tw-school-gongwen-autofill（MIT License）。
 * 預設乾淨去識別化、不含特定學校真實人名與機密資訊；
 * 新安裝會自動打開「我的設定」與導覽教學；已存過設定的電腦會沿用自己的 chrome.storage.local 設定。
 */
(function (root) {
  'use strict';

  // 屏東縣學校常用檔案分類號與法定保存年限對照表（111~711）
  const PT_CLASS_KEEP_YEARS = {
    '111': '永久', '112': '10', '113': '3', '114': '10', '115': '5', '116': '5', '119': '3',
    '211': '10', '212': '10', '213': '5', '214': '5', '215': '5', '216': '5', '217': '5',
    '221': '永久', '222': '10', '223': '永久', '224': '5', '225': '5', '226': '5', '229': '3',
    '311': '5', '312': '10', '313': '5', '319': '3',
    '321': '5', '322': '5', '323': '5', '329': '3',
    '331': '5', '332': '5', '333': '5', '339': '5',
    '411': '10', '412': '10', '413': '5', '414': '5', '415': '5', '416': '5', '419': '3',
    '421': '永久', '422': '永久', '423': '永久', '424': '10', '425': '永久', '426': '5', '427': '5', '428': '5', '429': '3',
    '431': '5', '432': '5', '439': '3',
    '441': '5', '442': '5', '449': '3',
    '451': '10', '452': '10', '453': '5', '454': '5', '459': '3',
    '511': '永久', '512': '10', '513': '10', '514': '10', '515': '5', '519': '3',
    '521': '10', '522': '10', '523': '5', '524': '5', '525': '10', '526': '10', '529': '3',
    '531': '10', '532': '10', '533': '30', '534': '3', '535': '5', '539': '3',
    '611': '20', '612': '5', '619': '3',
    '711': '永久',
  };

  const TEMPLATES = [
    { label: '文存查', text: '文存查。', level: '第二層決行' },
    { label: '轉知所屬同仁知悉', text: '擬轉知所屬同仁知悉，文存查。', level: '第二層決行' },
    { label: '請相關人員踴躍報名參加', text: '擬請相關人員踴躍報名參加，文存查。', level: '第二層決行' },
    { label: '依規定辦理', text: '擬依規定辦理。', level: '第二層決行' },
    { label: '依限填報後文存查', text: '擬依限填報後文存查。', level: '第二層決行' },
    { label: '網路公告周知並轉知所屬', text: '擬公告於學校網站周知並轉知所屬，文存查。', level: '第二層決行' },
    { label: '陳 鈞長 核示', text: '擬請 鈞長 核示。', level: '第一層決行' },
    {
      label: '出差研習（公差假出席）',
      text: '擬：\n1.職將報名參加「{活動}」，時間為{時間}，將於差勤系統以公(差)假登記出席。\n2.敬會人事室辦理相關差假登記事宜。',
      level: '第一層決行',
      coUnit: '人事主任（請改姓名）',
      coUnitParent: '人事室',
    },
  ];

  root.GW_PT_KEEP_YEARS = PT_CLASS_KEEP_YEARS;
  root.GW_EDITION = {
    id: 'pingtung',
    label: '屏東縣各校通用版',
    county: '屏東縣',
    edocUrl: 'https://ode2022.pthg.gov.tw/ms/SSO.html',
    edocHost: 'ode2022.pthg.gov.tw',
    schoolDomainSuffix: '.ptc.edu.tw',
    installUrl: 'https://github.com/buddhaists/edoc-automation/blob/main/pingtung-gongwen-extension/README-PINGTUNG.md',
    convertHost: 'tw.edu.ptc.gw_convert', // Word／Excel 轉 PDF 本機元件名稱（選用）
    defaultCreateUrl: '', // 通用公版不預設特定學校，由各校貼上自家 NSS 處室公告頁或首頁
    openOptionsOnInstall: true, // 第一次安裝自動打開「我的設定」與導覽教學
    suggested: TEMPLATES, // 設定頁「加入建議範本」用
    keepYears: PT_CLASS_KEEP_YEARS,
    // 去識別化「資訊／總務組長屏東公版範例」，可在設定頁一鍵套用切換
    chiefPreset: {
      office: '總務處',
      title: '資訊組長',
      classes: [
        { cls: '415', name: '總務經常性業務（5年）', caseNo: '01' },
        { cls: '611', name: '資訊業務（20年）', caseNo: '01' },
        { cls: '612', name: '資訊經常性業務（5年）', caseNo: '01' },
        { cls: '113', name: '研習培訓（3年）', caseNo: '01' },
      ],
      templates: TEMPLATES,
    },
    defaults: {
      configured: false, // 第一次安裝需先填自己的職稱與常用分類號
      office: '',
      title: '',
      createUrl: '',
      classes: [],
      templates: TEMPLATES,
    },
  };
})(typeof globalThis !== 'undefined' ? globalThis : this);
