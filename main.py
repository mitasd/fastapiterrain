import json, os
from datetime import datetime, date
from fastapi import FastAPI, Form, Request
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from starlette.middleware.sessions import SessionMiddleware
from xhtml2pdf import pisa
from io import BytesIO
from fastapi.responses import Response
from fastapi.staticfiles import StaticFiles

app = FastAPI()
app.add_middleware(SessionMiddleware, secret_key="tajni_kljuc")  # obavezno dodaj secret_key

app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

USERS = {
    "Dimitrije": "dimitrije123",
    "Andjelko": "andjelko123",
    "Igor": "igor123",
    "DejanM": "dejanm123",
    "DejanB": "dejanb123",
    "Bojan": "bojan123",
    "Filip": "filip123",
    "JIB": "jelena123"   # admin korisnik
}

DATA_DIR = "data"
os.makedirs(DATA_DIR, exist_ok=True)

# -------------------------------
# Pomocne funkcije
# -------------------------------
def user_file(username: str) -> str:
    return os.path.join(DATA_DIR, f"{username}.json")

def load_data(username: str):
    fpath = user_file(username)
    if not os.path.exists(fpath):
        return []
    try:
        with open(fpath, "r", encoding="utf-8") as f:
            content = f.read().strip()
            if not content:
                return []
            return json.loads(content)
    except:
        return []

def save_data(username: str, data):
    with open(user_file(username), "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4, ensure_ascii=False)

# -------------------------------
# Login/Logout
# -------------------------------
@app.get("/")
def login_page(request: Request):
    return templates.TemplateResponse("login.html", {"request": request})

@app.post("/login")
def login(request: Request, username: str = Form(...), password: str = Form(...)):
    if username in USERS and USERS[username] == password:
        request.session["user"] = username  # zapamti usera u sesiji
        if username == "JIB":  # ako je admin
            return RedirectResponse(url="/admin", status_code=303)
        return RedirectResponse(url="/index", status_code=303)
    return templates.TemplateResponse(
        "login.html", {"request": request, "error": "Invalid credentials"}
    )


@app.get("/logout")
def logout(request: Request):
    request.session.clear()  # obriši session
    return RedirectResponse(url="/", status_code=303)

# -------------------------------
# Index za korisnika
# -------------------------------
@app.get("/index")
def show_index(request: Request):
    username = request.session.get("user")
    if not username:
        return RedirectResponse(url="/", status_code=303)

    data = load_data(username)

    # koristi filter iz sesije ili default na trenutni mesec
    month = request.session.get("filter_month")
    year = request.session.get("filter_year")
    if not month or not year:
        today = datetime.today()
        month = today.strftime("%m")
        year = today.year

    month_num = int(month)

    # start = 26. prethodnog meseca
    if month_num == 1:
        start_month = 12
        start_year = year - 1
    else:
        start_month = month_num - 1
        start_year = year
    start_date = date(start_year, start_month, 26)

    # end = 25. trenutnog meseca
    end_date = date(year, month_num, 25)

    filtered = []
    for item in data:
        try:
            d = datetime.strptime(item["datum"], "%Y-%m-%d").date()
            if start_date <= d <= end_date:
                filtered.append(item)
        except Exception:
            continue

    filter_info = f"{start_date} → {end_date}"

    return templates.TemplateResponse(
        "index.html",
        {
            "request": request,
            "data": filtered,
            "filter_info": filter_info,
            "selected_month": f"{month_num:02d}",
            "selected_year": year,
            "user": username
        }
    )

@app.post("/add")
def add_entry(request: Request, teren: str = Form(...), datum: str = Form(...)):
    username = request.session.get("user")
    if not username:
        return RedirectResponse(url="/", status_code=303)

    data = load_data(username)
    entry = {"teren": teren, "datum": datum}
    data.append(entry)
    save_data(username, data)
    return RedirectResponse(url="/index", status_code=303)

@app.post("/delete/{item_index}")
def delete_entry(request: Request, item_index: int):
    username = request.session.get("user")
    if not username:
        return RedirectResponse(url="/", status_code=303)

    data = load_data(username)
    if 0 <= item_index < len(data):
        data.pop(item_index)
        save_data(username, data)
    return RedirectResponse(url="/index", status_code=303)


@app.post("/filter")
def filter_data(request: Request, month: str = Form(...), year: str = Form(...)):
    username = request.session.get("user")
    if not username:
        return RedirectResponse(url="/", status_code=303)

    # zapamti filter u session
    request.session["filter_month"] = month
    request.session["filter_year"] = int(year)

    return RedirectResponse(url="/index", status_code=303)


@app.get("/admin")
def admin_page(request: Request):
    username = request.session.get("user")
    if username != "JIB":   # samo admin ima pristup
        return RedirectResponse(url="/", status_code=303)

    # koristi filter iz sesije ili default trenutni mesec
    month = request.session.get("filter_month")
    year = request.session.get("filter_year")
    if not month or not year:
        today = datetime.today()
        month = today.strftime("%m")
        year = today.year
    month_num = int(month)

    # period filtriranja
    if month_num == 1:
        start_month = 12
        start_year = year - 1
    else:
        start_month = month_num - 1
        start_year = year
    start_date = date(start_year, start_month, 26)
    end_date = date(year, month_num, 25)

    # skupimo podatke po korisnicima
    grouped_data = {}
    for user in USERS.keys():
        if user == "JIB":
            continue
        data = load_data(user)
        user_entries = []
        for item in data:
            try:
                d = datetime.strptime(item["datum"], "%Y-%m-%d").date()
                if start_date <= d <= end_date:
                    user_entries.append(item)
            except Exception:
                continue
        if user_entries:
            grouped_data[user] = user_entries




    return templates.TemplateResponse(
        "admin.html",
        {
            "request": request,
            "grouped_data": grouped_data,
            "filter_info": f"{start_date} → {end_date}",
            "selected_month": f"{month_num:02d}",
            "selected_year": year,
            "user": username
        }
    )


@app.post("/admin/filter")
def admin_filter(request: Request, month: str = Form(...), year: str = Form(...)):
    username = request.session.get("user")
    if username != "JIB":
        return RedirectResponse(url="/", status_code=303)

    # zapamti filter u sesiji
    request.session["filter_month"] = month
    request.session["filter_year"] = int(year)

    return RedirectResponse(url="/admin", status_code=303)


import calendar

@app.get("/admin/pdf")
def admin_pdf(request: Request):
    username = request.session.get("user")
    if username != "JIB":
        return RedirectResponse(url="/", status_code=303)

    # koristi filter iz sesije ili default
    month = request.session.get("filter_month")
    year = request.session.get("filter_year")
    if not month or not year:
        today = datetime.today()
        month = today.strftime("%m")
        year = today.year
    month_num = int(month)

    # period
    if month_num == 1:
        start_month = 12
        start_year = year - 1
    else:
        start_month = month_num - 1
        start_year = year
    start_date = date(start_year, start_month, 26)
    end_date = date(year, month_num, 25)

    # grupisani podaci
    grouped_data = {}
    for user in USERS.keys():
        if user == "JIB":
            continue
        data = load_data(user)
        user_entries = []
        for item in data:
            try:
                d = datetime.strptime(item["datum"], "%Y-%m-%d").date()
                if start_date <= d <= end_date:
                    datum_str = item["datum"]
                    if d.weekday() >= 5:  # 5=Subota, 6=Nedelja
                        datum_str += " (VIKEND)"
                    user_entries.append({
                        "teren": item["teren"],
                        "datum": datum_str
                    })
            except Exception:
                continue
        if user_entries:
            grouped_data[user] = user_entries

    # ime meseca
    month_name = calendar.month_name[month_num]

    # renderuj PDF HTML
    html_content = templates.get_template("admin_pdf.html").render(
        grouped_data=grouped_data,
        filter_info=f"{start_date} → {end_date}",
        month_name=month_name,
        selected_year=year
    )

    pdf = BytesIO()
    pisa.CreatePDF(html_content, dest=pdf)

    return Response(pdf.getvalue(), media_type="application/pdf",
                    headers={"Content-Disposition": "inline; filename=admin_report.pdf"})
