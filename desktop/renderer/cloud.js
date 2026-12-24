// 雲端備份（GitHub 私人倉庫）：手機版和電腦版共用
// 設定（倉庫、權杖）只存在這台裝置，不會放進備份檔；備份檔放在倉庫的 backups/ 資料夾，一天一個（手機、電腦分開），保留最近 60 個
// 匯入的書很大：不放進每天的備份，一本一個檔放在 books/（只留最新的），內容有變才重傳；備份檔裡的 bookIds 記著有哪幾本
const API = 'https://api.github.com';
const KEEP_FILES = 60;
const DAY = 86400000;
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);
const ymd = (d = new Date()) => `${d.getFullYear()}${String(d.getMonth() + 1).padStart(2, '0')}${String(d.getDate()).padStart(2, '0')}`;
const when = (t) => (t ? new Date(t).toLocaleString('zh-TW', { month: 'numeric', day: 'numeric', hour: '2-digit', minute: '2-digit' }) : '');

// UTF-8 字串 ↔ base64（GitHub 檔案內容要 base64；大檔案分段轉，避免手機記憶體不夠）
function toB64(str) {
  const bytes = new TextEncoder().encode(str);
  let bin = '';
  for (let i = 0; i < bytes.length; i += 0x8000) bin += String.fromCharCode(...bytes.subarray(i, i + 0x8000));
  return btoa(bin);
}

/**
 * @param {object} o
 * @param {() => Promise<object|null>} o.loadCfg 讀設定 {repo, token, last, err}
 * @param {(cfg: object) => Promise<void>} o.saveCfg 存設定
 * @param {() => Promise<object>} o.getData 產生備份內容（手機版備份格式）
 * @param {(data: object) => Promise<void>} o.restore 用備份內容還原
 * @param {string} o.device 'phone' 或 'pc'（檔名用，手機和電腦的備份分開）
 */
export function makeCloud(o) {
  const gh = async (cfg, path, opts = {}) => {
    const r = await fetch(API + path, {
      ...opts,
      headers: { Authorization: `Bearer ${cfg.token}`, Accept: opts.raw ? 'application/vnd.github.raw+json' : 'application/vnd.github+json', 'X-GitHub-Api-Version': '2022-11-28', ...(opts.body ? { 'Content-Type': 'application/json' } : {}) },
    });
    if (r.status === 401) throw new Error('權杖不對或已經過期，請到 GitHub 重新產生一組權杖');
    if (r.status === 403) throw new Error('權杖沒有這個倉庫的寫入權限（Contents 要選 Read and write）');
    if (r.status === 404 && !opts.allow404) throw new Error('找不到倉庫，請確認名稱（帳號/倉庫名稱），以及權杖有選這個倉庫');
    if (!r.ok && r.status !== 404) throw new Error(`GitHub 回應錯誤（${r.status}）`);
    return r;
  };
  const repoPath = (cfg) => `/repos/${cfg.repo.split('/').map(encodeURIComponent).join('/')}`;
  const filePath = (cfg, name) => `${repoPath(cfg)}/contents/backups/${encodeURIComponent(name)}`;

  async function test(cfg) {
    const r = await (await gh(cfg, repoPath(cfg))).json();
    if (!r.private) throw new Error('這個倉庫是公開的，任何人都看得到你的紀錄。請改用私人（Private）倉庫');
    if (r.permissions && !r.permissions.push) throw new Error('權杖只能讀、不能寫，Contents 要選 Read and write');
    return r;
  }
  async function list(cfg) {
    const r = await gh(cfg, `${repoPath(cfg)}/contents/backups`, { allow404: true });
    if (r.status === 404) return [];
    return (await r.json()).filter((f) => f.type === 'file' && f.name.endsWith('.json')).sort((a, b) => b.name.localeCompare(a.name));
  }
  const bookPath = (cfg, id) => `${repoPath(cfg)}/contents/books/${encodeURIComponent(id)}.json`;
  const hash = (s) => { let a = 0x811c9dc5, b = 5381; for (let i = 0; i < s.length; i++) { const k = s.charCodeAt(i); a = Math.imul(a ^ k, 16777619); b = (Math.imul(b, 33) + k) | 0; } return `${s.length}-${(a >>> 0).toString(36)}-${(b >>> 0).toString(36)}`; };
  async function uploadBooks(cfg, books) {
    const sent = cfg.books?.repo === cfg.repo ? cfg.books : { repo: cfg.repo };
    let shas = null;
    for (const x of books) {
      const s = JSON.stringify(x), h = hash(s), id = x.b.id;
      if (sent[id] === h) continue;
      if (!shas) { const r = await gh(cfg, `${repoPath(cfg)}/contents/books`, { allow404: true }); shas = r.status === 404 ? {} : Object.fromEntries((await r.json()).map((f) => [f.name, f.sha])); }
      await gh(cfg, bookPath(cfg, id), { method: 'PUT', body: JSON.stringify({ message: `備份書籍 ${id}`, content: toB64(s), sha: shas[`${id}.json`] }) });
      sent[id] = h;
      cfg.books = sent;
      await o.saveCfg(cfg); // 傳到一半斷線，下次從沒傳的那本接著傳
    }
  }
  async function upload(cfg) {
    const { books = [], ...data } = await o.getData();
    if (o.books) { await uploadBooks(cfg, books); data.bookIds = books.map((x) => x.b.id); }
    const name = `英文練習備份_${ymd()}_${o.device === 'pc' ? '電腦' : '手機'}.json`;
    const cur = await gh(cfg, filePath(cfg, name), { allow404: true });
    const sha = cur.status === 404 ? undefined : (await cur.json()).sha;
    await gh(cfg, filePath(cfg, name), { method: 'PUT', body: JSON.stringify({ message: `備份 ${name}`, content: toB64(JSON.stringify(data)), sha }) });
    // 只留最近 60 個
    try {
      const all = await list(cfg);
      for (const f of all.slice(KEEP_FILES)) await gh(cfg, filePath(cfg, f.name), { method: 'DELETE', body: JSON.stringify({ message: `刪除舊備份 ${f.name}`, sha: f.sha }) });
    } catch {}
    cfg.last = Date.now();
    delete cfg.err;
    await o.saveCfg(cfg);
    return name;
  }
  async function download(cfg, name) {
    const r = await gh(cfg, filePath(cfg, name), { raw: true });
    const data = JSON.parse(await r.text());
    if (o.books && Array.isArray(data.bookIds)) {
      data.books = [];
      for (const id of data.bookIds) { const f = await gh(cfg, bookPath(cfg, id), { raw: true, allow404: true }); if (f.status !== 404) data.books.push(JSON.parse(await f.text())); }
    }
    return data;
  }
  // 每天第一次打開：超過 20 小時沒備份就自動備份（失敗不打擾，下次再試，設定頁會顯示原因）
  async function auto() {
    const cfg = await o.loadCfg();
    if (!cfg?.repo || !cfg?.token || Date.now() - (cfg.last || 0) < 20 * 3600000) return;
    try { await upload(cfg); } catch (e) { cfg.err = e.message; await o.saveCfg(cfg); }
  }

  // 設定頁的那一塊
  async function mount(box) {
    if (!box) return;
    const cfg = (await o.loadCfg()) || {};
    const on = cfg.repo && cfg.token;
    const stale = on && cfg.last && Date.now() - cfg.last > 3 * DAY;
    box.innerHTML = `<div class="cloud-bk"><b>雲端備份（GitHub 私人倉庫）</b>
      ${on ? `<p>已連到 <b>${esc(cfg.repo)}</b>。每天第一次打開會自動備份。${cfg.last ? `上次備份：${esc(when(cfg.last))}` : '還沒備份過。'}${stale ? '（超過 3 天沒備份了）' : ''}</p>
        ${cfg.err ? `<p class="cloud-err">上次自動備份失敗：${esc(cfg.err)}</p>` : ''}
        <div class="bk-btns"><button class="btn accent" data-cloud="up">立即備份</button><button class="btn" data-cloud="list">從雲端還原</button><button class="btn subtle" data-cloud="off">更改設定</button></div>
        <div class="cloud-list"></div>`
      : `<p>設定一次，之後每天第一次打開會自動把備份（${o.books ? '含匯入的書' : '學習紀錄'}）存到你的 GitHub 私人倉庫，不佔空間；換手機或電腦也能從這裡還原。</p>
        <ol class="cloud-steps"><li>到 <a href="https://github.com/new" data-open="https://github.com/new">github.com/new</a> 建一個 <b>Private（私人）</b>倉庫，例如 english-practice-backup</li>
        <li>到 <a href="https://github.com/settings/personal-access-tokens/new" data-open="https://github.com/settings/personal-access-tokens/new">產生權杖</a>：Repository access 選「Only select repositories」→ 這個倉庫；Permissions 的 Contents 選「Read and write」</li>
        <li>把倉庫名稱和權杖填在下面</li></ol>
        <label class="cloud-f">倉庫<input id="cloud-repo" placeholder="english-practice-backup" value="${esc(cfg.repo || '')}" autocomplete="off" autocapitalize="off" spellcheck="false"></label>
        <label class="cloud-f">權杖<input id="cloud-token" type="password" placeholder="github_pat_…" autocomplete="off"></label>
        <div class="bk-btns"><button class="btn accent" data-cloud="save">連線並備份</button></div>
        <p class="muted cloud-note">權杖只存在這台裝置，不會放進備份檔，也不會傳到 GitHub 以外的地方。</p>`}
      <p class="cloud-msg muted" role="status"></p></div>`;
    const msg = (t, bad) => { const m = box.querySelector('.cloud-msg'); m.textContent = t; m.classList.toggle('cloud-err', !!bad); if (bad) m.scrollIntoView({ block: 'center' }); };
    box.onclick = async (e) => {
      const b = e.target.closest('[data-cloud]');
      if (!b) return;
      const act = b.dataset.cloud;
      b.disabled = true;
      try {
        if (act === 'save') {
          let repo = box.querySelector('#cloud-repo').value.trim().replace(/^https?:\/\/github\.com\//, '').replace(/\.git$/, '').replace(/\/+$/, '');
          const token = box.querySelector('#cloud-token').value.trim();
          if (!/^[\w.-]+(\/[\w.-]+)?$/.test(repo)) throw new Error(repo ? '倉庫名稱不對，只能有英文、數字和 - _ .' : '請填倉庫名稱');
          if (!token) throw new Error('請貼上權杖');
          msg('連線中…');
          if (!repo.includes('/')) repo = `${(await (await gh({ token }, '/user')).json()).login}/${repo}`; // 只填倉庫名稱：帳號用權杖查
          const c = { repo, token };
          await test(c);
          msg('備份中…');
          await o.saveCfg(c);
          await upload(c);
          return mount(box);
        }
        if (act === 'off') {
          if (!confirm('要清掉這台裝置的雲端備份設定嗎？（雲端上的備份不會刪除）')) return;
          await o.saveCfg({ repo: cfg.repo });
          return mount(box);
        }
        if (act === 'up') {
          msg('備份中…');
          const name = await upload(cfg);
          await mount(box);
          return msg(`備份好了：${name}`);
        }
        if (act === 'list') {
          msg('讀取雲端備份…');
          const files = await list(cfg);
          msg(files.length ? '點一個備份來還原（會取代這台裝置現在的紀錄）：' : '雲端上還沒有備份。');
          box.querySelector('.cloud-list').innerHTML = files.map((f) => `<button class="btn subtle cloud-item" data-cloud="get" data-name="${esc(f.name)}">${esc(f.name.replace(/^英文練習備份_|\.json$/g, '').replace(/^(\d{4})(\d{2})(\d{2})_/, '$1/$2/$3　'))}<small>${Math.max(1, Math.round(f.size / 1024))} KB</small></button>`).join('');
          return;
        }
        if (act === 'get') {
          const name = b.dataset.name;
          if (!confirm(`要用雲端的「${name}」取代這台裝置現在的紀錄嗎？\n（成績、錯題、單字進度、聽到哪裡都會換成備份裡的${o.books ? '；備份裡的書會加回來，現有的書不會刪掉' : ''}）`)) return;
          msg('下載中…');
          const data = await download(cfg, name);
          if (data?.app !== 'english-practice') throw new Error('這不是英文練習的備份檔');
          await o.restore(data);
        }
      } catch (err) {
        msg(err.message || String(err), true);
      } finally {
        b.disabled = false;
      }
    };
  }
  return { test, list, upload, download, auto, mount };
}
