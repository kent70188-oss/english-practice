// 各考點的文法重點（內建，不需要網路）
export const GRAMMAR = {
  時態: {
    tip: '先找句子裡的時間線索，再決定時態。',
    points: [
      ['現在簡單式', '習慣、事實。線索：usually, always, every day。主詞第三人稱單數，動詞加 -s／-es。'],
      ['現在進行式', 'am/is/are + V-ing。線索：now, Look!, Listen!, right now。'],
      ['過去簡單式', '過去某時間完成的事。線索：yesterday, last week, ago, in 2010。'],
      ['過去進行式', 'was/were + V-ing。過去某一刻正在做的事；常搭配 when／while：When the phone rang, I was cooking.'],
      ['現在完成式', 'have/has + p.p.。從過去持續到現在或對現在有影響。線索：already, yet, ever, never, since, for, so far。'],
      ['過去完成式', 'had + p.p.。比另一個過去動作更早發生：The train had left when we arrived.'],
      ['未來式', 'will + V／be going to + V。線索：tomorrow, next week, soon。時間副詞子句（when, if, before）用現在式代替未來式。'],
    ],
  },
  被動語態: {
    tip: '主詞是「被」做動作的一方，就用被動。',
    points: [
      ['基本形', 'be 動詞 + p.p.：The bridge was built in 1990.'],
      ['各時態', '現在 is made／過去 was made／完成 has been made／進行 is being made／未來 will be made／助動詞 can be made。'],
      ['判斷', '動作者不重要或不知道時常用被動；動作者用 by 帶出。'],
    ],
  },
  動詞形式: {
    tip: '看前面是哪個動詞或介係詞，決定後面接 to V、V-ing 還是原形。',
    points: [
      ['接 to V', 'want, hope, decide, plan, need, would like, agree, promise, forget to V（忘了要做）。'],
      ['接 V-ing', 'enjoy, finish, mind, keep, practice, avoid, spend time, be busy；介係詞後面一律接 V-ing。'],
      ['原形動詞', '助動詞（can, will, should, must）後；使役動詞 make/let/have + 受詞 + 原形；感官動詞 see/hear + 受詞 + 原形或 V-ing。'],
      ['分詞', '主動、進行用 V-ing（a sleeping baby）；被動、完成用 p.p.（a broken window）。'],
      ['意思不同', 'stop to V 停下來去做／stop V-ing 停止做；remember to V 記得要做／remember V-ing 記得做過。'],
    ],
  },
  助動詞: {
    tip: '助動詞後面一律接原形動詞。',
    points: [
      ['常見意思', 'can 能夠／may 可能、可以／must 必須、一定是／should 應該／will 將會。'],
      ['疑問句與否定句', '一般動詞用 do／does／did 幫忙：Does she like it? He didn’t go.'],
      ['附加問句', '前肯定後否定，助動詞要對應：She can swim, can’t she?'],
    ],
  },
  比較級: {
    tip: '看到 than 用比較級，看到 the ... of／in 範圍用最高級。',
    points: [
      ['規則', '短字加 -er／-est（tall, taller, tallest）；長字用 more／most（more beautiful）。'],
      ['不規則', 'good/well → better → best；bad → worse → worst；many/much → more → most；little → less → least。'],
      ['原級比較', 'as + 原級 + as：She is as tall as her brother.'],
      ['加強', '比較級前可加 much, even, a lot, far；不能加 very。'],
    ],
  },
  詞性變化: {
    tip: '先看空格在句子中的位置，決定需要哪一種詞性。',
    points: [
      ['名詞', '冠詞、所有格、形容詞後面：a decision, her happiness。常見字尾 -tion, -ment, -ness, -ity。'],
      ['形容詞', '修飾名詞或放在 be 動詞、感官動詞（look, feel, sound）後：It sounds great。字尾 -ful, -ous, -ive, -able。'],
      ['副詞', '修飾動詞、形容詞或整句：She sings beautifully。多為形容詞加 -ly。'],
    ],
  },
  代名詞: {
    tip: '先找代名詞指的是前面哪個名詞，再看單複數與位置。',
    points: [
      ['主格／受格', '主詞位置用 I, he, they；動詞或介係詞後用 me, him, them。'],
      ['it 的用法', '指前面提到的事物或整件事；也可當虛主詞：It is fun to swim.'],
      ['one／the other／another', 'one 指同類中任一個；兩者中另一個 the other；三者以上的另一個 another；其餘全部 the others。'],
      ['反身代名詞', '主詞和受詞是同一人：He hurt himself。'],
    ],
  },
  關係詞: {
    tip: '看先行詞是人還是事物，以及關係詞在子句中當主詞、受詞還是所有格。',
    points: [
      ['人', 'who（主詞）、whom（受詞）、whose（所有格）。'],
      ['事物', 'which、that；所有格用 whose。逗號後面不能用 that。'],
      ['地點／時間／原因', 'where = in/at which；when = on/in which；why = for which。'],
      ['what', '= the thing(s) that，前面沒有先行詞：What he said is true。'],
    ],
  },
  連接詞: {
    tip: '判斷前後兩句的關係：相反、原因、條件還是時間。',
    points: [
      ['相反', 'but, although/though（不能和 but 同時用）, while, however（副詞）。'],
      ['原因結果', 'because, since, so；because 和 so 不能同時用。'],
      ['條件', 'if, unless（= if not）；條件句用現在式代替未來式。'],
      ['時間', 'when, while, before, after, until, as soon as。'],
    ],
  },
  介係詞: {
    tip: '介係詞多半是固定搭配，建議整組片語一起背。',
    points: [
      ['時間', 'at + 時刻（at 7:00）；on + 日期、星期（on Monday）；in + 月、年、季節（in May）。'],
      ['地點', 'at 小地點；in 大地點或空間內；on 表面上。'],
      ['常見搭配', 'be proud of, be good at, be interested in, be afraid of, depend on, look forward to + V-ing。'],
    ],
  },
  單字: {
    tip: '先把句子翻成中文，再找最符合句意的字；錯過的字請收進單字本。',
    points: [
      ['作法', '找出空格前後的關鍵字，判斷句子是正面還是負面的意思。'],
      ['複習', '到「單字本」查牛津字典的用法和例句，比只背中文意思更有效。'],
    ],
  },
  片語: {
    tip: '片語要整組背，同一個動詞搭配不同介係詞，意思會差很多。',
    points: [
      ['動詞片語', 'look after 照顧、look for 尋找、look up 查詢、give up 放棄、take off 脫下／起飛。'],
      ['be + 形容詞 + 介係詞', 'be famous for, be full of, be different from, be worried about。'],
    ],
  },
  閱讀理解: {
    tip: '先看題目再讀文章，帶著問題找答案。',
    points: [
      ['主旨題', '注意第一段和最後一段，以及重複出現的關鍵字。'],
      ['細節題', '回到文章找對應的句子，選項常常把原文換句話說。'],
      ['推論題', '答案不會直接寫在文章裡，但一定找得到依據；太絕對的選項（always, never）要小心。'],
      ['NOT／TRUE 題', '逐一刪去文章中有提到的選項。'],
    ],
  },
  其他: { tip: '回原卷看題目，搭配網路詳解或影片複習。', points: [] },
};
