// 同一類的頁面共用一個選單項目，在標題列切換（這樣手機下方選單一次就放得下，不用左右滑）
const GROUPS = {
  library: [['library', '試卷'], ['wrong', '錯題'], ['history', '成績']],
  space: [['space', '背單字'], ['words', '單字本'], ['dict', '字典']],
};
// 頁面 → 選單上的哪一項
export const TAB_IN = Object.fromEntries(Object.entries(GROUPS).flatMap(([g, tabs]) => tabs.map(([t]) => [t, g])));
// cur：現在這一頁；counts：要顯示的數字，例如 { wrong: 7 }
export function titleTabs(cur, counts = {}) {
  return `<div class="ttl-tabs" role="tablist" data-ttl="${TAB_IN[cur]}">${GROUPS[TAB_IN[cur]].map(([t, name]) =>
    `<button role="tab" data-gotab="${t}" aria-selected="${t === cur}">${name}${counts[t] ? `<span class="count">${counts[t]}</span>` : ''}</button>`).join('')}</div>`;
}
