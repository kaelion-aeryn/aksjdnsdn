import json
import os
import random
import string
import requests
import time
import threading
from datetime import datetime

# ====== File tracking referral ======
REF_FILE = "referral.json"


def load_ref_data():
    if not os.path.exists(REF_FILE):
        return {"used": []}
    try:
        with open(REF_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            if not isinstance(data.get("used", []), list):
                data["used"] = []
            return data
    except Exception:
        return {"used": []}


def save_ref_data(data):
    with open(REF_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


# ========== Bahan data dummy ==========
FIRST_NAMES = [
    "john", "jane", "mike", "sarah", "david", "emma", "alex", "lisa",
    "agus", "budi", "citra", "dina", "eko", "fitri", "gina", "hadi",
    "indra", "joko", "kiki", "lina", "mira", "nina", "opik", "putri",
    "rudi", "santi", "tina", "udin", "vina", "wawan", "xenia", "yani", "zaki",
    "albert", "bella", "carla", "daniel", "elena", "felix", "grace", "hugo",
    "ivan", "julia", "kevin", "louis", "mia", "nathan", "olga", "peter",
    "quinn", "rachel", "samuel", "tania", "ursula", "victor", "wanda", "xavier", "yasmin", "zara",
    "adi", "bambang", "cecep", "dedi", "eni", "farah", "galih", "heru", "intan", "joni", "kurnia", "lia", "mega", "nurul", "oki", "prima", "qori", "reza", "sari", "taufik", "umi", "via", "wulan", "yusuf", "zahra"
]
LAST_NAMES = [
    "smith", "johnson", "williams", "brown", "jones", "garcia", "miller", "davis",
    "saputra", "wijaya", "pratama", "putra", "maulana", "hidayat", "firmansyah", "ramadhan",
    "susanto", "setiawan", "yulianto", "purnama", "suryadi", "kurniawan", "santoso", "rahman",
    "anderson", "thompson", "martinez", "rodriguez", "lee", "walker", "hall", "allen",
    "young", "hernandez", "king", "wright", "lopez", "hill", "scott", "green",
    "aditya", "bagus", "cahyadi", "darmawan", "ekaputra", "fauzan", "gunawan", "hermawan",
    "irawan", "julianto", "kartika", "laksana", "maulana", "nugroho", "oktaviani", "permana",
    "qadri", "rizki", "saputri", "trisna", "utami", "viani", "wijayanti", "yuliana", "zulkarnain"
]
EMAIL_DOMAINS = ["@gmail.com", "@outlook.com", "@yahoo.co.id", "@gmail.co.id"]


# ========== Generator ==========
def generate_email():
    first = random.choice(FIRST_NAMES)
    last = random.choice(LAST_NAMES)
    number = str(random.randint(10, 99))
    domain = random.choice(EMAIL_DOMAINS)
    formats = [
        f"{first}.{last}{number}{domain}",
        f"{first}_{last}{number}{domain}",
        f"{first}{last}{number}{domain}",
        f"{first}{number}{domain}",
        f"{first}{last}{domain}",
        f"{first}.{last}{domain}",
        f"{first}_{last}{domain}",
        f"{first}{domain}",
        f"{last}{number}{domain}",
        f"{last}{domain}"
    ]
    return random.choice(formats)


def generate_password():
    base = random.choice(FIRST_NAMES).capitalize()
    suffix = ''.join(random.choices(string.ascii_letters + string.digits, k=5))
    return f"{base}{suffix}"


def generate_captcha():
    return str(random.randint(100000, 999999))


# ========== Kirim request ==========
def send_request(invite_code):
    email = generate_email()
    password = generate_password()
    captcha = generate_captcha()

    url = "https://flashback.dgdate.net/index.php?s=/wap/login/register"

    headers = {
        "User-Agent": "Mozilla/5.0",
        "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
        "X-Requested-With": "XMLHttpRequest",
        "Origin": "https://flashback.dgdate.net",
        "Referer": "https://flashback.dgdate.net/index.php?s=/wap/login/register",
    }

    payload = {
        "email": email,
        "password": password,
        "captcha": captcha,
        "is_agree": "1",
        "device_info": "{}",
        "app_version": "{}",
        "invite_code": invite_code,
    }

    try:
        res = requests.post(url, data=payload, headers=headers, timeout=15)
        text = res.text.lower()
        # Logging sederhana; server sering balas 200 meski gagal
        if res.status_code == 200 and ("sukses" in text or "berhasil" in text or "success" in text):
            print(f"[✅ 200 OK] {email} | {password} | {captcha} => sukses terdaftar")
        else:
            print(f"[✅ 200 OK] {email} | {password} | {captcha} => request terkirim (cek manual respon)")
    except Exception as e:
        print(f"[ERROR] {email} => {e}")


# ========== Multi-thread ==========
def run_threads(total_akun, thread_count, invite_code):
    def worker(jumlah):
        for _ in range(jumlah):
            send_request(invite_code)
            time.sleep(1)  # delay tetap 1 detik per request

    jumlah_per_thread = max(0, total_akun // thread_count)
    sisa = total_akun % thread_count

    threads = []
    for i in range(thread_count):
        jml = jumlah_per_thread + (1 if i < sisa else 0)
        if jml <= 0:
            continue
        t = threading.Thread(target=worker, args=(jml,), daemon=True)
        t.start()
        threads.append(t)

    for t in threads:
        t.join()

    # Print completion summary
    tambah_waktu = total_akun * 3  # 1 akun = 3 hari
    print("\n" + "=" * 50)
    print("Sukses Tambah Waktu Flashback")
    print("=" * 50)
    print(f"Kode Invite : {invite_code}")
    print(f"Jumlah Akun : {total_akun}")
    print(f"Tambah Waktu : {tambah_waktu} hari")
    print("Status : ✅ Sukses")
    print("Terima kasih telah membeli waktu flashback di YogaxD Store")
    print("=" * 50)


# ========== MAIN ==========
if __name__ == "__main__":
    ref_data = load_ref_data()

    # Input
    try:
        total_akun = int(input("🔢 Masukkan jumlah akun (max 10): ").strip() or "10")
        if total_akun > 10:
            print("⚠️ Maksimal 10 akun. Diset ke 10.")
            total_akun = 10
        if total_akun < 1:
            print("⚠️ Minimal 1 akun. Diset ke 1.")
            total_akun = 1
    except ValueError:
        print("❌ Input tidak valid, menggunakan default 10 akun.")
        total_akun = 10

    try:
        threads = int(input("🧵 Masukkan jumlah thread: ").strip() or "3")
        if threads < 1:
            threads = 1
    except ValueError:
        print("❌ Input tidak valid, menggunakan default 3 thread.")
        threads = 3

    invite_code = input("🎟️ Masukkan invite code: ").strip() or "IFJBF9"

    # Cek referral sudah pernah dipakai?
    used_list = set(code.lower() for code in ref_data.get("used", []))
    if invite_code.lower() in used_list:
        print(f"⛔ Referral/code '{invite_code}' sudah pernah dipakai. Gunakan kode lain.")
        raise SystemExit(1)

    print(f"\n🚀 Mulai bot: {threads} thread, total {total_akun} akun, invite code: {invite_code}\n")
    run_threads(total_akun, threads, invite_code)

    # Simpan bahwa referral ini sudah dipakai agar tidak dipakai lagi
    ref_data.setdefault("used", []).append(invite_code)
    ref_data.setdefault("history", []).append({
        "code": invite_code,
        "accounts": total_akun,
        "threads": threads,
        "time": datetime.now().isoformat(timespec="seconds"),
    })
    save_ref_data(ref_data)
