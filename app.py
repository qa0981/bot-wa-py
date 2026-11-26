
from flask import Flask, request, jsonify
import requests
import os

app = Flask(__name__)

# ==========================================
# KONFIGURASI
# ==========================================

ACCESS_TOKEN = os.getenv("WA_ACCESS_TOKEN")
PHONE_NUMBER_ID = os.getenv(
    "WA_PHONE_NUMBER_ID",
    "750140354858208"
)
VERIFY_TOKEN = os.getenv(
    "WA_VERIFY_TOKEN",
    "chatbotasri"
)
API_VERSION = os.getenv("WA_API_VERSION", "v27.0")

GRAPH_API_URL = (
    f"https://graph.facebook.com/{API_VERSION}/"
    f"{PHONE_NUMBER_ID}/messages"
)

LARAVEL_URL = "http://127.0.0.1:8000"

LARAVEL_CHAT_API = f"{LARAVEL_URL}/api/chat"
LARAVEL_JADWAL_API = f"{LARAVEL_URL}/api/jadwal"
LARAVEL_LAYANAN_API = f"{LARAVEL_URL}/api/layanan"


# ==========================================
# KIRIM PESAN WHATSAPP
# ==========================================

def kirim_pesan(wa_id, text):
    if not ACCESS_TOKEN:
        raise RuntimeError("WA_ACCESS_TOKEN belum diatur")

    headers = {
        "Authorization": f"Bearer {ACCESS_TOKEN}",
        "Content-Type": "application/json"
    }

    payload = {
        "messaging_product": "whatsapp",
        "recipient_type": "individual",
        "to": wa_id,
        "type": "text",
        "text": {
            "preview_url": False,
            "body": text
        }
    }

    response = requests.post(
        GRAPH_API_URL,
        headers=headers,
        json=payload,
        timeout=20
    )

    print("WHATSAPP RESPONSE:", response.status_code, response.text)

    response.raise_for_status()

    return response.json()


# ==========================================
# SIMPAN PESAN KE LARAVEL
# ==========================================

def simpan_chat(wa_id, message):
    payload = {
        "wa_id": wa_id,
        "sender": "Pasien",
        "message": message,
        "direction": "in"
    }

    response = requests.post(
        LARAVEL_CHAT_API,
        json=payload,
        timeout=15
    )

    print("LARAVEL CHAT:", response.status_code, response.text)

    response.raise_for_status()

    return response.json()


# ==========================================
# AMBIL DATA DARI LARAVEL
# ==========================================

def ambil_data(url):
    response = requests.get(url, timeout=15)
    response.raise_for_status()

    data = response.json()

    # Mendukung format JSON array maupun data yang
    # dibungkus dalam properti data.
    if isinstance(data, dict):
        data = data.get("data", [])

    if not isinstance(data, list):
        return []

    return data


# ==========================================
# MENU UTAMA
# ==========================================

def tampilkan_menu(wa_id):
    menu = (
        "👋 Selamat datang di\n"
        "*RS PKU Muhammadiyah Sukoharjo*\n\n"
        "Silakan pilih layanan berikut:\n\n"
        "1️⃣ Informasi Jadwal Dokter 🩺\n"
        "2️⃣ Informasi Layanan Rumah Sakit 🏥\n"
        "3️⃣ Hubungi Petugas 👩‍⚕️\n\n"
        "Ketik angka sesuai pilihan Anda."
    )

    kirim_pesan(wa_id, menu)


# ==========================================
# PROSES PILIHAN MENU
# ==========================================

def proses_pesan(wa_id, pesan_asli):

    pesan = pesan_asli.strip().lower()

    # MENU UTAMA
    if pesan in ["menu", "hi", "halo", "hai", "hello"]:
        tampilkan_menu(wa_id)
        return

    # PILIHAN 1: JADWAL DOKTER
    elif pesan == "1":

        try:
            jadwal = ambil_data(LARAVEL_JADWAL_API)

            teks = "🩺 *INFORMASI JADWAL DOKTER*\n\n"

            if not jadwal:
                teks += "Maaf, data jadwal dokter belum tersedia."
            else:
                for j in jadwal:
                    nama = j.get("nama_dokter", "-")
                    hari = j.get("hari", "-")

                    teks += f"👨‍⚕️ {nama}\n"
                    teks += f"📅 Hari: {hari}\n\n"

            kirim_pesan(wa_id, teks)

        except Exception as e:
            print("ERROR JADWAL:", e)
            kirim_pesan(
                wa_id,
                "Maaf, jadwal dokter belum dapat dimuat. Silakan coba kembali."
            )

        return

    # PILIHAN 2: LAYANAN RUMAH SAKIT
    elif pesan == "2":

        try:
            layanan = ambil_data(LARAVEL_LAYANAN_API)

            teks = "🏥 *INFORMASI LAYANAN RUMAH SAKIT*\n\n"

            if not layanan:
                teks += "Maaf, data layanan belum tersedia."
            else:
                for l in layanan:
                    nama = l.get("nama", "-")
                    teks += f"• {nama}\n"

            kirim_pesan(wa_id, teks)

        except Exception as e:
            print("ERROR LAYANAN:", e)
            kirim_pesan(
                wa_id,
                "Maaf, informasi layanan belum dapat dimuat."
            )

        return

    # PILIHAN 3: HUBUNGI PETUGAS
    elif pesan == "3":

        kirim_pesan(
            wa_id,
            "👩‍⚕️ Silakan ketik pesan atau pertanyaan Anda.\n"
            "Pesan akan kami teruskan kepada petugas RS."
        )

        simpan_chat(
            wa_id,
            "Pasien meminta untuk menghubungi petugas."
        )

        return

    # PESAN LAIN: SIMPAN KE LARAVEL
    else:

        simpan_chat(wa_id, pesan_asli)

        kirim_pesan(
            wa_id,
            "Terima kasih. Pesan Anda sudah kami terima.\n"
            "Petugas kami akan menindaklanjuti pesan tersebut.\n\n"
            "Ketik *menu* untuk melihat pilihan layanan."
        )


# ==========================================
# WEBHOOK VERIFICATION META (GET)
# ==========================================

@app.route("/webhook", methods=["GET"])
def verify_webhook():

    mode = request.args.get("hub.mode")
    token = request.args.get("hub.verify_token")
    challenge = request.args.get("hub.challenge")

    if mode == "subscribe" and token == VERIFY_TOKEN:
        print("WEBHOOK BERHASIL DIVERIFIKASI")
        return challenge, 200

    print("WEBHOOK VERIFICATION GAGAL")

    return "Verification failed", 403


# ==========================================
# WEBHOOK PESAN MASUK META (POST)
# ==========================================

@app.route("/webhook", methods=["POST"])
def webhook():

    data = request.get_json(silent=True)

    print("WEBHOOK DATA:", data)

    if not data:
        return jsonify({"success": False}), 400

    try:
        for entry in data.get("entry", []):

            for change in entry.get("changes", []):

                value = change.get("value", {})

                # Abaikan notifikasi status terkirim,
                # diterima, dibaca, atau gagal.
                messages = value.get("messages", [])

                if not messages:
                    continue

                for msg in messages:

                    wa_id = msg.get("from")

                    # Saat ini hanya memproses pesan teks.
                    if msg.get("type") != "text":
                        if wa_id:
                            kirim_pesan(
                                wa_id,
                                "Saat ini kami hanya dapat menerima pesan teks. "
                                "Silakan ketik pertanyaan Anda."
                            )
                        continue

                    pesan = msg.get("text", {}).get("body", "")

                    if not wa_id or not pesan.strip():
                        continue

                    print(f"PESAN MASUK DARI {wa_id}: {pesan}")

                    try:
                        proses_pesan(wa_id, pesan)

                    except Exception as e:
                        print("ERROR PROSES PESAN:", e)

    except Exception as e:
        print("ERROR WEBHOOK:", e)
        return jsonify({"success": False}), 500

    return jsonify({"success": True}), 200


# ==========================================
# ENDPOINT LARAVEL -> FLASK -> WHATSAPP
# ==========================================

@app.route("/send", methods=["POST"])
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


# ==========================================
# JALANKAN FLASK
# ==========================================

if __name__ == "__main__":

    print("===================================")
    print("CHATBOT WHATSAPP RS PKU SUKOHARJO")
    print("Flask berjalan pada port 5000")
    print("===================================")

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=True
    )