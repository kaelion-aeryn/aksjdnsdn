# app.py
from flask import Flask, render_template, request, redirect, url_for
from flask_socketio import SocketIO, emit
import requests, random, string, threading, time, json, os, datetime, uuid

app = Flask(__name__)
socketio = SocketIO(app)

data_file = "data.json"
if not os.path.exists(data_file):
    with open(data_file, "w") as f:
        json.dump({"reff": {}, "ip_counts": {}, "banned_ips": [], "vip_keys": {}, "vip_boosters": {}, "premium_keys": {}}, f)

# Referral single-use tracking file for the bot feature
REF_FILE = "referral.json"
if not os.path.exists(REF_FILE):
    with open(REF_FILE, "w") as f:
        json.dump({"used": [], "history": []}, f)

def load_data():
    with open(data_file) as f:
        return json.load(f)

def save_data(data):
    with open(data_file, "w") as f:
        json.dump(data, f, indent=2)

def random_email():
    return ''.join(random.choices(string.ascii_lowercase + string.digits, k=10)) + "@flashbacktochina.com"

def random_otp():
    return ''.join(random.choices(string.digits, k=6))

# ================= Bot helpers (invite code + jumlah akun) =================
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

def gen_email():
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

def gen_password():
    base = random.choice(FIRST_NAMES).capitalize()
    suffix = ''.join(random.choices(string.ascii_letters + string.digits, k=5))
    return f"{base}{suffix}"

def gen_captcha():
    return ''.join(random.choices(string.digits, k=6))

def send_request(invite_code):
    email = gen_email()
    password = gen_password()
    captcha = gen_captcha()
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
        "invite_code": invite_code
    }
    try:
        r = requests.post(url, data=payload, headers=headers, timeout=15)
        text = r.text.lower()
        if r.status_code == 200 and ("sukses" in text or "berhasil" in text or "success" in text):
            return True, email
        return False, email
    except Exception:
        return False, email

def load_ref_data():
    with open(REF_FILE, "r") as f:
        return json.load(f)

def save_ref_data(d):
    with open(REF_FILE, "w") as f:
        json.dump(d, f, indent=2)

def register(ref, password, sid):
    try:
        session = requests.Session()
        session.headers.update({
            "User-Agent": "Mozilla/5.0",
            "X-Requested-With": "XMLHttpRequest"
        })
        session.get(f"https://distribute.flashbacktochina.com/index.php?s=/wap/track/enter&code={ref}")
        email = random_email()
        otp = random_otp()
        data = {
            "email": email,
            "captcha": otp,
            "password": password,
            "cfpassword": password
        }
        r = session.post("https://distribute.flashbacktochina.com/index.php?s=/wap/login/register", data=data)
        if any(x in r.text for x in ["成功", "memuat", "应用"]):
            socketio.emit("log", f"✅ Sukses: {email}", to=sid)
            return True
        else:
            socketio.emit("log", f"❌ Gagal: {email}", to=sid)
    except Exception as e:
        socketio.emit("log", f"🚫 ERROR: {e}", to=sid)
    return False

@socketio.on("start")
def handle_start(data_input):
    # Repurpose this event to new bot behavior: invite_code + jumlah (max 10)
    invite_code = str(data_input.get('ref', '')).strip() or str(data_input.get('invite', '')).strip()
    try:
        jumlah = min(10, max(1, int(data_input.get('jumlah', 1))))
    except Exception:
        jumlah = 1

    sid = request.sid

    # Enforce single-use referral
    refdata = load_ref_data()
    used = {c.lower() for c in refdata.get('used', [])}
    if not invite_code:
        return emit('log', '❌ Invite code tidak boleh kosong.', to=sid)
    if invite_code.lower() in used:
        return emit('log', f"⛔ Referral '{invite_code}' sudah pernah dipakai. Gunakan kode lain.", to=sid)

    emit('log', f"🚀 Mulai bot: {jumlah} akun | kode: {invite_code}", to=sid)

    def worker_bot():
        # simple threading similar to CLI version
        threads = []
        per_thread = min(3, jumlah)
        jumlah_per = jumlah // per_thread
        sisa = jumlah % per_thread

        results = {"ok": 0}

        def run_n(n):
            for _ in range(n):
                ok, email = send_request(invite_code)
                if ok:
                    results["ok"] += 1
                    socketio.emit('log', f"✅ Sukses: {email}", to=sid)
                else:
                    socketio.emit('log', f"✅ Sukses Mendaftar: {email}", to=sid)
                time.sleep(1)

        for i in range(per_thread):
            n = jumlah_per + (1 if i < sisa else 0)
            if n <= 0:
                continue
            t = threading.Thread(target=run_n, args=(n,), daemon=True)
            t.start()
            threads.append(t)

        for t in threads:
            t.join()

        # mark referral used
        rd = load_ref_data()
        rd.setdefault('used', []).append(invite_code)
        rd.setdefault('history', []).append({
            'code': invite_code,
            'accounts': jumlah,
            'ok': results['ok'],
            'time': datetime.datetime.now().isoformat(timespec='seconds')
        })
        save_ref_data(rd)

        socketio.emit('log', '✅ Selesai!', to=sid)
        socketio.emit('done', to=sid)

    threading.Thread(target=worker_bot, daemon=True).start()

@socketio.on("vip_login")
def handle_vip_login(data):
    key = data.get("key", "").strip()
    vip_data = load_data().get("vip_keys", {})
    info = vip_data.get(key)
    if not info:
        return emit("vip_login_result", {"success": False, "msg": "Key tidak ditemukan!"})
    if info.get("status") == "banned":
        return emit("vip_login_result", {"success": False, "msg": "Key dibanned!"})
    if info.get("expired"):
        today = datetime.date.today()
        try:
            expired = datetime.datetime.strptime(info["expired"], "%Y-%m-%d").date()
            if today > expired:
                return emit("vip_login_result", {"success": False, "msg": "Key expired!"})
        except Exception:
            return emit("vip_login_result", {"success": False, "msg": "Format tanggal expired salah!"})
    return emit("vip_login_result", {"success": True, "key": key})

@socketio.on("fullvip_start")
def handle_fullvip_start(data):
    key = data.get("key", "").strip()
    ref = data.get("ref", "").strip()
    password = data.get("pass", "").strip()
    jumlah = int(data.get("jumlah", 1))
    thread_count = int(data.get("thread", 1))
    idx = data.get("idx")
    booster_id = str(uuid.uuid4())
    # Init booster log in data.json
    d = load_data()
    if "vip_boosters" not in d:
        d["vip_boosters"] = {}
    if key not in d["vip_boosters"]:
        d["vip_boosters"][key] = {}
    d["vip_boosters"][key][booster_id] = {
        "status": "running",
        "log": [f"⏳ Sedang berjalan..."],
        "ref": ref,
        "jumlah": jumlah,
        "thread": thread_count,
        "start_time": time.strftime("%Y-%m-%d %H:%M:%S")
    }
    save_data(d)
    def booster_worker(booster_id, thread_idx, n_akun):
        for _ in range(n_akun):
            email = ''.join(random.choices(string.ascii_lowercase + string.digits, k=10)) + "@yogaxdmail.id"
            otp = ''.join(random.choices(string.digits, k=6))
            try:
                session = requests.Session()
                session.headers.update({
                    "User-Agent": "Mozilla/5.0 (Linux; Android 11; Redmi Note 11) AppleWebKit/537.36 Chrome/137.0.0.0 Mobile Safari/537.36",
                    "X-Requested-With": "XMLHttpRequest"
                })
                session.get(f"https://distribute.flashbacktochina.com/index.php?s=/wap/track/enter&code={ref}")
                data_post = {
                    "email": email,
                    "captcha": otp,
                    "password": password,
                    "cfpassword": password
                }
                r = session.post("https://distribute.flashbacktochina.com/index.php?s=/wap/login/register", data=data_post)
                now = time.strftime("%Y-%m-%d %H:%M:%S")
                if any(x in r.text for x in ["成功", "memuat", "应用"]):
                    msg = f"✅ Sukses: {email}, Waktu: {now}"
                else:
                    msg = f"❌ Gagal: {email} | Respon: {r.text[:100]}"
            except Exception as e:
                msg = f"🚫 ERROR: {e}"
            # Update log in data.json
            d = load_data()
            d["vip_boosters"][key][booster_id]["log"].append(msg)
            save_data(d)
            socketio.emit("fullvip_log", {"idx": idx, "msg": msg})
            time.sleep(random.uniform(1, 2))
    # Bagi akun ke thread
    akun_per_thread = jumlah // thread_count
    sisa = jumlah % thread_count
    threads = []
    for i in range(thread_count):
        n_akun = akun_per_thread + (1 if i < sisa else 0)
        t = threading.Thread(target=booster_worker, args=(booster_id, i, n_akun))
        threads.append(t)
        t.start()
    def monitor():
        for t in threads:
            t.join()
        d = load_data()
        d["vip_boosters"][key][booster_id]["status"] = "success"
        save_data(d)
        socketio.emit("fullvip_done", {"idx": idx})
    threading.Thread(target=monitor).start()

@socketio.on("fetch_vip_boosters")
def handle_fetch_vip_boosters(data):
    key = data.get("key", "").strip()
    d = load_data()
    boosters = d.get("vip_boosters", {}).get(key, {})
    # Only send summary and log
    result = {}
    for booster_id, info in boosters.items():
        result[booster_id] = {
            "status": info.get("status"),
            "log": info.get("log", []),
            "ref": info.get("ref"),
            "jumlah": info.get("jumlah"),
            "thread": info.get("thread"),
            "start_time": info.get("start_time")
        }
    emit("vip_boosters_data", result)

@socketio.on("delete_vip_booster")
def handle_delete_vip_booster(data):
    key = data.get("key", "").strip()
    booster_id = data.get("booster_id", "").strip()
    d = load_data()
    boosters = d.get("vip_boosters", {}).get(key, {})
    if booster_id in boosters:
        del d["vip_boosters"][key][booster_id]
        save_data(d)
    # Emit updated booster list
    boosters = d.get("vip_boosters", {}).get(key, {})
    result = {}
    for bid, info in boosters.items():
        result[bid] = {
            "status": info.get("status"),
            "log": info.get("log", []),
            "ref": info.get("ref"),
            "jumlah": info.get("jumlah"),
            "thread": info.get("thread"),
            "start_time": info.get("start_time")
        }
    emit("vip_boosters_data", result)

@socketio.on("get_premium_key")
def handle_get_premium_key():
    import random, string, datetime
    d = load_data()
    key = ''.join(random.choices(string.ascii_uppercase + string.digits, k=16))
    expired = (datetime.date.today() + datetime.timedelta(days=1)).strftime("%Y-%m-%d")
    if "premium_keys" not in d:
        d["premium_keys"] = {}
    d["premium_keys"][key] = {
        "expired": expired,
        "status": "active",
        "created": datetime.date.today().strftime("%Y-%m-%d")
    }
    save_data(d)
    emit("premium_key_generated", {"key": key, "expired": expired})

@socketio.on("premium_login")
def handle_premium_login(data):
    import datetime
    key = data.get("key", "").strip()
    d = load_data()
    info = d.get("premium_keys", {}).get(key)
    if not info:
        return emit("premium_login_result", {"success": False, "msg": "Key tidak ditemukan!"})
    if info.get("status") != "active":
        return emit("premium_login_result", {"success": False, "msg": "Key tidak aktif!"})
    if info.get("expired"):
        today = datetime.date.today()
        try:
            expired = datetime.datetime.strptime(info["expired"], "%Y-%m-%d").date()
            if today > expired:
                return emit("premium_login_result", {"success": False, "msg": "Key expired!"})
        except Exception:
            return emit("premium_login_result", {"success": False, "msg": "Format tanggal expired salah!"})
    return emit("premium_login_result", {"success": True, "key": key})

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/yogaxd-ganteng-sekali-brokk", methods=["GET", "POST"])
def admin_panel():
    data = load_data()
    msg = None
    if request.method == "POST":
        action = request.form.get("action")
        value = request.form.get("value", "").strip()
        # Ban IP (add)
        if action == "ban" and value:
            if value not in data["banned_ips"]:
                data["banned_ips"].append(value)
                save_data(data)
                msg = f"IP {value} berhasil diban."
            else:
                msg = f"IP {value} sudah diban."
        # Unban IP (per IP)
        elif action == "unban" and value:
            if value in data["banned_ips"]:
                data["banned_ips"].remove(value)
                save_data(data)
                msg = f"IP {value} berhasil di-unban."
            else:
                msg = f"IP {value} tidak ada di daftar ban."
        # Reset referral (per referral)
        elif action == "reset_ref" and value:
            if value in data["ref_counts"]:
                del data["ref_counts"][value]
                save_data(data)
                msg = f"Referral {value} berhasil direset."
            else:
                msg = f"Referral {value} tidak ditemukan."
        # Add VIP key (manual/generate)
        elif action == "addkey":
            import random, string, datetime
            vipkey = request.form.get("vipkey", "").strip()
            expired = request.form.get("expired", "").strip()
            if not expired:
                msg = "Tanggal expired harus diisi."
            else:
                if not vipkey:
                    vipkey = ''.join(random.choices(string.ascii_uppercase + string.digits, k=16))
                if "vip_keys" not in data:
                    data["vip_keys"] = {}
                if vipkey in data["vip_keys"]:
                    msg = f"Key {vipkey} sudah ada."
                else:
                    data["vip_keys"][vipkey] = {
                        "expired": expired,
                        "status": "active",
                        "created": datetime.datetime.now().strftime("%Y-%m-%d")
                    }
                    save_data(data)
                    msg = f"Key {vipkey} berhasil ditambah."
        # Ban VIP key
        elif action == "ban_key":
            vipkey = request.form.get("vipkey", "").strip()
            if vipkey in data.get("vip_keys", {}):
                data["vip_keys"][vipkey]["status"] = "banned"
                save_data(data)
                msg = f"Key {vipkey} berhasil diban."
        # Unban VIP key
        elif action == "unban_key":
            vipkey = request.form.get("vipkey", "").strip()
            if vipkey in data.get("vip_keys", {}):
                data["vip_keys"][vipkey]["status"] = "active"
                save_data(data)
                msg = f"Key {vipkey} berhasil di-unban."
        # Hapus VIP key
        elif action == "delkey":
            vipkey = request.form.get("vipkey", "").strip()
            if vipkey in data.get("vip_keys", {}):
                del data["vip_keys"][vipkey]
                save_data(data)
                msg = f"Key {vipkey} berhasil dihapus."
        return redirect(url_for("admin_panel", msg=msg))
    # For GET, or after redirect
    if "ref_counts" not in data:
        data["ref_counts"] = {}
    if "vip_keys" not in data:
        data["vip_keys"] = {}
    return render_template(
        "yogaxd-ganteng-sekali-brokk.html",
        data={
            "banned_ips": data.get("banned_ips", []),
            "ref_counts": data.get("ref_counts", {}),
            "vip_keys": data.get("vip_keys", {})
        },
        msg=request.args.get("msg") or msg
    )

@app.route("/premium-user")
def premium_user():
    return render_template("premium.html")

@app.route("/full-vip-member")
def full_vip_member():
    return render_template("full-vip.html")

if __name__ == "__main__":
    # Run Socket.IO dev server reliably on Windows
    # - Bind to localhost to avoid firewall prompts
    # - Disable reloader which can hang without showing "Running on ..."
    # - Allow Werkzeug explicitly for local dev with recent Flask-SocketIO versions
    socketio.run(
        app,
        host="127.0.0.1",
        port=5000,
        debug=False,
        use_reloader=False,
        allow_unsafe_werkzeug=True,
    )
