import requests
import time
import datetime
import os

TOKEN = os.environ.get("BOT_TOKEN")
SEND_URL = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
GET_URL  = f"https://api.telegram.org/bot{TOKEN}/getUpdates"

NAMAZ_TR = {
    "Fajr": "İmsak",
    "Dhuhr": "Öğle",
    "Asr": "İkindi",
    "Maghrib": "Akşam",
    "Isha": "Yatsı"
}

users = {}

def gonder(chat_id, mesaj):
    requests.post(SEND_URL, data={
        "chat_id": chat_id,
        "text": mesaj
    })

def get_prayer_times(city):
    try:
        url = f"https://api.aladhan.com/v1/timingsByCity"
        params = {"city": city, "country": "Turkey"}
        r = requests.get(url, params=params).json()
        return r["data"]["timings"]
    except:
        return None

def get_last_update_id():
    r = requests.get(GET_URL, params={"limit": 1}).json()
    if r.get("result"):
        return r["result"][0]["update_id"]
    return None

last_update_id = get_last_update_id()
print("Bot çalışıyor...")

while True:
    params = {}
    if last_update_id:
        params["offset"] = last_update_id + 1

    r = requests.get(GET_URL, params=params).json()

    for update in r.get("result", []):
        last_update_id = update["update_id"]
        chat_id = update["message"]["chat"]["id"]
        text = update["message"]["text"].strip().lower()

        if text.startswith("/set"):
            try:
                args = dict(x.split("=") for x in text.replace("/set","").split())
                city = args.get("sehir", "istanbul")
                zaman = int(args.get("zaman", 60))

                users[chat_id] = {
                    "city": city,
                    "zaman": zaman,
                    "onay": False,
                    "bildirilenler": set(),
                    "tarih": datetime.date.today()
                }

                gonder(chat_id, f"Şehir: {city}, {zaman} dk önce bildirim. Onaylıyor musun? (Evet / Hayır)")
            except:
                gonder(chat_id, "Hatalı format ❌\nÖrnek: /set sehir=Istanbul zaman=60")

        elif chat_id in users and not users[chat_id]["onay"]:
            if text == "evet":
                users[chat_id]["onay"] = True
                gonder(chat_id, "Bildirim aktif edildi ✅")
            elif text == "hayır":
                users.pop(chat_id)
                gonder(chat_id, "İptal edildi ❌")

    now = datetime.datetime.now()

    for chat_id, u in users.items():
        if not u["onay"]:
            continue

        if u["tarih"] != now.date():
            u["bildirilenler"].clear()
            u["tarih"] = now.date()

        timings = get_prayer_times(u["city"])
        if not timings:
            continue

        for vakit, saat in timings.items():
            if vakit not in NAMAZ_TR:
                continue

            t = datetime.datetime.strptime(saat, "%H:%M").replace(
                year=now.year, month=now.month, day=now.day
            )

            notify_time = t - datetime.timedelta(minutes=u["zaman"])

            if notify_time <= now <= notify_time + datetime.timedelta(seconds=60):
                if vakit not in u["bildirilenler"]:
                    vakit_tr = NAMAZ_TR[vakit]
                    gonder(chat_id, f"{vakit_tr} namazına {u['zaman']} dakika kaldı 🕌")
                    u["bildirilenler"].add(vakit)

    time.sleep(1)

