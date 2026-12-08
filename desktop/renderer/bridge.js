// 連接 Python 後端（pywebview）。測試時若已提供 window.api 則直接使用。
const b64ToBytes = (s) => {
  if (!s) return null;
  const bin = atob(s);
  const out = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) out[i] = bin.charCodeAt(i);
  return out;
};

function makeApi(py) {
  return {
    getAppInfo: () => py.get_app_info(),
    getCatalog: () => py.get_catalog(),
    refreshCatalog: () => py.refresh_catalog(),
    loadPaper: async (id) => {
      const d = await py.load_paper(id);
      return { ...d, paper: b64ToBytes(d.paper), answer: b64ToBytes(d.answer) };
    },
    loadSchoolExplain: async (id) => b64ToBytes(await py.load_school_explain(id)),
    importPaper: (opts) => py.import_paper(opts),
    deletePaper: (id) => py.delete_paper(id),
    getSettings: () => py.get_settings(),
    setSettings: (s) => py.set_settings(s),
    testAi: (s) => py.test_ai(s),
    explain: (id, questions) => py.explain(id, questions),
    aiAnswerKey: (id) => py.ai_answer_key(id),
    findWebExplanations: (id, refresh = false) => py.find_web_explanations(id, refresh),
    findYoutube: (id, refresh = false) => py.find_youtube(id, refresh),
    getWrongbook: () => py.get_wrongbook(),
    addWrong: (items) => py.add_wrong(items),
    updateWrong: (key, patch) => py.update_wrong(key, patch),
    deleteWrong: (key) => py.delete_wrong(key),
    getVocabState: () => py.get_vocab_state(),
    getV7k: () => py.get_v7k(),
    saveV7k: (d) => py.save_v7k(d),
    setVocabState: (word, patch) => py.set_vocab_state(word, patch),
    lookupWord: (word, refresh = false) => py.lookup_word(word, refresh),
    getAllProgress: () => py.get_all_progress(),
    translateText: (t) => py.translate_text(t),
    grammarCheck: (t, lang) => py.grammar_check(t, lang || 'en-US'),
    translateMany: (ts) => py.translate_many(ts),
    lookupOffline: (w) => py.lookup_offline(w),
    offlineGloss: (ws) => py.offline_gloss(ws),
    searchPhrases: (q) => py.search_phrases(q),
    getCorpus: () => py.get_corpus(),
    getPodcast: (url, refresh = false) => py.get_podcast(url, refresh),
    podcastAudio: (url) => py.podcast_audio(url),
    findEssays: (pid, refresh = false) => py.find_essays(pid, refresh),
    paperZh: (pid, units) => py.paper_zh(pid, units),
    saveTranscript: (audio, lines, link = '') => py.save_transcript(audio, lines, link),
    extendTranscript: (audio, pre, post) => py.extend_transcript(audio, pre, post),
    getListenScript: (pid) => py.get_listen_script(pid),
    kvGet: (n) => py.kv_get(n),
    kvSet: (n, v) => py.kv_set(n, v),
    exportBackup: () => py.export_backup(),
    backupData: () => py.backup_data(),
    importBackupData: (d) => py.import_backup_data(d),
    importBackup: () => py.import_backup(),
    podcastCacheInfo: (audios) => py.podcast_cache_info(audios),
    asrStatus: () => py.asr_status(),
    asrPrepare: () => py.asr_prepare(),
    asrBegin: (rate) => py.asr_begin(rate),
    asrFeed: (sid, b64) => py.asr_feed(sid, b64),
    asrEnd: (sid) => py.asr_end(sid),
    podcastFeeds: () => py.podcast_feeds(),
    getTranscript: (url, refresh = false, ep = null) => py.get_transcript(url, refresh, ep),
    addPodcastFeed: (url, name = '') => py.add_podcast_feed(url, name),
    saveCorpusPaper: (id, d) => py.save_corpus_paper(id, d),
    searchWords: (q) => py.search_words(q),
    addCustomWord: (w) => py.add_custom_word(w),
    getHistory: () => py.get_history(),
    deleteHistory: (date) => py.delete_history(date),
    clearHistory: () => py.clear_history(),
    clearWrongbook: () => py.clear_wrongbook(),
    clearProgress: (id = null) => py.clear_progress(id),
    clearCache: () => py.clear_cache(),
    addHistory: (rec) => py.add_history(rec),
    getProgress: (id) => py.get_progress(id),
    saveProgress: (id, state) => py.save_progress(id, state),
    openExternal: (url) => py.open_external(url),
    setFullscreen: (on) => py.set_fullscreen(!!on),
    onProgress: (cb) => (window.__progress = cb),
  };
}

export const ready = new Promise((resolve) => {
  if (window.api) return resolve(window.api);
  const done = () => resolve((window.api = makeApi(window.pywebview.api)));
  if (window.pywebview?.api) done();
  else window.addEventListener('pywebviewready', done, { once: true });
});
