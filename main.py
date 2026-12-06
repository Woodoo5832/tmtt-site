from fastapi import FastAPI, Request, Form, UploadFile, File
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
import sqlite3, uvicorn, os, shutil, urllib.parse, urllib.request, json
from datetime import datetime, timedelta

app = FastAPI()
if not os.path.exists("uploads"): os.makedirs("uploads")
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")

# ===== TELEGRAM УВЕДОМЛЕНИЯ =====
TELEGRAM_TOKEN = "9211904855:AAGvqMs3O75-90IthXvvpEfL5Ztf6YaDalg"
TELEGRAM_CHAT_ID = 6275591195

def send_telegram(message):
    try:
        text_encoded = urllib.parse.quote(message)
        url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage?chat_id={TELEGRAM_CHAT_ID}&text={text_encoded}&parse_mode=HTML"
        urllib.request.urlopen(url, timeout=5)
    except Exception as e:
        print(f"Ошибка Telegram: {e}")

DEPARTMENTS = [
    {"name": "Игровой отдел", "desc": "Сердце команды. Действующие игроки.", "hierarchy": "Капитан → Игроки → Запасные"},
    {"name": "Тренерский штаб", "desc": "Мозговой центр. Стратегии и подготовка.", "hierarchy": "Главный тренер → Ассистент → Аналитик"},
    {"name": "Аналитический отдел", "desc": "Сбор и анализ данных.", "hierarchy": "Главный аналитик → Аналитики → Статистики"},
    {"name": "Медиа-отдел", "desc": "Лицо команды. Соцсети и контент.", "hierarchy": "Руководитель → SMM → Копирайтер"},
    {"name": "Дизайн-отдел", "desc": "Визуальный стиль.", "hierarchy": "Арт-директор → Дизайнер → Моушн"},
    {"name": "Технический отдел", "desc": "Бесперебойная работа.", "hierarchy": "Тех. директор → Сисадмин → Поддержка"},
    {"name": "Организационный отдел", "desc": "Быт и поездки.", "hierarchy": "Ивент-менеджер → Координатор → Логист"},
    {"name": "Рекрутинг-отдел", "desc": "Поиск талантов.", "hierarchy": "HR-директор → Рекрутер → Скауты"},
    {"name": "Судейский отдел", "desc": "Контроль честности.", "hierarchy": "Главный судья → Судьи → Секретарь"},
    {"name": "Административный отдел", "desc": "Порядок и дисциплина.", "hierarchy": "Руководитель → Комьюнити → Модераторы"},
    {"name": "Киберспортивный отдел", "desc": "Стратегическое развитие.", "hierarchy": "Спортивный директор → Менеджер → Агент"},
]

DEFAULT_ROLES = {
    "Игровой отдел": ["Лесник", "Голдер", "Экспер", "Роумер", "Мидер", "Запасной"],
    "Тренерский штаб": ["Главный тренер", "Ассистент", "Аналитик-тренер"],
    "Аналитический отдел": ["Главный аналитик", "Аналитик по соперникам", "Статистик"],
    "Медиа-отдел": ["Руководитель медиа", "SMM-менеджер", "Видеомейкер", "Копирайтер", "Стример"],
    "Дизайн-отдел": ["Арт-директор", "Графический дизайнер", "Моушн-дизайнер"],
    "Технический отдел": ["Сисадмин", "Тех. поддержка", "Разработчик"],
    "Организационный отдел": ["Ивент-менеджер", "Координатор", "Логист"],
    "Рекрутинг-отдел": ["HR-менеджер", "Рекрутер", "Скаут"],
    "Судейский отдел": ["Главный судья", "Судья на матче", "Секретарь"],
    "Административный отдел": ["Руководитель", "Комьюнити-менеджер", "Модератор"],
    "Киберспортивный отдел": ["Спортивный директор", "Менеджер состава", "Агент"],
}

HEADS = {"Игровой отдел": "Капитан команды", "Тренерский штаб": "Главный тренер", "Аналитический отдел": "Главный аналитик", "Медиа-отдел": "Руководитель медиа", "Дизайн-отдел": "Арт-директор", "Технический отдел": "Технический директор", "Организационный отдел": "Ивент-менеджер", "Рекрутинг-отдел": "HR-директор", "Судейский отдел": "Главный судья", "Административный отдел": "Глава администрации", "Киберспортивный отдел": "Спортивный директор"}

PASSWORDS = {"BOSS": "tmt_crown", "DEPUTY": "deputy_crown", "Игровой отдел": "game", "Тренерский штаб": "coach", "Аналитический отдел": "analytics", "Медиа-отдел": "media", "Дизайн-отдел": "design", "Технический отдел": "tech", "Организационный отдел": "event", "Рекрутинг-отдел": "hr", "Судейский отдел": "judge", "Административный отдел": "admin_team", "Киберспортивный отдел": "sport"}

CSS = """
body{font-family:'Segoe UI';margin:0;padding:20px;background:#121212;color:#f8f9fa}
.container{max-width:1400px;margin:0 auto}
.header{text-align:center;margin-bottom:30px;padding:25px;background:linear-gradient(180deg,#1f1f1f,#121212);border-bottom:3px solid #d4af37;border-radius:10px;position:relative}
h1{color:#d4af37;text-transform:uppercase;letter-spacing:3px;margin:0;font-size:36px}
p.subtitle{color:#b0b0b0;margin-top:10px;font-size:18px}
.btn{padding:8px 15px;border-radius:6px;text-decoration:none;font-weight:bold;font-size:14px;display:inline-block;border:none;cursor:pointer}
.btn-logout{position:absolute;right:20px;top:20px;background:#333;color:#ff4d4d}
.btn-secret{position:absolute;left:20px;top:20px;background:#d4af37;color:#121212}
.btn-logs{position:absolute;left:130px;top:20px;background:#6c5ce7;color:white}
.btn-reports{position:absolute;left:230px;top:20px;background:#28a745;color:white}
.btn-completed{position:absolute;left:330px;top:20px;background:#00d2ff;color:#121212}
.btn-back{color:#00d2ff;margin-bottom:20px;background:none}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(320px,1fr));gap:20px}
.grid-single{display:flex;justify-content:center;padding-top:20px}
.grid-single .card{width:380px}
.card{background:#1e1e1e;border:1px solid #333;border-radius:12px;padding:20px;box-shadow:0 6px 12px rgba(0,0,0,0.6);transition:all 0.2s;text-decoration:none;color:inherit;display:flex;flex-direction:column}
.card:hover{transform:translateY(-5px);border-color:#00d2ff}
.card h3{color:#f1c40f;margin-top:0;border-bottom:2px solid #333;padding-bottom:12px;font-size:22px}
.card p{color:#b0b0b0;font-size:14px;line-height:1.5;flex-grow:1}
.badge{display:inline-block;background:#00d2ff;color:#121212;padding:4px 10px;border-radius:20px;font-weight:bold;font-size:13px;margin-top:10px}
.btn-open{background:#28a745;color:white;padding:8px 15px;border-radius:6px;text-decoration:none;font-weight:bold;margin-top:15px;width:100%;text-align:center;box-sizing:border-box;display:block}
.badge-role{position:fixed;bottom:20px;right:20px;padding:10px 20px;border-radius:8px;font-weight:bold;box-shadow:0 4px 10px rgba(0,0,0,0.5)}
.badge-boss{background:linear-gradient(135deg,#d4af37,#f1c40f);color:#121212}
.badge-deputy{background:linear-gradient(135deg,#6c5ce7,#a29bfe);color:white}
.badge-head{background:#00d2ff;color:#121212}
.content-grid{display:grid;grid-template-columns:1fr 1fr;gap:30px}
.panel{background:#1e1e1e;border:1px solid #333;border-radius:12px;padding:25px;margin-bottom:30px}
.panel h2{color:#00d2ff;border-bottom:2px solid #333;padding-bottom:10px;margin-top:0;font-size:22px}
.hierarchy{background:#2b2b2b;padding:15px;border-radius:8px;border-left:4px solid #f1c40f;font-family:monospace;color:#f1c40f}
.item-list{list-style:none;padding:0;margin:0}
.item-list li{background:#2b2b2b;padding:15px;margin-bottom:10px;border-radius:8px;border-left:4px solid #00d2ff}
.item-list li.pending{border-left-color:#ff6b6b;background:#2a1a1a}
.item-list li.overdue{border-left-color:#ff0000;background:#3a1a1a}
.item-header{display:flex;justify-content:space-between;align-items:center;margin-bottom:5px}
.text{font-weight:bold;color:#fff}
.btn-del{color:#ff4d4d;text-decoration:none;font-weight:bold;font-size:18px;background:none;border:none;cursor:pointer}
.btn-toggle{color:#28a745;text-decoration:none;font-size:20px;background:none;border:none;cursor:pointer}
.btn-undo{color:#ffaa00;text-decoration:none;font-size:16px;background:none;border:none;cursor:pointer;margin-left:8px}
.add-form{display:flex;gap:10px;margin-top:15px}
.add-form input,.add-form select{background:#2b2b2b;border:1px solid #555;color:white;padding:10px;border-radius:6px;font-size:14px;flex:1}
.add-form button{background:#d4af37;color:#121212;border:none;padding:10px 20px;border-radius:6px;font-weight:bold;cursor:pointer}
.bottom-section{margin-top:40px;padding-top:30px;border-top:3px solid #d4af37}
.bottom-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:30px}
.info-panel{background:linear-gradient(135deg,#1e1e1e,#2a2a2a);border:1px solid #d4af37;border-radius:12px;padding:25px}
.info-panel h2{color:#d4af37;border-bottom:2px solid #d4af37;padding-bottom:10px;margin-top:0;font-size:22px}
.member-card{background:#2b2b2b;padding:12px 15px;margin-bottom:10px;border-radius:8px;border-left:3px solid #00d2ff;display:flex;justify-content:space-between;align-items:center}
.member-card.pending{border-left-color:#ff6b6b;background:#2a1a1a}
.member-card .name{font-weight:bold;color:#fff}
.member-card .role{color:#00d2ff;font-size:13px;font-style:italic}
.member-card .del-member{color:#ff4d4d;text-decoration:none;font-weight:bold;font-size:18px;background:none;border:none;cursor:pointer}
.plan-item,.remark-item{background:#2b2b2b;padding:15px;margin-bottom:10px;border-radius:8px;border-left:3px solid #28a745;display:flex;justify-content:space-between;align-items:center}
.plan-item.done,.remark-item.done{border-left-color:#777;opacity:0.6}
.plan-item.pending,.remark-item.pending{border-left-color:#ff6b6b;background:#2a1a1a}
.plan-item .text,.remark-item .text{font-weight:bold;color:#fff;flex-grow:1}
.plan-item.pending .text,.remark-item.pending .text{color:#ff6b6b}
.actions{display:flex;gap:10px}
.admin-panel{background:linear-gradient(135deg,#2a1a1a,#1e1e1e);border:2px solid #ff6b6b;border-radius:12px;padding:25px;margin-bottom:30px}
.admin-panel h2{color:#ff6b6b;border-bottom:2px solid #ff6b6b;padding-bottom:10px;margin-top:0;font-size:22px}
.badge-count{background:#ff6b6b;color:white;padding:3px 10px;border-radius:12px;font-size:14px;font-weight:bold;margin-left:10px}
.req-item{background:#1a1a1a;padding:12px;margin-bottom:8px;border-radius:6px;border-left:3px solid #ff6b6b;display:flex;justify-content:space-between;align-items:center}
.req-item .req-text{color:#ff6b6b;font-weight:bold;flex-grow:1}
.req-actions{display:flex;gap:8px}
.req-approve,.req-cancel{color:#28a745;text-decoration:none;font-size:18px;background:none;border:none;cursor:pointer}
.req-cancel{color:#ffaa00}
.role-tag{display:inline-block;background:#2b2b2b;border:1px solid #555;color:#f1c40f;padding:5px 12px;border-radius:15px;margin:3px;font-size:13px}
.role-tag .del{color:#ff4d4d;margin-left:6px;text-decoration:none;font-weight:bold}
.delete-warning{background:rgba(255,107,107,0.1);border:1px solid #ff6b6b;color:#ff6b6b;padding:8px 12px;border-radius:6px;font-size:12px;margin-top:8px}
.deadline{color:#ffaa00;font-size:12px;margin-top:5px}
.deadline.overdue{color:#ff0000;font-weight:bold}
.login-box{background:#1e1e1e;padding:40px;border-radius:12px;box-shadow:0 10px 25px rgba(0,0,0,0.8);width:320px;text-align:center;border-top:4px solid #d4af37;position:relative}
.login-box h1{color:#d4af37;font-size:28px}
.login-box p{color:#888;font-size:14px;margin-bottom:20px}
.input-wrapper{position:relative;width:100%;margin-bottom:15px}
.input-wrapper input{width:100%;padding:12px 70px 12px 12px;border-radius:6px;border:1px solid #444;background:#2b2b2b;color:white;box-sizing:border-box;font-size:16px}
.eye-btn{position:absolute;right:10px;top:50%;transform:translateY(-50%);cursor:pointer;background:none;border:none;color:#d4af37;font-size:20px}
.submit-btn{width:100%;padding:12px;background:#d4af37;border:none;border-radius:6px;font-weight:bold;font-size:16px;cursor:pointer;color:#121212}
.secret-indicator{position:absolute;top:10px;right:10px;background:#d4af37;color:#121212;padding:3px 8px;border-radius:4px;font-size:11px;font-weight:bold}
.error-box{background:#1e1e1e;padding:40px;border-radius:12px;width:350px;text-align:center;border-top:4px solid #dc3545}
.error-box h1{color:#dc3545}
.logs-table,.reports-table,.completed-table{width:100%;border-collapse:collapse;background:#1e1e1e;border-radius:12px;overflow:hidden;margin-bottom:20px}
.logs-table th,.reports-table th,.completed-table th{background:#2b2b2b;color:#d4af37;padding:15px;text-align:left;font-size:14px;border-bottom:2px solid #d4af37}
.logs-table td,.reports-table td,.completed-table td{padding:12px 15px;border-bottom:1px solid #333;font-size:14px}
.logs-table tr:hover,.reports-table tr:hover,.completed-table tr:hover{background:#252525}
.role-boss{background:linear-gradient(135deg,#d4af37,#f1c40f);color:#121212;padding:3px 10px;border-radius:12px;font-weight:bold;font-size:12px}
.role-deputy{background:linear-gradient(135deg,#6c5ce7,#a29bfe);color:white;padding:3px 10px;border-radius:12px;font-weight:bold;font-size:12px}
.role-head{background:#00d2ff;color:#121212;padding:3px 10px;border-radius:12px;font-weight:bold;font-size:12px}
.empty{text-align:center;padding:40px;color:#777;font-size:18px}
.section-title{color:#d4af37;margin-top:20px;margin-bottom:10px;font-size:16px}
.roles-list{margin-bottom:15px}
.file-box{margin-top:10px;display:flex;gap:10px}
.file-box input[type="file"]{flex:1;background:#1a1a1a;border:1px solid #444;color:#a0a0a0;padding:8px;border-radius:4px;font-size:13px}
.file-box button{background:#444;color:white;border:none;padding:8px 15px;border-radius:4px;cursor:pointer;font-size:13px}
.file-link{color:#00d2ff;text-decoration:none;font-size:14px;margin-top:8px;display:inline-block}
.stats-grid{display:grid;grid-template-columns:repeat(4,1fr);gap:20px;margin-bottom:30px}
.stat-card{background:linear-gradient(135deg,#1e1e1e,#2a2a2a);border:1px solid #d4af37;border-radius:12px;padding:25px;text-align:center}
.stat-card .number{font-size:48px;font-weight:bold;color:#d4af37;margin:10px 0}
.stat-card .label{color:#b0b0b0;font-size:14px;text-transform:uppercase}
.stat-card.urgent{border-color:#ff6b6b}
.stat-card.urgent .number{color:#ff6b6b}
.stat-card.done{border-color:#28a745}
.stat-card.done .number{color:#28a745}
.stat-card.active{border-color:#00d2ff}
.stat-card.active .number{color:#00d2ff}
.report-section{background:#1e1e1e;border:1px solid #333;border-radius:12px;padding:25px;margin-bottom:20px}
.report-section h3{color:#00d2ff;margin-top:0;border-bottom:2px solid #333;padding-bottom:10px}
.bar-chart{display:flex;align-items:center;margin-bottom:10px}
.bar-label{width:150px;color:#b0b0b0;font-size:14px}
.bar{height:24px;background:linear-gradient(90deg,#00d2ff,#0099cc);border-radius:4px;display:flex;align-items:center;padding-left:8px;color:#121212;font-weight:bold;font-size:12px;min-width:30px}
.completed-dept{margin-bottom:25px}
.completed-dept h3{color:#28a745;margin-bottom:12px;font-size:18px;border-left:4px solid #28a745;padding-left:10px}
"""

def init_db():
    conn = sqlite3.connect('tmt.db')
    c = conn.cursor()
    c.execute('CREATE TABLE IF NOT EXISTS roles (id INTEGER PRIMARY KEY, department TEXT, role_name TEXT)')
    c.execute("SELECT COUNT(*) FROM roles")
    if c.fetchone()[0] == 0:
        for dept, roles in DEFAULT_ROLES.items():
            for role in roles:
                c.execute('INSERT INTO roles (department, role_name) VALUES (?, ?)', (dept, role))
    c.execute('CREATE TABLE IF NOT EXISTS tasks (id INTEGER PRIMARY KEY, department TEXT, task_text TEXT, task_type TEXT DEFAULT \'task\', status TEXT, file_path TEXT, delete_requested TEXT DEFAULT \'no\')')
    c.execute('CREATE TABLE IF NOT EXISTS members (id INTEGER PRIMARY KEY, department TEXT, name TEXT, role TEXT, delete_requested TEXT DEFAULT \'no\')')
    c.execute('CREATE TABLE IF NOT EXISTS plans (id INTEGER PRIMARY KEY, department TEXT, plan_text TEXT, status TEXT, delete_requested TEXT DEFAULT \'no\')')
    c.execute('CREATE TABLE IF NOT EXISTS remarks (id INTEGER PRIMARY KEY, department TEXT, remark_text TEXT, status TEXT DEFAULT \'pending\', delete_requested TEXT DEFAULT \'no\')')
    c.execute('CREATE TABLE IF NOT EXISTS logs (id INTEGER PRIMARY KEY, timestamp TEXT, user_role TEXT, user_dept TEXT, action TEXT, target_type TEXT, target_text TEXT)')
    for table, col, default in [('tasks', 'deadline', None), ('tasks', 'cancel_requested', "'no'")]:
        c.execute(f"PRAGMA table_info({table})")
        columns = [col_info[1] for col_info in c.fetchall()]
        if col not in columns:
            if default is None:
                c.execute(f"ALTER TABLE {table} ADD COLUMN {col} TEXT")
            else:
                c.execute(f"ALTER TABLE {table} ADD COLUMN {col} TEXT DEFAULT {default}")
    c.execute("UPDATE tasks SET task_type = 'task' WHERE task_type IS NULL")
    conn.commit()
    conn.close()

init_db()

def log_action(user_role, user_dept, action, target_type, target_text):
    conn = sqlite3.connect('tmt.db')
    c = conn.cursor()
    c.execute('INSERT INTO logs (timestamp, user_role, user_dept, action, target_type, target_text) VALUES (?, ?, ?, ?, ?, ?)',
              (datetime.now().strftime('%Y-%m-%d %H:%M:%S'), user_role, user_dept, action, target_type, target_text))
    conn.commit()
    conn.close()

def get_user_info(request):
    raw = request.cookies.get("unlocked_depts", "")
    unlocked = urllib.parse.unquote(raw).split(",") if raw else []
    role = request.cookies.get("user_role", "")
    is_admin = "MASTER" in unlocked
    dept = unlocked[0] if len(unlocked) == 1 and not is_admin else "ALL"
    return role, dept, is_admin, unlocked

def enc(name): return urllib.parse.quote(name)
def dec(name): return urllib.parse.unquote(name)

def db_query(query, params=()):
    conn = sqlite3.connect('tmt.db')
    c = conn.cursor()
    c.execute(query, params)
    result = c.fetchall()
    conn.close()
    return result

def db_exec(query, params=()):
    conn = sqlite3.connect('tmt.db')
    c = conn.cursor()
    c.execute(query, params)
    conn.commit()
    conn.close()

ENTITY_CONFIG = {
    'tasks': {'table': 'tasks', 'text_col': 'task_text', 'label': 'Задача', 'icon': '📋'},
    'members': {'table': 'members', 'text_col': 'name', 'label': 'Участник', 'icon': '👥'},
    'plans': {'table': 'plans', 'text_col': 'plan_text', 'label': 'План', 'icon': '🎯'},
    'remarks': {'table': 'remarks', 'text_col': 'remark_text', 'label': 'Замечание', 'icon': '⚠️'},
}

@app.get("/", response_class=HTMLResponse)
def login_page(request: Request, secret: str = None):
    secret_mode = (secret == "admin") or (request.cookies.get("secret_mode") == "1")
    if not secret_mode and request.cookies.get("unlocked_depts"):
        return RedirectResponse(url="/dashboard", status_code=303)
    admin_html = ""
    if secret_mode:
        options = "".join([f'<option value="{pwd}">{dept} — {pwd}</option>' for dept, pwd in PASSWORDS.items() if dept != "DEPUTY"])
        admin_html = f"""<div style="margin-top:20px;padding:10px;background:#2b2b2b;border-radius:6px;border:1px solid #444;font-size:13px">
            <p style="color:#f1c40f;margin-top:0">🔑 Быстрый вход:</p>
            <select id="ql" style="width:100%;padding:8px;background:#121212;color:white;border:1px solid #555;border-radius:4px">{options}</select>
            <button onclick="document.getElementById('password-input').value=document.getElementById('ql').value;document.querySelector('form').submit()" style="width:100%;margin-top:8px;padding:8px;background:#d4af37;color:#121212;border:none;border-radius:4px;font-weight:bold;cursor:pointer">Войти быстро</button>
        </div>"""
    html = f"""<html><head><title>TMTT | Вход</title><style>{CSS}</style></head><body style="height:100vh;display:flex;justify-content:center;align-items:center">
    <div class="login-box">
        {"<div class='secret-indicator'>🔑 SECRET</div>" if secret_mode else ""}
        <h1>TMTT</h1><p>Вход в систему</p>
        <form action="/auth" method="post">
            <div class="input-wrapper">
                <input type="password" name="password" id="password-input" placeholder="Введите пароль" required>
                <button type="button" class="eye-btn" onclick="var i=document.getElementById('password-input');i.type=i.type==='password'?'text':'password';this.innerText=i.type==='password'?'🙈':'👁️'">🙈</button>
            </div>
            <button type="submit" class="submit-btn">Войти</button>
        </form>
        {admin_html}
    </div></body></html>"""
    response = HTMLResponse(content=html)
    if secret == "admin":
        response.set_cookie(key="secret_mode", value="1", max_age=30*24*60*60)
    return response

@app.post("/auth")
def auth(request: Request, password: str = Form(...)):
    is_boss = PASSWORDS.get("BOSS") == password
    is_deputy = PASSWORDS.get("DEPUTY") == password
    correct_dept = next((d for d, p in PASSWORDS.items() if p == password and d not in ["BOSS", "DEPUTY"]), None)
    if is_boss or is_deputy or correct_dept:
        unlocked = ["MASTER"] + [d["name"] for d in DEPARTMENTS] if (is_boss or is_deputy) else [correct_dept]
        role = "BOSS" if is_boss else ("DEPUTY" if is_deputy else "HEAD")
        response = RedirectResponse(url="/dashboard", status_code=303)
        response.set_cookie(key="unlocked_depts", value=urllib.parse.quote(",".join(unlocked)), max_age=30*24*60*60)
        response.set_cookie(key="user_role", value=role, max_age=30*24*60*60)
        log_action(role, correct_dept or "ALL", "ВХОД В СИСТЕМУ", "USER", correct_dept or role)
        return response
    return HTMLResponse(f"""<html><head><title>Ошибка</title><style>{CSS}</style></head><body style="height:100vh;display:flex;justify-content:center;align-items:center">
    <div class="error-box"><h1>Доступ запрещен</h1><p>Неверный пароль</p><a href="/" class="btn" style="background:#d4af37;color:#121212;margin-top:20px">Попробовать снова</a></div></body></html>""")

@app.get("/dashboard", response_class=HTMLResponse)
def dashboard(request: Request):
    user_role, user_dept, is_admin, unlocked = get_user_info(request)
    if not unlocked or (not is_admin and not unlocked):
        return RedirectResponse(url="/", status_code=303)
    task_counts = dict(db_query("SELECT department, COUNT(*) FROM tasks WHERE status='pending' GROUP BY department"))
    visible = [d for d in DEPARTMENTS if is_admin or d["name"] in unlocked]
    is_single = len(visible) == 1 and not is_admin
    html = f"""<html><head><title>TMTT | Панель</title><style>{CSS}</style></head><body><div class="container">
    <div class="header"><h1>👑 TMTT | Панель</h1><p class="subtitle">Выберите отдел</p>
    <a href="/logout" class="btn btn-logout">Выйти</a>"""
    if user_role in ["BOSS", "DEPUTY"]:
        html += '<a href="/completed" class="btn btn-completed">✅ Выполненные</a><a href="/reports" class="btn btn-reports">📊 Отчёты</a><a href="/logs" class="btn btn-logs">📋 Логи</a><a href="/?secret=admin" class="btn btn-secret">🔑 Секретка</a>'
    html += f"</div><div class='{"grid-single" if is_single else "grid"}'>"
    for dept in visible:
        name = dept["name"]
        html += f"""<div class="card" style="border-color:#00d2ff"><h3>{name}</h3><p>{dept['desc']}</p>
        <div class="badge">Активных задач: {task_counts.get(name, 0)}</div>
        <a href="/department/{enc(name)}" class="btn-open">Перейти ➔</a></div>"""
    html += "</div>"
    if user_role == "BOSS": html += '<div class="badge-role badge-boss">👑 Глава проекта</div>'
    elif user_role == "DEPUTY": html += '<div class="badge-role badge-deputy">🔥 Зам. руководителя</div>'
    elif len(unlocked) == 1: html += f'<div class="badge-role badge-head">{HEADS.get(unlocked[0], "Глава")}</div>'
    return html + "</div></body></html>"

@app.get("/completed", response_class=HTMLResponse)
def completed_page(request: Request):
    user_role, user_dept, is_admin, _ = get_user_info(request)
    if user_role not in ["BOSS", "DEPUTY"]:
        return RedirectResponse(url="/dashboard", status_code=303)
    completed_tasks = db_query("SELECT id, department, task_text, deadline, file_path FROM tasks WHERE status = 'done' ORDER BY department, id DESC")
    html = f"""<html><head><title>Выполненные задачи</title><style>{CSS}</style></head><body><div class="container">
    <div class="header"><h1>✅ Выполненные задачи</h1><p class="subtitle">Архив выполненных задач по всем отделам</p>
    <a href="/dashboard" class="btn btn-back">← Назад</a><a href="/logout" class="btn btn-logout">Выйти</a></div>"""
    if not completed_tasks:
        html += '<div class="empty">📭 Пока нет выполненных задач</div>'
    else:
        by_dept = {}
        for task in completed_tasks:
            dept = task[1]
            if dept not in by_dept: by_dept[dept] = []
            by_dept[dept].append(task)
        for dept_name, tasks in by_dept.items():
            e = enc(dept_name)
            html += f"""<div class="completed-dept"><h3>📁 {dept_name} ({len(tasks)} задач)</h3>
            <table class="completed-table"><tr><th>Задача</th><th>Дедлайн</th><th>Файл</th><th>Действия</th></tr>"""
            for task in tasks:
                task_id, dept, text, deadline, file_path = task
                deadline_html = f'<span style="color:#ffaa00">{deadline}</span>' if deadline else '<span style="color:#777">—</span>'
                file_html = f'<a href="/uploads/{file_path}" target="_blank" style="color:#00d2ff">📄 Файл</a>' if file_path else '<span style="color:#777">—</span>'
                html += f"""<tr><td>{text}</td><td>{deadline_html}</td><td>{file_html}</td>
                <td><a href="/undo_task/{task_id}/{e}" class="btn-undo" title="Вернуть в активные">↩️ Вернуть</a></td></tr>"""
            html += "</table></div>"
    html += "</div></body></html>"
    return html

@app.get("/undo_task/{task_id}/{dept_name}")
def undo_task(request: Request, task_id: int, dept_name: str):
    dept_name = dec(dept_name)
    user_role, user_dept, is_admin, _ = get_user_info(request)
    if not is_admin: return RedirectResponse(url="/dashboard", status_code=303)
    conn = sqlite3.connect('tmt.db')
    c = conn.cursor()
    c.execute('SELECT task_text FROM tasks WHERE id = ?', (task_id,))
    row = c.fetchone()
    task_text = row[0] if row else "Задача"
    c.execute('UPDATE tasks SET status = ? WHERE id = ?', ('pending', task_id))
    conn.commit()
    conn.close()
    log_action(user_role, user_dept, "ВОЗВРАТ ЗАДАЧИ В АКТИВНЫЕ", "TASK", f"{task_text} в {dept_name}")
    return RedirectResponse(url=f"/department/{enc(dept_name)}", status_code=303)

@app.get("/reports", response_class=HTMLResponse)
def reports_page(request: Request):
    user_role, user_dept, is_admin, _ = get_user_info(request)
    if user_role not in ["BOSS", "DEPUTY"]:
        return RedirectResponse(url="/dashboard", status_code=303)
    total_tasks = db_query("SELECT COUNT(*) FROM tasks")[0][0]
    done_tasks = db_query("SELECT COUNT(*) FROM tasks WHERE status='done'")[0][0]
    active_tasks = db_query("SELECT COUNT(*) FROM tasks WHERE status='pending'")[0][0]
    overdue_tasks = db_query("SELECT COUNT(*) FROM tasks WHERE status='pending' AND deadline IS NOT NULL AND deadline < ?", (datetime.now().strftime('%Y-%m-%d'),))[0][0]
    dept_stats = db_query("""SELECT department, COUNT(*) as total, SUM(CASE WHEN status='done' THEN 1 ELSE 0 END) as done, SUM(CASE WHEN status='pending' AND deadline IS NOT NULL AND deadline < ? THEN 1 ELSE 0 END) as overdue FROM tasks GROUP BY department""", (datetime.now().strftime('%Y-%m-%d'),))
    overdue_list = db_query("SELECT task_text, department, deadline FROM tasks WHERE status='pending' AND deadline IS NOT NULL AND deadline < ? ORDER BY deadline ASC", (datetime.now().strftime('%Y-%m-%d'),))
    cancel_requests = db_query("SELECT * FROM tasks WHERE cancel_requested='yes'")
    html = f"""<html><head><title>Отчёты TMTT</title><style>{CSS}</style></head><body><div class="container">
    <div class="header"><h1>📊 Отчёты и статистика</h1><p class="subtitle">Обзор по всем отделам</p>
    <a href="/dashboard" class="btn btn-back">← Назад</a><a href="/logout" class="btn btn-logout">Выйти</a></div>
    <div class="stats-grid">
        <div class="stat-card active"><div class="label">Всего задач</div><div class="number">{total_tasks}</div></div>
        <div class="stat-card done"><div class="label">Выполнено</div><div class="number">{done_tasks}</div></div>
        <div class="stat-card"><div class="label">Активных</div><div class="number">{active_tasks}</div></div>
        <div class="stat-card urgent"><div class="label">Просрочено</div><div class="number">{overdue_tasks}</div></div>
    </div>
    <div class="report-section"><h3>📈 Статистика по отделам</h3>"""
    if dept_stats:
        max_total = max([s[1] for s in dept_stats]) if dept_stats else 1
        for dept_name, total, done, overdue in dept_stats:
            bar_width = int((total / max_total) * 100) if max_total > 0 else 0
            html += f"""<div class="bar-chart"><div class="bar-label">{dept_name}</div>
            <div class="bar" style="width:{bar_width}%">Всего: {total} | Выполнено: {done} | Просрочено: {overdue}</div></div>"""
    else:
        html += '<p style="color:#777">Нет данных</p>'
    html += """</div><div class="report-section"><h3>🔴 Просроченные задачи</h3>"""
    if overdue_list:
        html += '<table class="reports-table"><tr><th>Задача</th><th>Отдел</th><th>Дедлайн</th></tr>'
        for task_text, dept_name, deadline in overdue_list:
            days_overdue = (datetime.now() - datetime.strptime(deadline, '%Y-%m-%d')).days
            html += f"""<tr><td>{task_text}</td><td>{dept_name}</td><td style="color:#ff0000;font-weight:bold">{deadline} (просрочено на {days_overdue} дн.)</td></tr>"""
        html += '</table>'
    else:
        html += '<p style="color:#28a745">✅ Нет просроченных задач</p>'
    html += """</div><div class="report-section"><h3>⚠️ Запросы на отмену дедлайна</h3>"""
    if cancel_requests:
        html += '<table class="reports-table"><tr><th>Задача</th><th>Отдел</th><th>Дедлайн</th><th>Действия</th></tr>'
        for task in cancel_requests:
            task_id = task[0]
            dept_name = task[1]
            task_text = task[2]
            deadline = task[7] if len(task) > 7 else ""
            e = enc(dept_name)
            html += f"""<tr><td>{task_text}</td><td>{dept_name}</td><td>{deadline}</td>
            <td><a href="/approve_cancel/{task_id}/{e}" class="btn" style="background:#28a745;color:white;margin-right:5px">✅ Подтвердить</a>
            <a href="/cancel_cancel/{task_id}/{e}" class="btn" style="background:#ffaa00;color:#121212">❌ Отклонить</a></td></tr>"""
        html += '</table>'
    else:
        html += '<p style="color:#777">Нет запросов на отмену</p>'
    html += "</div></div></body></html>"
    return html

@app.get("/logs", response_class=HTMLResponse)
def logs_page(request: Request):
    user_role, _, is_admin, _ = get_user_info(request)
    if user_role not in ["BOSS", "DEPUTY"]:
        return RedirectResponse(url="/dashboard", status_code=303)
    logs = db_query("SELECT * FROM logs ORDER BY id DESC LIMIT 200")
    html = f"""<html><head><title>Логи</title><style>{CSS}</style></head><body><div class="container">
    <div class="header"><h1>📋 Логи действий</h1><p class="subtitle">История всех действий</p>
    <a href="/dashboard" class="btn btn-back">← Назад</a><a href="/logout" class="btn btn-logout">Выйти</a></div>"""
    if not logs:
        html += '<div class="empty">📭 Пока нет записей</div>'
    else:
        html += '<table class="logs-table"><tr><th>Время</th><th>Кто</th><th>Отдел</th><th>Действие</th><th>Тип</th><th>Объект</th></tr>'
        for log in logs:
            _, ts, role, dept, action, ttype, ttext = log
            rc = "role-boss" if role == "BOSS" else ("role-deputy" if role == "DEPUTY" else "role-head")
            rn = "👑 Глава" if role == "BOSS" else ("🔥 Зам.рук" if role == "DEPUTY" else f"👤 {dept}")
            ac = next((c for k, c in [("ВХОД", "#28a745"), ("УДАЛ", "#ff6b6b"), ("ПОДТВ", "#28a745"), ("ОТКЛ", "#ffaa00"), ("ДОБАВ", "#00d2ff")] if k in action), "")
            html += f"""<tr><td style="color:#888;font-family:monospace">{ts}</td><td><span class="{rc}">{rn}</span></td>
            <td>{dept}</td><td style="color:{ac};font-weight:bold">{action}</td><td>{ttype}</td><td style="color:#b0b0b0">{ttext}</td></tr>"""
        html += '</table>'
    return html + "</div></body></html>"

@app.get("/logout")
def logout():
    response = RedirectResponse(url="/", status_code=303)
    for cookie in ["unlocked_depts", "user_role", "secret_mode"]:
        response.delete_cookie(cookie)
    return response

@app.get("/department/{dept_name}", response_class=HTMLResponse)
def department_page(request: Request, dept_name: str):
    dept_name = dec(dept_name)
    user_role, user_dept, is_admin, unlocked = get_user_info(request)
    if not is_admin and dept_name not in unlocked:
        return RedirectResponse(url="/", status_code=303)
    dept_info = next((d for d in DEPARTMENTS if d["name"] == dept_name), None)
    if not dept_info:
        return HTMLResponse("Отдел не найден", status_code=404)
    members = db_query('SELECT * FROM members WHERE department = ?', (dept_name,))
    tasks = db_query('SELECT * FROM tasks WHERE department = ?', (dept_name,))
    plans = db_query('SELECT * FROM plans WHERE department = ?', (dept_name,))
    remarks = db_query('SELECT * FROM remarks WHERE department = ?', (dept_name,))
    roles = db_query('SELECT id, role_name FROM roles WHERE department = ? ORDER BY role_name', (dept_name,))
    pending_local = 0
    pending_items = {}
    cancel_requests = []
    if is_admin:
        for entity, config in ENTITY_CONFIG.items():
            items = db_query(f"SELECT * FROM {config['table']} WHERE department = ? AND delete_requested = 'yes'", (dept_name,))
            if items:
                pending_items[entity] = items
                pending_local += len(items)
        cancel_requests = db_query("SELECT * FROM tasks WHERE department = ? AND cancel_requested = 'yes'", (dept_name,))
    e = enc(dept_name)
    role_options = "".join([f'<option value="{r[1]}">{r[1]}</option>' for r in roles])
    html = f"""<html><head><title>{dept_name} | TMTT</title><style>{CSS}</style></head><body><div class="container">
    <a href="/dashboard" class="btn btn-back">← Вернуться к отделам</a><a href="/logout" class="btn btn-logout">Выйти</a>
    <div class="header"><h1>{dept_name}</h1><p>{dept_info['desc']}</p></div>"""
    if is_admin and pending_local > 0:
        html += f"""<div class="admin-panel" id="deletion-requests"><h2>🚨 Запросы на удаление <span class="badge-count">{pending_local}</span></h2>"""
        for entity, items in pending_items.items():
            config = ENTITY_CONFIG[entity]
            html += f'<h3 style="color:#ff6b6b;margin-top:15px;margin-bottom:10px">{config["icon"]} {config["label"]}:</h3>'
            for item in items:
                text = f"{item[2]} ({item[3]})" if entity == 'members' else item[2]
                html += f"""<div class="req-item"><span class="req-text">{text}</span>
                    <div class="req-actions"><a href="/approve/{entity}/{item[0]}/{e}" class="req-approve" title="Подтвердить">✅</a>
                    <a href="/cancel/{entity}/{item[0]}/{e}" class="req-cancel" title="Отклонить">❌</a></div></div>"""
        html += "</div>"
    if is_admin and cancel_requests:
        html += f"""<div class="admin-panel" style="border-color:#ffaa00"><h2 style="color:#ffaa00">⚠️ Запросы на отмену дедлайна <span class="badge-count" style="background:#ffaa00">{len(cancel_requests)}</span></h2>"""
        for task in cancel_requests:
            task_id, _, task_text, _, _, _, _, deadline, _ = task
            html += f"""<div class="req-item" style="border-left-color:#ffaa00"><span class="req-text" style="color:#ffaa00">{task_text} (дедлайн: {deadline})</span>
                <div class="req-actions"><a href="/approve_cancel/{task_id}/{e}" class="req-approve" title="Подтвердить отмену">✅</a>
                <a href="/cancel_cancel/{task_id}/{e}" class="req-cancel" title="Отклонить">❌</a></div></div>"""
        html += "</div>"
    html += f"""<div class="content-grid"><div><div class="panel"><h2>Иерархия отдела</h2><div class="hierarchy">{dept_info['hierarchy']}</div></div></div>
    <div><div class="panel"><h2>Текущие задачи</h2><ul class="item-list">"""
    active_tasks = [t for t in tasks if t[4] != 'done']
    if not active_tasks:
        html += '<li style="color:#777;border:none;background:transparent">Активных задач нет</li>'
    else:
        for t in active_tasks:
            pending_del = len(t) > 6 and t[6] == 'yes'
            deadline = t[7] if len(t) > 7 else None
            cancel_req = len(t) > 8 and t[8] == 'yes'
            cls = "pending" if pending_del else ""
            if deadline:
                deadline_date = datetime.strptime(deadline, '%Y-%m-%d')
                if deadline_date < datetime.now():
                    cls += " overdue"
            warn = '<div class="delete-warning">🗑 Запрос на удаление</div>' if pending_del else ''
            cancel_warn = '<div class="delete-warning" style="background:rgba(255,170,0,0.1);border-color:#ffaa00;color:#ffaa00">⚠️ Запрос на отмену дедлайна</div>' if cancel_req else ''
            deadline_html = f'<div class="deadline {"overdue" if deadline and datetime.strptime(deadline, "%Y-%m-%d") < datetime.now() else ""}">📅 Дедлайн: {deadline}</div>' if deadline else ''
            html += f"""<li class="{cls}"><div class="item-header"><span class="text">{t[2]}</span>
            <div><a href="/toggle/tasks/{t[0]}/{e}" class="btn-toggle" title="Отметить выполненной">✔️</a>"""
            if is_admin:
                html += f'<a href="/delete/tasks/{t[0]}/{e}" class="btn-del" title="Удалить">×</a>'
            else:
                html += f'<a href="/delete/tasks/{t[0]}/{e}" class="btn-del" title="Запросить удаление">×</a>'
                if deadline:
                    html += f'<a href="/request_cancel/{t[0]}/{e}" class="btn" style="background:#ffaa00;color:#121212;margin-left:5px;font-size:12px;padding:5px 10px" title="Запросить отмену дедлайна">⚠️ Отменить дедлайн</a>'
            html += f"</div></div>{deadline_html}{warn}{cancel_warn}"
            if len(t) > 5 and t[5]:
                html += f'<a href="/uploads/{t[5]}" target="_blank" class="file-link">📄 {t[5]}</a>'
            else:
                html += f"""<form action="/upload/{t[0]}/{e}" method="post" enctype="multipart/form-data" class="file-box">
                <input type="file" name="file" accept=".pdf,image/*" required><button type="submit">Загрузить</button></form>"""
            html += "</li>"
    html += f"""</ul><form action="/add/tasks" method="post" class="add-form">
    <input type="hidden" name="department" value="{dept_name}"><input type="hidden" name="task_type" value="task">
    <input type="text" name="task_text" placeholder="Новая задача..." required>"""
    if is_admin:
        html += '<input type="date" name="deadline" style="max-width:150px">'
    html += '<button type="submit">Добавить</button></form></div></div></div>'
    html += """<div class="bottom-section"><div class="bottom-grid">"""
    html += f"""<div class="info-panel"><h2>👥 Состав отдела</h2>"""
    vis_m = [m for m in members if not (len(m) > 4 and m[4] == 'yes') or is_admin]
    if vis_m:
        for m in vis_m:
            pd = len(m) > 4 and m[4] == 'yes'
            html += f"""<div class="member-card {"pending" if pd else ""}"><div>
            <div class="name">{m[2]}{" 🗑 Запрос на удаление" if pd else ""}</div><div class="role">{m[3]}</div></div>
            <a href="/delete/members/{m[0]}/{e}" class="del-member" title="Удалить из состава">×</a></div>"""
    else:
        html += '<p style="color:#777;font-style:italic">В отделе пока никого нет</p>'
    html += f"""<h3 class="section-title">🏷️ Роли отдела</h3><div class="roles-list">"""
    if roles:
        for r in roles:
            html += f"""<span class="role-tag">{r[1]} <a href="/delete/roles/{r[0]}/{e}" class="del" title="Удалить роль">×</a></span>"""
    else:
        html += '<p style="color:#777;font-size:13px">Ролей нет</p>'
    html += f"""</div>
    <form action="/add/roles" method="post" class="add-form">
    <input type="hidden" name="department" value="{dept_name}"><input type="text" name="role_name" placeholder="Новая роль..." required>
    <button type="submit">Добавить роль</button></form>
    <form action="/add/members" method="post" class="add-form">
    <input type="hidden" name="department" value="{dept_name}"><input type="text" name="name" placeholder="Имя" required>
    <select name="role" required><option value="" disabled selected>Роль</option>{role_options}</select>
    <button type="submit">Добавить участника</button></form></div>"""
    html += f"""<div class="info-panel"><h2>🎯 Планы отдела</h2>"""
    if plans:
        for p in plans:
            done = p[3] == "done"
            pd = len(p) > 4 and p[4] == 'yes'
            cls = "done" if done else ("pending" if pd else "")
            warn = ' <span style="color:#ff6b6b;font-size:12px">🗑 Запрос на удаление</span>' if pd else ''
            html += f"""<div class="plan-item {cls}"><span class="text">{p[2]}{warn}</span>
            <div class="actions"><a href="/toggle/plans/{p[0]}/{e}" class="btn-toggle">✔️</a><a href="/delete/plans/{p[0]}/{e}" class="btn-del">×</a></div></div>"""
    else:
        html += '<p style="color:#777;font-style:italic">Планов нет</p>'
    html += f"""<form action="/add/plans" method="post" class="add-form">
    <input type="hidden" name="department" value="{dept_name}"><input type="text" name="plan_text" placeholder="Новый план..." required>
    <button type="submit">Добавить</button></form></div>"""
    html += f"""<div class="info-panel"><h2>⚠️ Замечания</h2>"""
    if remarks:
        for r in remarks:
            done = r[3] == "done"
            pd = len(r) > 4 and r[4] == 'yes'
            cls = "done" if done else ("pending" if pd else "")
            warn = ' <span style="color:#ff6b6b;font-size:12px">🗑 Запрос на удаление</span>' if pd else ''
            html += f"""<div class="remark-item {cls}"><span class="text">{r[2]}{warn}</span>
            <div class="actions"><a href="/toggle/remarks/{r[0]}/{e}" class="btn-toggle">✔️</a><a href="/delete/remarks/{r[0]}/{e}" class="btn-del">×</a></div></div>"""
    else:
        html += '<p style="color:#777;font-style:italic">Замечаний нет</p>'
    html += f"""<form action="/add/remarks" method="post" class="add-form">
    <input type="hidden" name="department" value="{dept_name}"><input type="text" name="remark_text" placeholder="Новое замечание..." required>
    <button type="submit">Добавить</button></form></div>"""
    html += "</div></div></div></body></html>"
    return html

@app.post("/add/{entity}")
async def add_entity(request: Request, entity: str):
    form = await request.form()
    department = form.get("department", "")
    user_role, user_dept, is_admin, _ = get_user_info(request)
    if entity == 'members':
        name, role = form.get("name", ""), form.get("role", "")
        db_exec('INSERT INTO members (department, name, role) VALUES (?, ?, ?)', (department, name, role))
        log_action(user_role, user_dept, "ДОБАВЛЕНИЕ УЧАСТНИКА", "MEMBER", f"{name} ({role}) в {department}")
    elif entity == 'tasks':
        task_text, task_type = form.get("task_text", ""), form.get("task_type", "task")
        deadline = form.get("deadline", "") if is_admin else None
        db_exec('INSERT INTO tasks (department, task_text, task_type, status, deadline) VALUES (?, ?, ?, ?, ?)', (department, task_text, task_type, 'pending', deadline if deadline else None))
        log_action(user_role, user_dept, "ДОБАВЛЕНИЕ ЗАДАЧИ", "TASK", f"{task_text} в {department}" + (f" (дедлайн: {deadline})" if deadline else ""))
    elif entity == 'plans':
        plan_text = form.get("plan_text", "")
        db_exec('INSERT INTO plans (department, plan_text, status) VALUES (?, ?, ?)', (department, plan_text, 'pending'))
        log_action(user_role, user_dept, "ДОБАВЛЕНИЕ ПЛАНА", "PLAN", f"{plan_text} в {department}")
    elif entity == 'remarks':
        remark_text = form.get("remark_text", "")
        db_exec('INSERT INTO remarks (department, remark_text, status) VALUES (?, ?, ?)', (department, remark_text, 'pending'))
        log_action(user_role, user_dept, "ДОБАВЛЕНИЕ ЗАМЕЧАНИЯ", "REMARK", f"{remark_text} в {department}")
    elif entity == 'roles':
        role_name = form.get("role_name", "")
        db_exec('INSERT INTO roles (department, role_name) VALUES (?, ?)', (department, role_name))
        log_action(user_role, user_dept, "ДОБАВЛЕНИЕ РОЛИ", "ROLE", f"{role_name} в {department}")
    return RedirectResponse(url=f"/department/{enc(department)}", status_code=303)

@app.get("/toggle/{entity}/{item_id}/{dept_name}")
def toggle_entity(entity: str, item_id: int, dept_name: str):
    dept_name = dec(dept_name)
    config = ENTITY_CONFIG.get(entity)
    if config:
        current = db_query(f"SELECT status FROM {config['table']} WHERE id = ?", (item_id,))[0][0]
        db_exec(f"UPDATE {config['table']} SET status = ? WHERE id = ?", ('done' if current == 'pending' else 'pending', item_id))
    return RedirectResponse(url=f"/department/{enc(dept_name)}", status_code=303)

@app.get("/delete/{entity}/{item_id}/{dept_name}")
def delete_entity(request: Request, entity: str, item_id: int, dept_name: str):
    dept_name = dec(dept_name)
    user_role, user_dept, is_admin, unlocked = get_user_info(request)
    config = ENTITY_CONFIG.get(entity)
    if config:
        row = db_query(f"SELECT {config['text_col']} FROM {config['table']} WHERE id = ?", (item_id,))
        text = row[0][0] if row else config['label']
        if is_admin:
            db_exec(f"DELETE FROM {config['table']} WHERE id = ?", (item_id,))
            log_action(user_role, user_dept, f"УДАЛЕНИЕ {config['label'].upper()}", entity.upper(), f"{text} в {dept_name}")
        else:
            db_exec(f"UPDATE {config['table']} SET delete_requested = 'yes' WHERE id = ?", (item_id,))
            log_action(user_role, user_dept, f"ЗАПРОС УДАЛЕНИЯ {config['label'].upper()}", entity.upper(), f"{text} в {dept_name}")
            send_telegram(f"🚨 Запрос на удаление\nОтдел: {dept_name}\nЧто: {text}\nКто запросил: {user_dept}")
    return RedirectResponse(url=f"/department/{enc(dept_name)}", status_code=303)

@app.get("/approve/{entity}/{item_id}/{dept_name}")
def approve_delete(request: Request, entity: str, item_id: int, dept_name: str):
    dept_name = dec(dept_name)
    user_role, user_dept, is_admin, _ = get_user_info(request)
    if not is_admin: return RedirectResponse(url="/", status_code=303)
    config = ENTITY_CONFIG.get(entity)
    if config:
        row = db_query(f"SELECT {config['text_col']} FROM {config['table']} WHERE id = ?", (item_id,))
        text = row[0][0] if row else config['label']
        db_exec(f"DELETE FROM {config['table']} WHERE id = ?", (item_id,))
        log_action(user_role, user_dept, f"ПОДТВЕРЖДЕНИЕ УДАЛЕНИЯ {config['label'].upper()}", entity.upper(), f"{text} в {dept_name}")
    return RedirectResponse(url=f"/department/{enc(dept_name)}", status_code=303)

@app.get("/cancel/{entity}/{item_id}/{dept_name}")
def cancel_delete(request: Request, entity: str, item_id: int, dept_name: str):
    dept_name = dec(dept_name)
    user_role, user_dept, is_admin, _ = get_user_info(request)
    if not is_admin: return RedirectResponse(url="/", status_code=303)
    config = ENTITY_CONFIG.get(entity)
    if config:
        db_exec(f"UPDATE {config['table']} SET delete_requested = 'no' WHERE id = ?", (item_id,))
        log_action(user_role, user_dept, f"ОТКЛОНЕНИЕ УДАЛЕНИЯ {config['label'].upper()}", entity.upper(), f"ID {item_id} в {dept_name}")
    return RedirectResponse(url=f"/department/{enc(dept_name)}", status_code=303)

@app.get("/request_cancel/{task_id}/{dept_name}")
def request_cancel_deadline(request: Request, task_id: int, dept_name: str):
    dept_name = dec(dept_name)
    user_role, user_dept, is_admin, _ = get_user_info(request)
    if is_admin: return RedirectResponse(url=f"/department/{enc(dept_name)}", status_code=303)
    db_exec("UPDATE tasks SET cancel_requested = 'yes' WHERE id = ?", (task_id,))
    log_action(user_role, user_dept, "ЗАПРОС ОТМЕНЫ ДЕДЛАЙНА", "TASK", f"ID {task_id} в {dept_name}")
    send_telegram(f"⚠️ Запрос на отмену дедлайна\nОтдел: {dept_name}\nID задачи: {task_id}\nКто запросил: {user_dept}")
    return RedirectResponse(url=f"/department/{enc(dept_name)}", status_code=303)

@app.get("/approve_cancel/{task_id}/{dept_name}")
def approve_cancel_deadline(request: Request, task_id: int, dept_name: str):
    dept_name = dec(dept_name)
    user_role, user_dept, is_admin, _ = get_user_info(request)
    if not is_admin: return RedirectResponse(url="/", status_code=303)
    db_exec("UPDATE tasks SET deadline = NULL, cancel_requested = 'no' WHERE id = ?", (task_id,))
    log_action(user_role, user_dept, "ПОДТВЕРЖДЕНИЕ ОТМЕНЫ ДЕДЛАЙНА", "TASK", f"ID {task_id} в {dept_name}")
    return RedirectResponse(url=f"/department/{enc(dept_name)}", status_code=303)

@app.get("/cancel_cancel/{task_id}/{dept_name}")
def cancel_cancel_deadline(request: Request, task_id: int, dept_name: str):
    dept_name = dec(dept_name)
    user_role, user_dept, is_admin, _ = get_user_info(request)
    if not is_admin: return RedirectResponse(url="/", status_code=303)
    db_exec("UPDATE tasks SET cancel_requested = 'no' WHERE id = ?", (task_id,))
    log_action(user_role, user_dept, "ОТКЛОНЕНИЕ ОТМЕНЫ ДЕДЛАЙНА", "TASK", f"ID {task_id} в {dept_name}")
    return RedirectResponse(url=f"/department/{enc(dept_name)}", status_code=303)

@app.post("/upload/{task_id}/{dept_name}")
def upload_file(task_id: int, dept_name: str, file: UploadFile = File(...)):
    dept_name = dec(dept_name)
    safe_name = f"{task_id}_{file.filename.replace(' ', '_')}"
    with open(f"uploads/{safe_name}", "wb") as f_out:
        shutil.copyfileobj(file.file, f_out)
    db_exec('UPDATE tasks SET file_path = ? WHERE id = ?', (safe_name, task_id))
    return RedirectResponse(url=f"/department/{enc(dept_name)}", status_code=303)

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)