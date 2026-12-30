"""選用：使用 Claude API 產生逐題講解（直接把試題 PDF 交給模型閱讀，圖片題也能講解）"""
import base64
import json
import re

API_URL = "https://api.anthropic.com/v1/messages"
MODELS = [
    {"id": "claude-sonnet-5-5", "name": "Claude Sonnet 5.5（推薦）"},
    {"id": "claude-haiku-5-5", "name": "Claude Haiku 5.5（最快、最便宜）"},
    {"id": "claude-opus-5-5", "name": "Claude Opus 5.5（最詳細）"},
]


def call_claude(http, api_key, model, content, max_tokens=8000):
    r = http(API_URL, method="POST", timeout=300, json={"model": model, "max_tokens": max_tokens, "messages": [{"role": "user", "content": content}]},
             headers={"content-type": "application/json", "x-api-key": api_key, "anthropic-version": "2023-06-01"})
    try:
        data = json.loads(r.text)
    except ValueError:
        raise RuntimeError(f"AI 服務回應格式錯誤（HTTP {r.status}）")
    if not r.ok:
        if r.status == 401:
            raise RuntimeError("API 金鑰無效，請到「設定」重新輸入。")
        raise RuntimeError(f"AI 服務錯誤（HTTP {r.status}）：{(data.get('error') or {}).get('message', '')}")
    return "".join(c.get("text", "") for c in data.get("content", []) if c.get("type") == "text")


def extract_json(text):
    m = re.search(r"```(?:json)?\s*([\s\S]*?)```", text)
    body = m.group(1) if m else text
    start = min([i for i in (body.find("["), body.find("{")) if i >= 0], default=-1)
    if start < 0:
        raise RuntimeError("AI 沒有回傳可解析的內容")
    close = "]" if body[start] == "[" else "}"
    return json.loads(body[start: body.rfind(close) + 1])


def pdf_block(pdf_bytes):
    return {"type": "document", "source": {"type": "base64", "media_type": "application/pdf", "data": base64.b64encode(pdf_bytes).decode()}}


def explain(http, api_key, model, title, pdf_bytes, questions, progress=None):
    results = {}
    for i in range(0, len(questions), 12):
        chunk = questions[i:i + 12]
        progress and progress(f"AI 講解中：第 {chunk[0]['q']}～{chunk[-1]['q']} 題")
        lst = "\n".join(f"第 {x['q']} 題（正確答案：{x['answer']}）" for x in chunk)
        prompt = f"""你是台灣經驗豐富的國高中英文老師。附件是「{title}」的官方試題（若附件已標出答案，請忽略並以下列答案為準）。
請針對以下題目，用繁體中文為學生講解：
{lst}

每題講解請包含：
1. 題目／相關句子的中文翻譯（題組只翻譯與該題相關的句子）
2. 為什麼正確答案是對的（考點：單字、片語、文法或閱讀推論）
3. 其他選項為什麼不對（簡短）
4. 值得記下的重點單字或句型（附中文）

只輸出 JSON 陣列，不要有其他文字，格式：
[{{"q": 題號數字, "explanation": "講解內容（可用 \\n 換行）"}}]"""
        text = call_claude(http, api_key, model, [pdf_block(pdf_bytes), {"type": "text", "text": prompt}], max_tokens=12000)
        for it in extract_json(text):
            if isinstance(it, dict) and it.get("q") is not None:
                results[str(it["q"])] = str(it.get("explanation", ""))
    return results


def extract_answer_key(http, api_key, model, answer_bytes, exam):
    hint = "這是國中教育會考各科選擇題答案表，請只取「英語－閱讀」那一欄。" if exam == "cap" else "這是英文考科的選擇題答案。"
    text = call_claude(http, api_key, model, [pdf_block(answer_bytes), {"type": "text", "text": hint + '只輸出 JSON 物件，鍵為題號，值為答案字母，例如 {"1":"A","2":"C"}。'}], max_tokens=4000)
    out = {}
    for k, v in extract_json(text).items():
        a = re.sub(r"[^A-L]", "", str(v).upper())
        if str(k).isdigit() and a:
            out[str(int(k))] = a
    return out


def test_key(http, api_key, model):
    call_claude(http, api_key, model, [{"type": "text", "text": "回覆 OK"}], max_tokens=20)
    return True
