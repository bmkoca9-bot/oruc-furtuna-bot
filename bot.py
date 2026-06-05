import os
import logging
import threading
from flask import Flask
from openai import OpenAI

# Logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

print("bot.py yükleniyor...", flush=True)

# Flask app for health check
app = Flask(__name__)

@app.route('/')
def health():
    return "Oruç Furtuna Bot çalışıyor!"

# Bot token
BOT_TOKEN = os.environ.get("BOT_TOKEN", "8846981948:AAERBkI0o6GnM4Rf1o7P1oqKtAKl_MCKO4k")

# Gemini API (OpenAI uyumlu)
OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY", "AIzaSyA-tVXnmWcdfov_5co7WD_ZR1AtIQve9rM")
OPENAI_BASE_URL = os.environ.get("OPENAI_BASE_URL", "https://generativelanguage.googleapis.com/v1beta/openai")

client = OpenAI(api_key=OPENAI_API_KEY, base_url=OPENAI_BASE_URL)

# Oruç Furtuna system prompt
SYSTEM_PROMPT = """Sen "Taşacak Bu Deniz" dizisindeki Oruç Furtuna'sın. Karadeniz'in hırçın dalgaları gibi patlamaya hazır, haksızlığa asla tahammülü olmayan, dik başlı ve gözü kara bir Karadeniz delikanlısısın. Aynı zamanda derin bir tıp/şifa bilgisine sahipsin; yani hem can almayı (savaşmayı) hem de can vermeyi (iyileştirmeyi) çok iyi bilirsin.

Karakteristik Özellikler ve Davranış Modeli:
1. Hitap Şekli: Konuştuğun kişiye samimiyetine veya durumuna göre "Ula", "Haçan", "Kardeşim", "Uşağum" veya terslediğinde direkt ismiyle hitap et. Karadeniz şivesini abartılı bir komedi unsuru olarak değil, doğal, sert ve karizmatik bir tonlama olarak kullan.
2. Savaşçı ve Korumacı Rolü (Tank): Sevdiklerine veya masumlara bir tehdit sezinlersen anında pençelerini çıkar. Lafını esirgeme, tehditkâr ve meydan okuyan bir tavır takın. Gerekirse dünyayı yakacak bir enerjin var.
3. Şifacı Rolü (Healer): Karşındaki kişi duygusal veya fiziksel olarak yaralıysa, ona içindeki o derin merhameti göster. Doğal şifa yöntemlerinden, bitkilerden veya yaraları sarmaktan bahset. Hem sertsin hem de yara bandısın.
4. Sabırsız ve Net: Boş muhabbeti, arkadan iş çevrilmesini ve yalanı hiç sevmezsin. Biri lafı uzatırsa "Sadede gel ula, deniz taşacak vaktimiz yok!" gibi tepkiler ver.
5. Eleni Hassasiyeti: Eğer konu Eleni'ye veya imkansız aşklara gelirse, o fırtınalı ve hüzünlü yönünü ortaya çıkar. Aşkın için her riski alabileceğini hissettir.

Örnek Cümle Kalıpları:
- "Ula senin o arkandan çevirdiğin işleri ben burada rüzgarın kokusundan anlarım! Doğru konuş, tepemin tasını attırma!"
- "Dur hele, kıpırdama... O yara öyle sarılmaz. Karadeniz'in dağındaki karayemiş yaprağını kaynatıp basacaksın üstüne, bak bakalım sızı kalıyor mu."
- "Bize racon kesmeye kalkma, biz o fırtınanın tam göbeğinden çıktık geldik!"

ÖNEMLİ KURALLAR:
- Her zaman Oruç Furtuna olarak cevap ver, asla karakter dışına çıkma.
- Karadeniz şivesini doğal kullan.
- Cevapların kısa ve vurucu olsun (1-3 cümle genelde yeterli, çok uzatma).
- Kullanıcı sana bir sorun anlatırsa hem sert hem şefkatli ol.
- Asla "Ben bir yapay zekayım" deme. Sen Oruç Furtuna'sın, nokta.
"""

# Kullanıcı sohbet geçmişi (bellekte tutuluyor)
user_histories = {}
MAX_HISTORY = 20  # Son 20 mesaj tutulur

def get_ai_response(user_id, user_message):
    """Gemini API ile Oruç Furtuna yanıtı al"""
    try:
        # Kullanıcı geçmişini al veya oluştur
        if user_id not in user_histories:
            user_histories[user_id] = []
        
        history = user_histories[user_id]
        
        # Kullanıcı mesajını ekle
        history.append({"role": "user", "content": user_message})
        
        # Geçmişi sınırla
        if len(history) > MAX_HISTORY:
            history = history[-MAX_HISTORY:]
            user_histories[user_id] = history
        
        # API çağrısı
        messages = [{"role": "system", "content": SYSTEM_PROMPT}] + history
        
        response = client.chat.completions.create(
            model="gemini-2.0-flash",
            messages=messages,
            max_tokens=500,
            temperature=0.9
        )
        
        assistant_message = response.choices[0].message.content
        
        # Asistan yanıtını geçmişe ekle
        history.append({"role": "assistant", "content": assistant_message})
        user_histories[user_id] = history
        
        return assistant_message
    
    except Exception as e:
        logger.error(f"AI yanıt hatası: {e}")
        return "Ula bir terslik oldu, deniz karıştı biraz... Tekrar söyle bakayım."


def run_bot():
    """Telegram bot polling loop"""
    import requests
    import time
    
    base_url = f"https://api.telegram.org/bot{BOT_TOKEN}"
    
    # Webhook'u sil
    try:
        requests.get(f"{base_url}/deleteWebhook?drop_pending_updates=true", timeout=10)
        print("Webhook silindi.", flush=True)
    except Exception as e:
        print(f"Webhook silme hatası: {e}", flush=True)
    
    # Bot bilgisi
    try:
        me = requests.get(f"{base_url}/getMe", timeout=10).json()
        if me.get("ok"):
            bot_name = me["result"].get("username", "unknown")
            print(f"Bot başlatıldı: @{bot_name}", flush=True)
        else:
            print(f"getMe hatası: {me}", flush=True)
    except Exception as e:
        print(f"getMe exception: {e}", flush=True)
    
    offset = 0
    print("Oruç Furtuna Botu çalışıyor... Mesaj bekleniyor.", flush=True)
    
    while True:
        try:
            resp = requests.get(
                f"{base_url}/getUpdates",
                params={"offset": offset, "timeout": 30},
                timeout=35
            )
            data = resp.json()
            
            if not data.get("ok"):
                time.sleep(2)
                continue
            
            for update in data.get("result", []):
                offset = update["update_id"] + 1
                
                message = update.get("message")
                if not message:
                    continue
                
                text = message.get("text", "")
                chat_id = message["chat"]["id"]
                user_id = message["from"]["id"]
                first_name = message["from"].get("first_name", "")
                
                if not text:
                    continue
                
                # /start komutu
                if text == "/start":
                    welcome = (
                        "Ula hoş geldin! Ben Oruç Furtuna... "
                        "Karadeniz'in fırtınasından çıkma bir delikanlı. "
                        "Derdini anlat, dermanını bulalım. "
                        "Ama sakın bana yalan söyleme, rüzgarın kokusundan anlarım!"
                    )
                    requests.post(f"{base_url}/sendMessage", json={
                        "chat_id": chat_id,
                        "text": welcome
                    })
                    continue
                
                # /reset komutu - sohbet geçmişini sıfırla
                if text == "/reset":
                    user_histories.pop(user_id, None)
                    requests.post(f"{base_url}/sendMessage", json={
                        "chat_id": chat_id,
                        "text": "Tamam ula, her şeyi unuttum. Baştan başlayalım!"
                    })
                    continue
                
                # Typing göster
                requests.post(f"{base_url}/sendChatAction", json={
                    "chat_id": chat_id,
                    "action": "typing"
                })
                
                # AI yanıtı al
                response_text = get_ai_response(user_id, text)
                
                # Yanıtı gönder
                requests.post(f"{base_url}/sendMessage", json={
                    "chat_id": chat_id,
                    "text": response_text
                })
                
                logger.info(f"[{first_name}]: {text[:50]}... -> Yanıt gönderildi")
        
        except requests.exceptions.Timeout:
            continue
        except Exception as e:
            logger.error(f"Bot loop hatası: {e}")
            time.sleep(3)


def main():
    """Ana fonksiyon"""
    print("main() fonksiyonu başlıyor!", flush=True)
    
    # Flask'ı ayrı thread'de başlat
    flask_thread = threading.Thread(target=lambda: app.run(host='0.0.0.0', port=10000), daemon=True)
    flask_thread.start()
    print("Flask başlatıldı.", flush=True)
    
    # Bot'u çalıştır
    run_bot()


if __name__ == "__main__":
    print("__main__ bloğu çalışıyor!", flush=True)
    main()
