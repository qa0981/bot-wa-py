from flask import Flask, request, jsonify
import requests

app = Flask(__name__)

# WhatsApp API Access Token dan nomor
ACCESS_TOKEN = "EAALyY1kIk8cBPgXDivo2c5tG2eV0eg20VJEezsduozXcX2gOtooo8yxRWZC6Mr3SCZAy1INMWDgFjline9OdQPTLxQvh6EH715SqZCRM2ZAbX6OKvUPjSIgZCyM3viJeTjaJJFFFdP8dUK8VuxDKOXP39eXNsxoeg601WiQkfa1fgxQHTAZCwV4hRhcEZAxYegz5peTjyTeZCxgHbYP6WYwA7vTNsa691Uju3RGVPkK9"
PHONE_NUMBER_ID = "750140354858208"

# API Laravel lokal (tanpa CSRF)
LARAVEL_API_URL = "http://127.0.0.1:8000/api/chat"

def kirim_pesan(wa_id, text):
    """Kirim pesan ke WhatsApp user"""
    url = f"https://graph.facebook.com/v20.0/{PHONE_NUMBER_ID}/messages"
    headers = {
        "Authorization": f"Bearer {ACCESS_TOKEN}",
        "Content-Type": "application/json"
    }
    data = {
        "messaging_product": "whatsapp",
        "to": wa_id,
        "text": {"body": text}
    }
    requests.post(url, headers=headers, json=data)

@app.route("/webhook", methods=["POST"])
def webhook():
    """Menerima pesan WhatsApp dari Meta Webhook"""
    data = request.get_json()
    print("DEBUG POST =>", data)

    try:
        value = data["entry"][0]["changes"][0]["value"]

        # jika ada pesan masuk
        if "messages" in value:
            msg = value["messages"][0]
            wa_id = msg["from"]
            pesan = msg["text"]["body"].strip().lower()

            # Logika balasan otomatis
            if pesan in ["menu", "hi", "halo"]:
                menu = (
                    "👋 Selamat datang di *RS PKU Muhammadiyah Sukoharjo*\n\n"
                    "Silakan pilih layanan berikut:\n"
                    "1️⃣ Informasi Jadwal Dokter 🩺\n"
                    "2️⃣ Layanan Rumah Sakit 🏥\n"
                    "3️⃣ Hubungi Petugas 👩‍⚕️"
                )
                kirim_pesan(wa_id, menu)

            elif pesan == "1":
                res = requests.get("http://127.0.0.1:8000/api/jadwal")
                teks = "🩺 Jadwal Dokter:\n"
                if res.status_code == 200:
                    for j in res.json():
                        teks += f"- {j['nama_dokter']} ({j['hari']})\n"
                else:
                    teks += "⚠️ Gagal memuat jadwal dokter."
                kirim_pesan(wa_id, teks)

            elif pesan == "2":
                res = requests.get("http://127.0.0.1:8000/api/layanan")
                teks = "🏥 Layanan RS:\n"
                if res.status_code == 200:
                    for l in res.json():
                        teks += f"- {l['nama']}\n"
                else:
                    teks += "⚠️ Layanan tidak tersedia."
                kirim_pesan(wa_id, teks)

            elif pesan == "3":
                kirim_pesan(wa_id, "👩‍⚕️ Silakan ketik pesan Anda untuk petugas kami.")
                requests.post(LARAVEL_API_URL, json={
                    "wa_id": wa_id,
                    "sender": "Pasien",
                    "message": "Mulai chat dengan petugas",
                    "direction": "in"
                })

            else:
                # Kirim chat ke Laravel untuk disimpan
                response = requests.post(LARAVEL_API_URL, json={
                    "wa_id": wa_id,
                    "sender": "Pasien",
                    "message": pesan,
                    "direction": "in"
                })
                print("✅ KIRIM KE LARAVEL =>", response.status_code, response.text)

    except Exception as e:
        print("Error:", e)

    return jsonify(success=True)

@app.route("/send", methods=["POST"])
def send_message():
    data = request.get_json()
    print("📨 DATA MASUK DARI LARAVEL:", data)  # Tambahkan untuk debug

    wa_id = data.get("wa_id")
    message = data.get("message")

    if not wa_id or not message:
        print("⚠️ wa_id atau message kosong!")
        return jsonify({"error": "wa_id dan message wajib diisi"}), 400

    try:
        kirim_pesan(wa_id, message)
        print(f"✅ Pesan terkirim ke {wa_id}: {message}")
        return jsonify({"status": "sent", "wa_id": wa_id, "message": message})
    except Exception as e:
        print("❌ Gagal kirim pesan:", e)
        return jsonify({"status": "error", "message": str(e)}), 500

if __name__ == "__main__":
    app.run(port=5000, debug=True)