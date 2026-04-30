from flask import Flask, request, send_file, jsonify, render_template, redirect
import os, json, shutil
from datetime import datetime

app = Flask(__name__)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_DIR = os.path.join(BASE_DIR, "uploads")
STATIC_DIR = os.path.join(BASE_DIR, "static")
CONFIG_FILE = os.path.join(BASE_DIR, "config.json")

os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(STATIC_DIR, exist_ok=True)

def load_config():
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE) as f:
            return json.load(f)
    return {}

def save_config(data):
    with open(CONFIG_FILE, "w") as f:
        json.dump(data, f, indent=2)

@app.route("/")
def index():
    config = load_config()
    return render_template("index.html", config=config)

@app.route("/upload", methods=["POST"])
def upload():
    if "pdf" not in request.files:
        return jsonify({"error": "لا يوجد ملف"}), 400
    
    file = request.files["pdf"]
    slot_id = request.form.get("slot_id", "slot_1")
    
    if not file.filename.endswith(".pdf"):
        return jsonify({"error": "يجب أن يكون الملف PDF"}), 400

    filename = f"{slot_id}.pdf"
    filepath = os.path.join(UPLOAD_DIR, filename)
    file.save(filepath)

    config = load_config()
    if slot_id not in config:
        config[slot_id] = {}
    config[slot_id]["filename"] = file.filename
    config[slot_id]["updated"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    save_config(config)

    return jsonify({"success": True, "slot_id": slot_id, "filename": file.filename})

@app.route("/pdf/<slot_id>")
def serve_pdf(slot_id):
    filepath = os.path.join(UPLOAD_DIR, f"{slot_id}.pdf")
    if not os.path.exists(filepath):
        return "لا يوجد ملف PDF لهذا الباركود بعد", 404
    return send_file(filepath, mimetype="application/pdf")

@app.route("/qr/<slot_id>.png")
def serve_qr(slot_id):
    qr_path = os.path.join(STATIC_DIR, f"{slot_id}_qr.png")
    if not os.path.exists(qr_path):
        return "QR not found", 404
    return send_file(qr_path, mimetype="image/png")

@app.route("/generate_qr", methods=["POST"])
def generate_qr():
    import qrcode
    from PIL import Image
    
    data = request.json
    slot_id = data.get("slot_id", "slot_1")
    host = data.get("host", "localhost")
    port = data.get("port", 5000)
    
    url = f"http://{host}:{port}/pdf/{slot_id}"
    
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_H,
        box_size=12,
        border=3,
    )
    qr.add_data(url)
    qr.make(fit=True)
    
    img = qr.make_image(fill_color="#1a1a2e", back_color="white")
    
    qr_path = os.path.join(STATIC_DIR, f"{slot_id}_qr.png")
    img.save(qr_path)
    
    config = load_config()
    if slot_id not in config:
        config[slot_id] = {}
    config[slot_id]["qr_url"] = url
    config[slot_id]["qr_generated"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    save_config(config)
    
    return jsonify({"success": True, "url": url, "qr_path": f"/qr/{slot_id}.png"})

@app.route("/slots")
def get_slots():
    config = load_config()
    slots = []
    for slot_id, info in config.items():
        has_pdf = os.path.exists(os.path.join(UPLOAD_DIR, f"{slot_id}.pdf"))
        has_qr = os.path.exists(os.path.join(STATIC_DIR, f"{slot_id}_qr.png"))
        slots.append({
            "id": slot_id,
            "filename": info.get("filename", "—"),
            "updated": info.get("updated", "—"),
            "qr_url": info.get("qr_url", ""),
            "has_pdf": has_pdf,
            "has_qr": has_qr,
        })
    return jsonify(slots)

@app.route("/delete/<slot_id>", methods=["DELETE"])
def delete_slot(slot_id):
    config = load_config()
    pdf_path = os.path.join(UPLOAD_DIR, f"{slot_id}.pdf")
    qr_path = os.path.join(STATIC_DIR, f"{slot_id}_qr.png")
    if os.path.exists(pdf_path): os.remove(pdf_path)
    if os.path.exists(qr_path): os.remove(qr_path)
    if slot_id in config: del config[slot_id]
    save_config(config)
    return jsonify({"success": True})

if __name__ == "__main__":
    print("\n✅ QR-PDF System يعمل على: http://localhost:5000\n")
    app.run(debug=False, host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
