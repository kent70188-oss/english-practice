// 手機版離線：
// 1. App 本身（程式、畫面、教學、單字表）安裝時就整包存進手機，沒有網路也能打開每一頁
// 2. 看過的資料（考卷、逐字稿…）會順便存一份；「設定 → 離線使用」可以一次下載字典、發音、考卷
// 3. 下載的音檔（單字發音、例句、Podcast 集數）沒網路時從手機播放，也支援拖動進度條（分段讀取）
const BUILD = 'cf84ce1366';
const VER = '3.9.223';
const APP = 'ep-app-' + BUILD; // App 本身（每次更新換新的）
const DATA = 'ep-data'; // 看過的資料
const OFF = 'ep-offline'; // 使用者下載的離線資料
const APP_FILES = [["./", "d9852972d2"], ["dialogs.json.enc", "4ff53a3fa7"], ["drills.json.enc", "a6391dee20"], ["icon-180.png", "ac73ed65e8"], ["icon-192.png", "d2df742714"], ["icon-512.png", "afde4a8793"], ["index.html", "d9852972d2"], ["lessons.json.enc", "0ac9fe1a61"], ["lock.js", "07257424b6"], ["manifest.json", "8151e1e3d1"], ["path.json.enc", "df4aad2edf"], ["scenes.json.enc", "724f6920d2"], ["sw-reg.js", "0ba74c1e39"], ["updates.json.enc", "d0dc8ea318"], ["v7000.json", "bbc768bba3"], ["vendor/pdfjs/cmaps/78-EUC-H.bcmap", "c84a5fe05b"], ["vendor/pdfjs/cmaps/78-EUC-V.bcmap", "678dcba872"], ["vendor/pdfjs/cmaps/78-H.bcmap", "e77449427a"], ["vendor/pdfjs/cmaps/78-RKSJ-H.bcmap", "5f0f202932"], ["vendor/pdfjs/cmaps/78-RKSJ-V.bcmap", "3fa6830e3e"], ["vendor/pdfjs/cmaps/78-V.bcmap", "c58a521bdf"], ["vendor/pdfjs/cmaps/78ms-RKSJ-H.bcmap", "ef37df685e"], ["vendor/pdfjs/cmaps/78ms-RKSJ-V.bcmap", "27d4570849"], ["vendor/pdfjs/cmaps/83pv-RKSJ-H.bcmap", "c4474f77d9"], ["vendor/pdfjs/cmaps/90ms-RKSJ-H.bcmap", "994ca6d623"], ["vendor/pdfjs/cmaps/90ms-RKSJ-V.bcmap", "c4ed8e0b82"], ["vendor/pdfjs/cmaps/90msp-RKSJ-H.bcmap", "d3f02d6724"], ["vendor/pdfjs/cmaps/90msp-RKSJ-V.bcmap", "ddfc0fdb34"], ["vendor/pdfjs/cmaps/90pv-RKSJ-H.bcmap", "76218acded"], ["vendor/pdfjs/cmaps/90pv-RKSJ-V.bcmap", "7296d339f5"], ["vendor/pdfjs/cmaps/Add-H.bcmap", "cd55ec3d56"], ["vendor/pdfjs/cmaps/Add-RKSJ-H.bcmap", "9a17c268de"], ["vendor/pdfjs/cmaps/Add-RKSJ-V.bcmap", "0e4ef11ed7"], ["vendor/pdfjs/cmaps/Add-V.bcmap", "02ca7b80b5"], ["vendor/pdfjs/cmaps/Adobe-CNS1-0.bcmap", "241cccfc85"], ["vendor/pdfjs/cmaps/Adobe-CNS1-1.bcmap", "f37b5b6819"], ["vendor/pdfjs/cmaps/Adobe-CNS1-2.bcmap", "a568bee71b"], ["vendor/pdfjs/cmaps/Adobe-CNS1-3.bcmap", "ef567b5825"], ["vendor/pdfjs/cmaps/Adobe-CNS1-4.bcmap", "5f81f4782a"], ["vendor/pdfjs/cmaps/Adobe-CNS1-5.bcmap", "b7de7cea41"], ["vendor/pdfjs/cmaps/Adobe-CNS1-6.bcmap", "4eaa2ec548"], ["vendor/pdfjs/cmaps/Adobe-CNS1-UCS2.bcmap", "bee971d04c"], ["vendor/pdfjs/cmaps/Adobe-GB1-0.bcmap", "86edf14508"], ["vendor/pdfjs/cmaps/Adobe-GB1-1.bcmap", "83cc28efd5"], ["vendor/pdfjs/cmaps/Adobe-GB1-2.bcmap", "a3ce0132af"], ["vendor/pdfjs/cmaps/Adobe-GB1-3.bcmap", "c7b6cfbeac"], ["vendor/pdfjs/cmaps/Adobe-GB1-4.bcmap", "cee3007bb4"], ["vendor/pdfjs/cmaps/Adobe-GB1-5.bcmap", "a7d9440784"], ["vendor/pdfjs/cmaps/Adobe-GB1-UCS2.bcmap", "23366624ef"], ["vendor/pdfjs/cmaps/Adobe-Japan1-0.bcmap", "ce5b494e80"], ["vendor/pdfjs/cmaps/Adobe-Japan1-1.bcmap", "a766b29745"], ["vendor/pdfjs/cmaps/Adobe-Japan1-2.bcmap", "78c4e86cff"], ["vendor/pdfjs/cmaps/Adobe-Japan1-3.bcmap", "5b520d2cf3"], ["vendor/pdfjs/cmaps/Adobe-Japan1-4.bcmap", "4136c902f4"], ["vendor/pdfjs/cmaps/Adobe-Japan1-5.bcmap", "38970fd416"], ["vendor/pdfjs/cmaps/Adobe-Japan1-6.bcmap", "dfba7ab251"], ["vendor/pdfjs/cmaps/Adobe-Japan1-UCS2.bcmap", "d99c0d908b"], ["vendor/pdfjs/cmaps/Adobe-Korea1-0.bcmap", "ca8e1774cd"], ["vendor/pdfjs/cmaps/Adobe-Korea1-1.bcmap", "e9b7839631"], ["vendor/pdfjs/cmaps/Adobe-Korea1-2.bcmap", "0b8d7fd848"], ["vendor/pdfjs/cmaps/Adobe-Korea1-UCS2.bcmap", "15e4e07c96"], ["vendor/pdfjs/cmaps/B5-H.bcmap", "771d71153b"], ["vendor/pdfjs/cmaps/B5-V.bcmap", "dfc7362c15"], ["vendor/pdfjs/cmaps/B5pc-H.bcmap", "29d5fd41dc"], ["vendor/pdfjs/cmaps/B5pc-V.bcmap", "f12ae6ed23"], ["vendor/pdfjs/cmaps/CNS-EUC-H.bcmap", "1da78eb527"], ["vendor/pdfjs/cmaps/CNS-EUC-V.bcmap", "895fe03925"], ["vendor/pdfjs/cmaps/CNS1-H.bcmap", "07f422b28c"], ["vendor/pdfjs/cmaps/CNS1-V.bcmap", "7455bd92e1"], ["vendor/pdfjs/cmaps/CNS2-H.bcmap", "0570a81863"], ["vendor/pdfjs/cmaps/CNS2-V.bcmap", "c0870c3fad"], ["vendor/pdfjs/cmaps/ETHK-B5-H.bcmap", "225205ad3a"], ["vendor/pdfjs/cmaps/ETHK-B5-V.bcmap", "03e35e7fc1"], ["vendor/pdfjs/cmaps/ETen-B5-H.bcmap", "9c3b70700d"], ["vendor/pdfjs/cmaps/ETen-B5-V.bcmap", "5b637fa1b2"], ["vendor/pdfjs/cmaps/ETenms-B5-H.bcmap", "1207c93129"], ["vendor/pdfjs/cmaps/ETenms-B5-V.bcmap", "631c58a7f7"], ["vendor/pdfjs/cmaps/EUC-H.bcmap", "f88729b6a4"], ["vendor/pdfjs/cmaps/EUC-V.bcmap", "c47c42d909"], ["vendor/pdfjs/cmaps/Ext-H.bcmap", "4b6a27e112"], ["vendor/pdfjs/cmaps/Ext-RKSJ-H.bcmap", "e1c2563a6d"], ["vendor/pdfjs/cmaps/Ext-RKSJ-V.bcmap", "5443591823"], ["vendor/pdfjs/cmaps/Ext-V.bcmap", "0d88a75177"], ["vendor/pdfjs/cmaps/GB-EUC-H.bcmap", "4231eab229"], ["vendor/pdfjs/cmaps/GB-EUC-V.bcmap", "7d268732b3"], ["vendor/pdfjs/cmaps/GB-H.bcmap", "3f1c2a68bd"], ["vendor/pdfjs/cmaps/GB-V.bcmap", "b70477a973"], ["vendor/pdfjs/cmaps/GBK-EUC-H.bcmap", "08986b370a"], ["vendor/pdfjs/cmaps/GBK-EUC-V.bcmap", "4f0e0cfffa"], ["vendor/pdfjs/cmaps/GBK2K-H.bcmap", "a36052b8b5"], ["vendor/pdfjs/cmaps/GBK2K-V.bcmap", "d27b6916b7"], ["vendor/pdfjs/cmaps/GBKp-EUC-H.bcmap", "a8785a4440"], ["vendor/pdfjs/cmaps/GBKp-EUC-V.bcmap", "717f6d6585"], ["vendor/pdfjs/cmaps/GBT-EUC-H.bcmap", "e2dda44896"], ["vendor/pdfjs/cmaps/GBT-EUC-V.bcmap", "9d6ef5fa29"], ["vendor/pdfjs/cmaps/GBT-H.bcmap", "62508bbc22"], ["vendor/pdfjs/cmaps/GBT-V.bcmap", "2f0936e0bd"], ["vendor/pdfjs/cmaps/GBTpc-EUC-H.bcmap", "388eb76b53"], ["vendor/pdfjs/cmaps/GBTpc-EUC-V.bcmap", "ce125f5209"], ["vendor/pdfjs/cmaps/GBpc-EUC-H.bcmap", "5c34efa7cc"], ["vendor/pdfjs/cmaps/GBpc-EUC-V.bcmap", "36004a6bed"], ["vendor/pdfjs/cmaps/H.bcmap", "149c08c0ea"], ["vendor/pdfjs/cmaps/HKdla-B5-H.bcmap", "57ba02cf43"], ["vendor/pdfjs/cmaps/HKdla-B5-V.bcmap", "035e406455"], ["vendor/pdfjs/cmaps/HKdlb-B5-H.bcmap", "2be77ea4f4"], ["vendor/pdfjs/cmaps/HKdlb-B5-V.bcmap", "3dc7910030"], ["vendor/pdfjs/cmaps/HKgccs-B5-H.bcmap", "dbaa102622"], ["vendor/pdfjs/cmaps/HKgccs-B5-V.bcmap", "6f22784990"], ["vendor/pdfjs/cmaps/HKm314-B5-H.bcmap", "cbfb65ab0c"], ["vendor/pdfjs/cmaps/HKm314-B5-V.bcmap", "3ef5f7e35e"], ["vendor/pdfjs/cmaps/HKm471-B5-H.bcmap", "a75f2e32e5"], ["vendor/pdfjs/cmaps/HKm471-B5-V.bcmap", "2a6f2cc4d1"], ["vendor/pdfjs/cmaps/HKscs-B5-H.bcmap", "45f1793e77"], ["vendor/pdfjs/cmaps/HKscs-B5-V.bcmap", "fa5b3a1f0b"], ["vendor/pdfjs/cmaps/Hankaku.bcmap", "dfc2f635dd"], ["vendor/pdfjs/cmaps/Hiragana.bcmap", "10e7a0f20c"], ["vendor/pdfjs/cmaps/KSC-EUC-H.bcmap", "bc349367bb"], ["vendor/pdfjs/cmaps/KSC-EUC-V.bcmap", "4529ddac78"], ["vendor/pdfjs/cmaps/KSC-H.bcmap", "42e15fbce7"], ["vendor/pdfjs/cmaps/KSC-Johab-H.bcmap", "3585accc6e"], ["vendor/pdfjs/cmaps/KSC-Johab-V.bcmap", "e68b770b37"], ["vendor/pdfjs/cmaps/KSC-V.bcmap", "22b097fd37"], ["vendor/pdfjs/cmaps/KSCms-UHC-H.bcmap", "4e0ed017a2"], ["vendor/pdfjs/cmaps/KSCms-UHC-HW-H.bcmap", "d410341b19"], ["vendor/pdfjs/cmaps/KSCms-UHC-HW-V.bcmap", "6cfeb36f49"], ["vendor/pdfjs/cmaps/KSCms-UHC-V.bcmap", "3de7c5c70c"], ["vendor/pdfjs/cmaps/KSCpc-EUC-H.bcmap", "3705fd3621"], ["vendor/pdfjs/cmaps/KSCpc-EUC-V.bcmap", "1d3a11932c"], ["vendor/pdfjs/cmaps/Katakana.bcmap", "da100ad00f"], ["vendor/pdfjs/cmaps/LICENSE", "1afb5991fc"], ["vendor/pdfjs/cmaps/NWP-H.bcmap", "7d0f51c52d"], ["vendor/pdfjs/cmaps/NWP-V.bcmap", "891a866c52"], ["vendor/pdfjs/cmaps/RKSJ-H.bcmap", "a4f7d5cdd1"], ["vendor/pdfjs/cmaps/RKSJ-V.bcmap", "16ae42a46e"], ["vendor/pdfjs/cmaps/Roman.bcmap", "5755781c7e"], ["vendor/pdfjs/cmaps/UniCNS-UCS2-H.bcmap", "7f289b94c6"], ["vendor/pdfjs/cmaps/UniCNS-UCS2-V.bcmap", "6b19ece5c9"], ["vendor/pdfjs/cmaps/UniCNS-UTF16-H.bcmap", "d73d55388c"], ["vendor/pdfjs/cmaps/UniCNS-UTF16-V.bcmap", "0f7152f284"], ["vendor/pdfjs/cmaps/UniCNS-UTF32-H.bcmap", "a5872864e2"], ["vendor/pdfjs/cmaps/UniCNS-UTF32-V.bcmap", "debaa98aca"], ["vendor/pdfjs/cmaps/UniCNS-UTF8-H.bcmap", "734ad1a000"], ["vendor/pdfjs/cmaps/UniCNS-UTF8-V.bcmap", "019bd0716b"], ["vendor/pdfjs/cmaps/UniGB-UCS2-H.bcmap", "868238e34c"], ["vendor/pdfjs/cmaps/UniGB-UCS2-V.bcmap", "f5853ca83c"], ["vendor/pdfjs/cmaps/UniGB-UTF16-H.bcmap", "28963866df"], ["vendor/pdfjs/cmaps/UniGB-UTF16-V.bcmap", "1771376eef"], ["vendor/pdfjs/cmaps/UniGB-UTF32-H.bcmap", "b9ea278eb4"], ["vendor/pdfjs/cmaps/UniGB-UTF32-V.bcmap", "8167ba503a"], ["vendor/pdfjs/cmaps/UniGB-UTF8-H.bcmap", "09cc7750f6"], ["vendor/pdfjs/cmaps/UniGB-UTF8-V.bcmap", "e23616fa12"], ["vendor/pdfjs/cmaps/UniJIS-UCS2-H.bcmap", "caf525125e"], ["vendor/pdfjs/cmaps/UniJIS-UCS2-HW-H.bcmap", "97cbb8599c"], ["vendor/pdfjs/cmaps/UniJIS-UCS2-HW-V.bcmap", "f36bad9c68"], ["vendor/pdfjs/cmaps/UniJIS-UCS2-V.bcmap", "45396576a6"], ["vendor/pdfjs/cmaps/UniJIS-UTF16-H.bcmap", "16499e93f0"], ["vendor/pdfjs/cmaps/UniJIS-UTF16-V.bcmap", "44402b8f73"], ["vendor/pdfjs/cmaps/UniJIS-UTF32-H.bcmap", "bc482114d2"], ["vendor/pdfjs/cmaps/UniJIS-UTF32-V.bcmap", "2f5ec2584f"], ["vendor/pdfjs/cmaps/UniJIS-UTF8-H.bcmap", "f47956c1c7"], ["vendor/pdfjs/cmaps/UniJIS-UTF8-V.bcmap", "b3ea8d2172"], ["vendor/pdfjs/cmaps/UniJIS2004-UTF16-H.bcmap", "b8b0cc6779"], ["vendor/pdfjs/cmaps/UniJIS2004-UTF16-V.bcmap", "2872cb273d"], ["vendor/pdfjs/cmaps/UniJIS2004-UTF32-H.bcmap", "f48723212d"], ["vendor/pdfjs/cmaps/UniJIS2004-UTF32-V.bcmap", "ef16ccb310"], ["vendor/pdfjs/cmaps/UniJIS2004-UTF8-H.bcmap", "385ab762d0"], ["vendor/pdfjs/cmaps/UniJIS2004-UTF8-V.bcmap", "565560a59d"], ["vendor/pdfjs/cmaps/UniJISPro-UCS2-HW-V.bcmap", "3f0a364246"], ["vendor/pdfjs/cmaps/UniJISPro-UCS2-V.bcmap", "b1a47305fa"], ["vendor/pdfjs/cmaps/UniJISPro-UTF8-V.bcmap", "ed6b571aee"], ["vendor/pdfjs/cmaps/UniJISX0213-UTF32-H.bcmap", "15c953c364"], ["vendor/pdfjs/cmaps/UniJISX0213-UTF32-V.bcmap", "dfbe3e2955"], ["vendor/pdfjs/cmaps/UniJISX02132004-UTF32-H.bcmap", "c41dd50df0"], ["vendor/pdfjs/cmaps/UniJISX02132004-UTF32-V.bcmap", "9c48a0c654"], ["vendor/pdfjs/cmaps/UniKS-UCS2-H.bcmap", "50fcce1b2e"], ["vendor/pdfjs/cmaps/UniKS-UCS2-V.bcmap", "6743b3e073"], ["vendor/pdfjs/cmaps/UniKS-UTF16-H.bcmap", "4f46034089"], ["vendor/pdfjs/cmaps/UniKS-UTF16-V.bcmap", "cfdbfbf0b0"], ["vendor/pdfjs/cmaps/UniKS-UTF32-H.bcmap", "6b0e98e164"], ["vendor/pdfjs/cmaps/UniKS-UTF32-V.bcmap", "73bd343b18"], ["vendor/pdfjs/cmaps/UniKS-UTF8-H.bcmap", "8117d31e49"], ["vendor/pdfjs/cmaps/UniKS-UTF8-V.bcmap", "586c64948a"], ["vendor/pdfjs/cmaps/V.bcmap", "99790f12ca"], ["vendor/pdfjs/cmaps/WP-Symbol.bcmap", "3a6417abad"], ["vendor/pdfjs/pdf.min.mjs", "c3ab4c5bad"], ["vendor/pdfjs/pdf.worker.min.mjs", "baf4aaa213"], ["vendor/pdfjs/standard_fonts/FoxitDingbats.pfb", "b287e74c6f"], ["vendor/pdfjs/standard_fonts/FoxitFixed.pfb", "4243340cbc"], ["vendor/pdfjs/standard_fonts/FoxitFixedBold.pfb", "15c97093fb"], ["vendor/pdfjs/standard_fonts/FoxitFixedBoldItalic.pfb", "bed3edc392"], ["vendor/pdfjs/standard_fonts/FoxitFixedItalic.pfb", "b90b3fb18d"], ["vendor/pdfjs/standard_fonts/FoxitSerif.pfb", "be4ddd22a9"], ["vendor/pdfjs/standard_fonts/FoxitSerifBold.pfb", "025fee3fb9"], ["vendor/pdfjs/standard_fonts/FoxitSerifBoldItalic.pfb", "b402fc7a75"], ["vendor/pdfjs/standard_fonts/FoxitSerifItalic.pfb", "707bea637b"], ["vendor/pdfjs/standard_fonts/FoxitSymbol.pfb", "8dc16c6d39"], ["vendor/pdfjs/standard_fonts/LICENSE_FOXIT", "689c532308"], ["vendor/pdfjs/standard_fonts/LICENSE_LIBERATION", "0898cb73de"], ["vendor/pdfjs/standard_fonts/LiberationSans-Bold.ttf", "39a96b7556"], ["vendor/pdfjs/standard_fonts/LiberationSans-BoldItalic.ttf", "47bc338b0f"], ["vendor/pdfjs/standard_fonts/LiberationSans-Italic.ttf", "b48affb96d"], ["vendor/pdfjs/standard_fonts/LiberationSans-Regular.ttf", "e8b7fa6605"], ["vendor/pdfjs/wasm/LICENSE_JBIG2", "e73df5405f"], ["vendor/pdfjs/wasm/LICENSE_OPENJPEG", "a1a529b822"], ["vendor/pdfjs/wasm/LICENSE_PDFJS_JBIG2", "c713f54cb3"], ["vendor/pdfjs/wasm/LICENSE_PDFJS_OPENJPEG", "2895ddf279"], ["vendor/pdfjs/wasm/LICENSE_PDFJS_QCMS", "91a00c6d30"], ["vendor/pdfjs/wasm/LICENSE_QCMS", "8a32a9bd9d"], ["vendor/pdfjs/wasm/jbig2.wasm", "16f75bd4a3"], ["vendor/pdfjs/wasm/jbig2_nowasm_fallback.js", "50e9c902e7"], ["vendor/pdfjs/wasm/openjpeg.wasm", "44fc21698d"], ["vendor/pdfjs/wasm/openjpeg_nowasm_fallback.js", "e7114844f6"], ["vendor/pdfjs/wasm/qcms_bg.wasm", "64cbfa6aad"], ["vendor/pdfjs/wasm/quickjs-eval.js", "12cc175065"], ["vendor/pdfjs/wasm/quickjs-eval.wasm", "124c93473b"], ["videos.json.enc", "75a1534356"], ["wordspace.json.enc", "ebbd461673"]]; // [檔名, 內容的 sha1 前 10 碼]
// 節目、影片清單：手機裡有就馬上給，同時去網站拿新的，有變再通知畫面更新
const LIST = /\/data\/(podcast\/(titles\/)?[\w-]+\.json|videos-\w+\.json|(catalog|corpus|s2t|s2t_fix|news|books\/index|words\/index)\.json)$/;
// App 的畫面和程式（文字檔）整包放在 sw-shell.js，跟著這支背景程式一起讀進來：打開 App 不用等手機的暫存（Cache Storage）。
// 使用者下載了幾萬個離線檔案時，iPhone 第一次讀暫存要好幾秒，那段時間整片黑
importScripts('sw-shell.js?v=401b895f08');
if (self.SHELL?.id !== '401b895f08') throw new Error('還不是新版 sw-shell.js'); // 網站剛更新、還拿到舊檔：這次不換
const TYPE = { js: 'text/javascript', mjs: 'text/javascript', css: 'text/css', html: 'text/html', json: 'application/json' };
const BASE = new URL('./', self.location.href).pathname;
const reply = (body, f) => new Response(body, { headers: { 'Content-Type': `${TYPE[f.split('.').pop()] || 'text/html'}; charset=utf-8` } });
// ---- 密碼鎖：SHELL.e 是加密過的程式。鑰匙是輸入密碼後（web_lock.js）存在這支裝置的 IndexedDB，沒有鑰匙就只看得到密碼畫面 ----
const NAMES = new Set(SHELL.n || Object.keys(SHELL.f)), LOCKED = new Set(["dialogs.json", "drills.json", "lessons.json", "path.json", "scenes.json", "updates.json", "videos.json", "wordspace.json"]); // LOCKED：另外加密的 json（<檔名>.enc）
function inflate(src, size) {
  const out = new Uint8Array(size);
  let pos = 0, bit = 0, o = 0;
  const bits = (n) => { let v = 0; for (let i = 0; i < n; i++) { v |= ((src[pos] >> bit) & 1) << i; if (++bit === 8) (bit = 0), pos++; } return v; };
  const table = (lens) => { // 每種長度有幾個碼、依序是哪些符號
    const count = new Uint16Array(16), offs = new Uint16Array(16), sym = new Uint16Array(lens.length);
    for (const l of lens) count[l]++;
    count[0] = 0;
    for (let i = 1; i < 16; i++) offs[i] = offs[i - 1] + count[i - 1];
    lens.forEach((l, i) => { if (l) sym[offs[l]++] = i; });
    return { count, sym };
  };
  const decode = ({ count, sym }) => {
    let code = 0, first = 0, index = 0;
    for (let l = 1; l < 16; l++) {
      code |= bits(1);
      if (code - count[l] < first) return sym[index + code - first];
      index += count[l]; first = (first + count[l]) << 1; code <<= 1;
    }
    throw new Error('壓縮檔壞了');
  };
  const LB = [3, 4, 5, 6, 7, 8, 9, 10, 11, 13, 15, 17, 19, 23, 27, 31, 35, 43, 51, 59, 67, 83, 99, 115, 131, 163, 195, 227, 258];
  const LX = [0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 2, 2, 2, 2, 3, 3, 3, 3, 4, 4, 4, 4, 5, 5, 5, 5, 0];
  const DB = [1, 2, 3, 4, 5, 7, 9, 13, 17, 25, 33, 49, 65, 97, 129, 193, 257, 385, 513, 769, 1025, 1537, 2049, 3073, 4097, 6145, 8193, 12289, 16385, 24577];
  for (let last = 0; !last;) {
    last = bits(1);
    const type = bits(2);
    if (type === 0) {
      if (bit) (bit = 0), pos++;
      const n = src[pos] | (src[pos + 1] << 8);
      out.set(src.subarray(pos + 4, pos + 4 + n), o); pos += 4 + n; o += n;
      continue;
    }
    let lit, dist;
    if (type === 1) {
      lit = table(Array.from({ length: 288 }, (_, i) => (i < 144 ? 8 : i < 256 ? 9 : i < 280 ? 7 : 8)));
      dist = table(Array(30).fill(5));
    } else {
      const nl = bits(5) + 257, nd = bits(5) + 1, nc = bits(4) + 4, cl = Array(19).fill(0), lens = [];
      for (let i = 0; i < nc; i++) cl[[16, 17, 18, 0, 8, 7, 9, 6, 10, 5, 11, 4, 12, 3, 13, 2, 14, 1, 15][i]] = bits(3);
      const ct = table(cl);
      while (lens.length < nl + nd) {
        const s = decode(ct);
        if (s < 16) { lens.push(s); continue; }
        const v = s === 16 ? lens[lens.length - 1] : 0;
        for (let n = s === 16 ? 3 + bits(2) : s === 17 ? 3 + bits(3) : 11 + bits(7); n > 0; n--) lens.push(v);
      }
      lit = table(lens.slice(0, nl)); dist = table(lens.slice(nl));
    }
    for (let s = decode(lit); s !== 256; s = decode(lit)) {
      if (s < 256) { out[o++] = s; continue; }
      const n = LB[s - 257] + bits(LX[s - 257]), d = decode(dist), back = DB[d] + bits(d < 4 ? 0 : (d >> 1) - 1);
      for (let i = 0; i < n; i++, o++) out[o] = out[o - back];
    }
  }
  return out;
}
const lockKey = () => new Promise((ok) => {
  const r = indexedDB.open('ep-lock', 1);
  r.onupgradeneeded = () => r.result.createObjectStore('k');
  r.onerror = () => ok(null);
  r.onsuccess = () => { const q = r.result.transaction('k', 'readonly').objectStore('k').get('key'); q.onsuccess = () => { ok(q.result || null); r.result.close(); }; q.onerror = () => { ok(null); r.result.close(); }; };
});
async function unseal(u) { // 格式見 tools/lock.py
  const jwk = (await lockKey()) || (await new Promise((r) => setTimeout(r, 300)), await lockKey()); // 剛切回來時資料庫偶爾讀不到，再試一次
  if (!jwk) throw new Error('還沒輸入密碼');
  const EC = { name: 'ECDH', namedCurve: 'P-256' }, eph = u.slice(12, 77);
  const mine = await crypto.subtle.importKey('jwk', jwk, EC, false, ['deriveBits']), other = await crypto.subtle.importKey('raw', eph, EC, false, []);
  const sec = new Uint8Array(await crypto.subtle.deriveBits({ name: 'ECDH', public: other }, mine, 256)), mix = new Uint8Array(97);
  mix.set(sec); mix.set(eph, 32);
  const key = await crypto.subtle.importKey('raw', await crypto.subtle.digest('SHA-256', mix), 'AES-GCM', false, ['decrypt']);
  const gz = new Uint8Array(await crypto.subtle.decrypt({ name: 'AES-GCM', iv: u.slice(77, 89) }, key, u.slice(89)));
  if (self.DecompressionStream) return new Response(new Blob([gz]).stream().pipeThrough(new DecompressionStream('gzip'))).text();
  return new TextDecoder().decode(inflate(gz.subarray(10), new DataView(gz.buffer).getUint32(gz.length - 4, true)));
}
let opened = SHELL.f ? Promise.resolve(SHELL.f) : null;
const files = () => (opened ||= unseal(Uint8Array.from(atob(SHELL.e), (c) => c.charCodeAt(0))).then(JSON.parse).catch(() => (opened = null)));
if (SHELL.e) files(); // 先解好，等一下馬上拿得到
const shell = async (f) => { const all = NAMES.has(f) && (await files()); return all ? reply(all[f], f) : null; };
const sha = async (buf) => [...new Uint8Array(await crypto.subtle.digest('SHA-1', buf))].map((x) => x.toString(16).padStart(2, '0')).join('').slice(0, 10);

// 新版安裝：內容沒變的檔案從手機裡的舊版複製，只下載有變的（以前每次更新都重新下載整包 8 MB）
async function install() {
  const now = await caches.open(APP), olds = [];
  for (const k of await caches.keys()) if (k.startsWith('ep-app-') && k !== APP) olds.push(await caches.open(k));
  const one = async ([f, h]) => {
    for (const c of olds) {
      const r = await c.match(f);
      if (r && (await sha(await r.clone().arrayBuffer())) === h) return now.put(f, r);
    }
    const r = await fetch(f + '?v=' + h, { cache: 'reload' });
    if (!r.ok) throw new Error(f);
    // 網站剛更新時可能還拿到舊檔：程式檔對不上就整個不換，下次打開再裝，新舊版不會混在一起
    if (/(\/|\.(js|mjs|css|html|json))$/.test(f) && (await sha(await r.clone().arrayBuffer())) !== h) throw new Error('還不是新版 ' + f);
    return now.put(f, r);
  };
  const todo = [...APP_FILES];
  await Promise.all(Array.from({ length: 6 }, async () => { while (todo.length) await one(todo.shift()); }));
}

self.addEventListener('install', (e) => {
  e.waitUntil((async () => {
    try { await install(); } catch (err) { await caches.delete(APP); throw err; }
    // 裝好先等著，畫面會挑安全的時候叫它換（renderer/webupdate.js），不然就等 App 關掉再開：畫面載到一半就換，新舊程式會混在一起、整個打不開。
    // （很舊的版本不會回報「開好了」，直接換過去）
    for (const k of await caches.keys()) if (k.startsWith('ep-app-') && k !== APP) {
      const r = await (await caches.open(k)).match('sw-reg.js');
      if (r && (await r.text()).includes('ep-ready')) return;
    }
    await self.skipWaiting();
  })());
});
// 這裡不能做慢的事（例如刪舊檔）：做完以前 iPhone 不會給畫面，整片黑
self.addEventListener('activate', (e) => e.waitUntil(clients.claim()));
self.addEventListener('message', (e) => {
  if (e.data === 'ep-skip') self.skipWaiting();
  if (e.data === 'ep-ver') e.ports[0]?.postMessage(VER);
  if (e.data === 'ep-open') e.waitUntil(files().then((f) => e.ports[0]?.postMessage(!!f))); // 密碼畫面問：開得了嗎
  // 新版真的打開了，才刪舊版的檔案
  if (e.data === 'ep-ready' && self.registration.active?.scriptURL && !self.registration.waiting && !self.registration.installing) e.waitUntil((async () => {
    if (!(await (await caches.open(APP)).match('./'))) return;
    for (const k of await caches.keys()) if ((k.startsWith('ep-app-') && k !== APP) || k === 'ep-v2') await caches.delete(k);
  })().catch(() => {}));
});

const isMedia = (url, req) => req.headers.has('range') || /\.(mp3|m4a|wav|aac|ogg|mp4|bin)$/i.test(url.pathname) || req.destination === 'audio' || req.destination === 'video';

// 從手機裡的整個檔案切出瀏覽器要的那一段（拖動進度條時會要一段一段的）
async function fromBlob(res, range) {
  const blob = await res.blob();
  const type = res.headers.get('Content-Type') || 'audio/mpeg';
  const size = blob.size;
  const m = /bytes=(\d*)-(\d*)/.exec(range || '');
  if (!m) return new Response(blob, { status: 200, headers: { 'Content-Type': type, 'Content-Length': String(size), 'Accept-Ranges': 'bytes' } });
  let s = m[1] === '' ? Math.max(0, size - Number(m[2])) : Number(m[1]);
  let e = m[1] !== '' && m[2] !== '' ? Math.min(Number(m[2]), size - 1) : size - 1;
  if (s >= size) return new Response(null, { status: 416, headers: { 'Content-Range': `bytes */${size}` } });
  return new Response(blob.slice(s, e + 1), { status: 206, headers: { 'Content-Type': type, 'Content-Length': String(e - s + 1), 'Content-Range': `bytes ${s}-${e}/${size}`, 'Accept-Ranges': 'bytes' } });
}

self.addEventListener('fetch', (e) => {
  const req = e.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  if (isMedia(url, req)) {
    // 音檔、影片：有下載到手機就從手機播，沒有就照常從網路讀（不另外存，太大）
    e.respondWith((async () => {
      const hit = (await caches.open(OFF).then((c) => c.match(req.url, { ignoreSearch: url.origin === location.origin }))) || (url.origin === location.origin && (await caches.match(req.url, { ignoreSearch: true })));
      if (hit) return fromBlob(hit, req.headers.get('range'));
      return fetch(req);
    })());
    return;
  }
  if (url.origin !== location.origin) return;
  const isData = /\/data\/|\/english-practice-media\//.test(url.pathname);
  if (!isData) {
    const name = req.mode === 'navigate' ? './' : url.pathname.slice(BASE.length);
    // App 本身：直接用手機裡的這一版，打開不用等網路（有新版時 sw.js 會在背景裝好，web.js 再換過去）
    e.respondWith((async () => {
      const now = await shell(name); // 還沒輸入密碼時是 null：打開頁面會拿到密碼畫面
      if (now) return now;
      if (LOCKED.has(name)) {
        const enc = (await Promise.race([caches.open(APP).then((app) => app.match(name + '.enc')).catch(() => null), new Promise((ok) => setTimeout(ok, 3000))])) || (await fetch(name + '.enc', { cache: 'no-cache' }));
        return reply(await unseal(new Uint8Array(await enc.arrayBuffer())), name);
      }
      const find = caches.open(APP).then((app) => (req.mode === 'navigate' ? app.match('./') : app.match(url.origin + url.pathname))).catch(() => null);
      // 手機的儲存空間卡住：最多等 3 秒就改從網站拿，不要一直黑著
      const hit = await Promise.race([find, new Promise((ok) => setTimeout(ok, 3000))]);
      return hit || fetch(req.url, { cache: 'no-cache' }).catch(async () => (await find) || Response.error());
    })());
    return;
  }
  const saved = async () => (await (await caches.open(OFF)).match(url.origin + url.pathname)) || (await caches.match(req)) || (await caches.match(req, { ignoreSearch: true }));
  if (req.headers.has('x-ep-off')) return void e.respondWith(fetch(req.url, { cache: 'no-cache' })); // 離線下載自己會存，這裡不要再存一份（以前每個檔案都占兩倍空間）
  const must = req.headers.has('x-ep-fresh'); // 畫面已經有清單、在背景要最新的（web_snap.js）：只給網站上的，慢也等，絕不拿手機裡的舊檔頂替
  const quick = !must && LIST.test(url.pathname) && req.cache !== 'no-store', old = quick ? saved().catch(() => null) : null;
  const net = (quick ? old : Promise.resolve()).then(() => fetch(req, { cache: 'no-cache' })) // 每次都問一下網站有沒有新版（沒變就很快），更新後馬上看得到
    .then((res) => {
      if (res.ok) {
        const copy = res.clone(), cmp = quick && res.clone();
        e.waitUntil((async () => { // 離線資料裡已經有的，直接更新那一份，不另外存
          const was = quick && (await old);
          const differ = was && (await was.clone().text()) !== (await cmp.text());
          const off = await caches.open(OFF), had = await off.match(url.origin + url.pathname);
          await (had ? off.put(url.origin + url.pathname, copy) : (await caches.open(DATA)).put(req, copy)).catch(() => {}); // 空間滿了就不存
          if (differ) (await clients.get(e.clientId))?.postMessage({ epData: url.pathname.split('/data/')[1] });
        })().catch(() => {}));
      }
      return res;
    });
  if (must) return void e.respondWith(net);
  const answer = net.catch(async () => (await saved()) || Response.error());
  if (quick) {
    e.waitUntil(net.catch(() => {}));
    const first = old.then((r) => (r ? r.clone() : answer));
    // 試題清單：首頁要等它才畫得出來，暫存半秒還沒讀到就先用 App 裡附的那份
    const name = url.pathname.slice(BASE.length), spare = async () => (await shell(name)) || first;
    if (NAMES.has(name)) return void e.respondWith(Promise.race([first.then((r) => (r.ok ? r : spare())), new Promise((ok) => setTimeout(() => ok(spare()), 400))]));
    return void e.respondWith(first);
  }
  // 網路很慢：資料等 2 秒還沒來，手機裡存過的先拿出來用
  const slow = () => new Promise((ok) => setTimeout(async () => { const r = await saved().catch(() => null); if (r) ok(r); }, 2000));
  e.respondWith(Promise.race([answer, slow()]));
});
// const VERSION = '3.9.223（手機版 12/31 01:17 更新）'; // 3865bae046
