import anthropic
import base64
import json
import re
from pathlib import Path

client = anthropic.Anthropic()

SYSTEM_PROMPT = """あなたは名刺OCRの専門家です。
名刺の画像から情報を正確に抽出し、必ずJSONフォーマットで返してください。
抽出する項目：name（氏名）, company（会社名）, title（役職）, email（メールアドレス）,
phone（電話番号）, address（住所）, website（ウェブサイト）, raw_text（名刺全体のテキスト）。
情報が見つからない場合は空文字列 "" を使用してください。
必ず有効なJSONのみを返してください。"""

EXTRACT_PROMPT = """この名刺画像から情報を抽出して、以下のJSONフォーマットで返してください：

{
  "name": "氏名",
  "company": "会社名・組織名",
  "title": "役職・肩書き",
  "email": "メールアドレス",
  "phone": "電話番号（複数ある場合は最初のもの）",
  "address": "住所",
  "website": "ウェブサイトURL",
  "raw_text": "名刺に書かれた全テキスト（改行は\\nで区切る）"
}

JSONのみを返してください。マークダウンのコードブロックは不要です。"""


def extract_card_info(image_path: str) -> dict:
    """画像ファイルから名刺情報をClaude Vision APIで抽出する"""
    path = Path(image_path)
    suffix = path.suffix.lower()
    media_type_map = {
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".png": "image/png",
        ".gif": "image/gif",
        ".webp": "image/webp",
    }
    media_type = media_type_map.get(suffix, "image/jpeg")

    with open(image_path, "rb") as f:
        image_data = base64.standard_b64encode(f.read()).decode("utf-8")

    with client.messages.stream(
        model="claude-opus-4-6",
        max_tokens=1024,
        system=SYSTEM_PROMPT,
        messages=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "image",
                        "source": {
                            "type": "base64",
                            "media_type": media_type,
                            "data": image_data,
                        },
                    },
                    {"type": "text", "text": EXTRACT_PROMPT},
                ],
            }
        ],
    ) as stream:
        response_text = stream.get_final_message().content[0].text

    return _parse_json_response(response_text)


def _parse_json_response(text: str) -> dict:
    """LLMのレスポンスからJSONを抽出・パースする"""
    text = text.strip()

    # コードブロックを除去
    text = re.sub(r"```(?:json)?\s*", "", text)
    text = re.sub(r"```\s*$", "", text).strip()

    try:
        return json.loads(text)
    except json.JSONDecodeError:
        # JSON部分を正規表現で探す
        match = re.search(r"\{.*\}", text, re.DOTALL)
        if match:
            try:
                return json.loads(match.group())
            except json.JSONDecodeError:
                pass

    # パース失敗時はデフォルト値を返す
    return {
        "name": "",
        "company": "",
        "title": "",
        "email": "",
        "phone": "",
        "address": "",
        "website": "",
        "raw_text": text,
    }
