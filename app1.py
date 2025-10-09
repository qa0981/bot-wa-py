from flask import Flask, request, jsonify
import requests

app = Flask(__name__)

# ===== Konfigurasi =====
ACCESS_TOKEN = "EAALyY1kIk8cBPgXDivo2c5tG2eV0eg20VJEezsduozXcX2gOtooo8yxRWZC6Mr3SCZAy1INMWDgFjline9OdQPTLxQvh6EH715SqZCRM2ZAbX6OKvUPjSIgZCyM3viJeTjaJJFFFdP8dUK8VuxDKOXP39eXNsxoeg601WiQkfa1fgxQHTAZCwV4hRhcEZAxYegz5peTjyTeZCxgHbYP6WYwA7vTNsa691Uju3RGVPkK9"
PHONE_NUMBER_ID = "750140354858208"      
VERIFY_TOKEN = "chatbotasri"           


@app.route("/webhook", methods=["GET", "POST"])
def webhook():
    if request.method == "GET":
        # --- Verifikasi saat setup webhook ---
        mode = request.args.get("hub.mode")
        token = request.args.get("hub.verify_token")
        challenge = request.args.get("hub.challenge")

        print("DEBUG GET =>", mode, token, challenge)

        if mode == "subscribe" and token == VERIFY_TOKEN:
            return challenge, 200
        return "Forbidden", 403

    elif request.method == "POST":
        # --- Terima pesan dari WhatsApp ---
        data = request.get_json()
        print("DEBUG POST =>", data)

        if data and "entry" in data:
            try:
                message = data["entry"][0]["changes"][0]["value"]["messages"][0]
                sender = message["from"]  # nomor pasien
                text = message.get("text", {}).get("body", "").lower()

                # Balasan otomatis
                if "jadwal" in text:
                    reply = "🩺 Jadwal Dokter:\nSenin - Poli Umum\nSelasa - Poli Gigi\nRabu - Poli Anak"
                elif "alamat" in text:
                    reply = "🏥 Alamat RS Sehat: Jl. Kesehatan No.10, Jakarta."
                elif "kontak" in text:
                    reply = "☎️ Call Center: 021-123456\n📧 Email: info@rssehat.com"
                else:
                    reply = (
                        "Halo, selamat datang di RS Sehat.\n\n"
                        "Ketik:\n"
                        "- 'Jadwal' untuk jadwal dokter\n"
                        "- 'Alamat' untuk lokasi RS\n"
                        "- 'Kontak' untuk nomor telepon"
                    )

                send_message(sender, reply)

            except Exception as e:
                print("Error saat proses pesan:", e)

        return jsonify(status="ok"), 200


# ===== Fungsi Kirim Balasan =====
def send_message(to, text):
    url = f"https://graph.facebook.com/v20.0/{PHONE_NUMBER_ID}/messages"
    headers = {
        "Authorization": f"Bearer {ACCESS_TOKEN}",
        "Content-Type": "application/json"
    }
    payload = {
        "messaging_product": "whatsapp",
        "to": to,
        "text": {"body": text}
    }
    response = requests.post(url, headers=headers, json=payload)
    print("DEBUG SEND =>", response.status_code, response.text)


if __name__ == "__main__":
    app.run(port=5000, debug=True)