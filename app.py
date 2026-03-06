import csv
import io
import os
from pathlib import Path

from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS

import database as db
from ocr import extract_card_info

app = Flask(__name__, static_folder="static", template_folder="templates")
CORS(app)

UPLOAD_DIR = Path(__file__).parent / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".gif", ".webp"}


def allowed_file(filename: str) -> bool:
    return Path(filename).suffix.lower() in ALLOWED_EXTENSIONS


# ---- 静的ファイル ----

@app.route("/")
def index():
    return send_from_directory("templates", "index.html")


# ---- 名刺 API ----

@app.route("/api/cards", methods=["GET"])
def list_cards():
    search = request.args.get("search", "")
    cards = db.get_all_cards(search)
    return jsonify(cards)


@app.route("/api/cards/<int:card_id>", methods=["GET"])
def get_card(card_id: int):
    card = db.get_card(card_id)
    if not card:
        return jsonify({"error": "見つかりません"}), 404
    return jsonify(card)


@app.route("/api/cards", methods=["POST"])
def upload_card():
    if "image" not in request.files:
        return jsonify({"error": "画像ファイルが必要です"}), 400

    file = request.files["image"]
    if not file.filename or not allowed_file(file.filename):
        return jsonify({"error": "対応していないファイル形式です（jpg/png/gif/webp）"}), 400

    suffix = Path(file.filename).suffix.lower()
    # 連番ファイル名で保存
    existing = list(UPLOAD_DIR.glob("card_*"))
    new_index = len(existing) + 1
    save_path = UPLOAD_DIR / f"card_{new_index:04d}{suffix}"
    file.save(save_path)

    try:
        extracted = extract_card_info(str(save_path))
    except Exception as e:
        save_path.unlink(missing_ok=True)
        return jsonify({"error": f"OCR処理に失敗しました: {e}"}), 500

    extracted["image_path"] = str(save_path)
    card_id = db.insert_card(extracted)
    card = db.get_card(card_id)
    return jsonify(card), 201


@app.route("/api/cards/<int:card_id>", methods=["PUT"])
def update_card(card_id: int):
    data = request.get_json()
    if not data:
        return jsonify({"error": "JSONデータが必要です"}), 400
    db.update_card(card_id, data)
    card = db.get_card(card_id)
    return jsonify(card)


@app.route("/api/cards/<int:card_id>", methods=["DELETE"])
def delete_card(card_id: int):
    card = db.get_card(card_id)
    if not card:
        return jsonify({"error": "見つかりません"}), 404
    if card.get("image_path"):
        Path(card["image_path"]).unlink(missing_ok=True)
    db.delete_card(card_id)
    return jsonify({"message": "削除しました"})


@app.route("/api/cards/export/csv", methods=["GET"])
def export_csv():
    cards = db.get_all_cards()
    output = io.StringIO()
    writer = csv.DictWriter(
        output,
        fieldnames=["id", "name", "company", "title", "email", "phone", "address", "website", "created_at"],
        extrasaction="ignore",
    )
    writer.writeheader()
    writer.writerows(cards)
    csv_data = output.getvalue()

    from flask import Response
    return Response(
        "\ufeff" + csv_data,  # BOM付きUTF-8（Excelで文字化け防止）
        mimetype="text/csv; charset=utf-8-sig",
        headers={"Content-Disposition": "attachment; filename=business_cards.csv"},
    )


if __name__ == "__main__":
    db.init_db()
    app.run(debug=True, host="0.0.0.0", port=5000)
