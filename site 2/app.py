from flask import Flask, render_template, request, redirect, url_for, flash, session, send_from_directory, abort
import os, json, pandas as pd
from datetime import datetime

app = Flask(__name__, static_folder="static", template_folder="templates")
app.secret_key = "schimba_asta_in_producție"  # cheie pentru sesiuni

# configurare admin simplă
ADMIN_USER = "admin"
ADMIN_PASS = "12345"

INSCRIERI_XLSX = "inscrieri.xlsx"
RECENZII_JSON = "recenzii.json"

# inițializează recenzii default dacă fișierul lipsește
if not os.path.exists(RECENZII_JSON):
    default_reviews = [
        {"author": "Ana", "text": "Servicii excelente!", "timestamp": "2025-01-01 10:00"},
        {"author": "Ion", "text": "Recomand cu încredere!", "timestamp": "2025-02-10 14:30"},
        {"author": "Maria", "text": "Foarte mulțumită de colaborare.", "timestamp": "2025-03-05 09:20"}
    ]
    with open(RECENZII_JSON, "w", encoding="utf-8") as f:
        json.dump(default_reviews, f, ensure_ascii=False, indent=2)

@app.context_processor
def inject_now():
    return {"datetime": datetime}

# --- Pagini publice ---

@app.route('/')
def index():
    return render_template("index.html")

@app.route('/contact', methods=["GET", "POST"])
def contact():
    if request.method == "POST":
        nume = request.form.get("nume")
        email = request.form.get("email")
        mesaj = request.form.get("mesaj")
        flash("Mesajul a fost trimis! Mulțumim!", "success")
        return redirect(url_for("contact"))
    return render_template("contact.html")

@app.route('/gallery')
def gallery():
    images = [
        "https://via.placeholder.com/600x400?text=Imagine+1",
        "https://via.placeholder.com/600x400?text=Imagine+2",
        "https://via.placeholder.com/600x400?text=Imagine+3"
    ]
    return render_template("gallery.html", images=images)

@app.route('/reviews', methods=["GET", "POST"])
def reviews():
    try:
        with open(RECENZII_JSON, "r", encoding="utf-8") as f:
            recenzii = json.load(f)
    except:
        recenzii = []

    if request.method == "POST":
        autor = request.form.get("author", "Anonim").strip()
        text = request.form.get("text", "").strip()
        if not text:
            flash("Scrie un text pentru recenzie!", "error")
            return redirect(url_for("reviews"))
        recenzii.append({
            "author": autor if autor else "Anonim",
            "text": text,
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        })
        with open(RECENZII_JSON, "w", encoding="utf-8") as f:
            json.dump(recenzii, f, ensure_ascii=False, indent=2)
        flash("Recenzia a fost adăugată! Mulțumim!", "success")
        return redirect(url_for("reviews"))

    recenzii = sorted(recenzii, key=lambda r: r["timestamp"], reverse=True)
    return render_template("reviews.html", reviews=recenzii)

@app.route('/inscriere', methods=["GET", "POST"])
def inscriere():
    if request.method == "POST":
        nume_firma = request.form.get("nume_firma")
        nume_detinator = request.form.get("nume_detinator")
        telefon = request.form.get("telefon")
        email = request.form.get("email")
        tip_firma = request.form.get("tip_firma")
        buget = request.form.get("buget")

        if not nume_firma or not nume_detinator or not telefon or not email:
            flash("Completează câmpurile obligatorii!", "error")
            return redirect(url_for("inscriere"))

        row = {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "nume_firma": nume_firma,
            "nume_detinator": nume_detinator,
            "telefon": telefon,
            "email": email,
            "tip_firma": tip_firma,
            "buget": buget
        }

        if os.path.exists(INSCRIERI_XLSX):
            df = pd.read_excel(INSCRIERI_XLSX)
            df = pd.concat([df, pd.DataFrame([row])], ignore_index=True)
        else:
            df = pd.DataFrame([row])
        df.to_excel(INSCRIERI_XLSX, index=False)
        flash("Înscriere trimisă cu succes!", "success")
        return redirect(url_for("inscriere"))

    return render_template("inscriere.html")

# --- Admin ---

@app.route('/admin-login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        if username == ADMIN_USER and password == ADMIN_PASS:
            session['admin_logged_in'] = True
            session['admin_user'] = username
            return redirect(url_for('admin'))
        flash('Nume sau parolă greșită!', 'error')
        return redirect(url_for('admin_login'))
    return render_template('admin_login.html')

@app.route('/admin')
def admin():
    if not session.get('admin_logged_in'):
        return redirect(url_for('admin_login'))

    recens_count = 0
    inscr_count = 0
    try:
        with open(RECENZII_JSON, "r", encoding="utf-8") as f:
            recens_count = len(json.load(f))
    except:
        pass
    if os.path.exists(INSCRIERI_XLSX):
        try:
            inscr_count = len(pd.read_excel(INSCRIERI_XLSX))
        except:
            pass

    return render_template('admin.html',
                           recens_count=recens_count,
                           inscr_count=inscr_count,
                           admin_user=session.get('admin_user'))

@app.route('/admin-logout')
def admin_logout():
    session.pop('admin_logged_in', None)
    session.pop('admin_user', None)
    flash('Ai ieșit din contul de admin.', 'success')
    return redirect(url_for('index'))

@app.route('/download/<filename>')
def download_file(filename):
    if not session.get('admin_logged_in'):
        return redirect(url_for('admin_login'))
    allowed = {'recenzii.json', 'inscrieri.xlsx'}
    if filename not in allowed:
        abort(404)
    return send_from_directory(os.getcwd(), filename, as_attachment=True)

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=int(os.environ.get("PORT", 5000)))
