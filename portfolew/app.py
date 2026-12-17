"""
Personal Portfolio Website
---------------------------
A small Flask application that serves a one-page portfolio (photo, bio,
education, experience, skills, social links) and lets the OWNER add or
remove projects through a simple form, protected by a password login.
Everyone else can only view the site.

All content lives in plain JSON files under data/, so you (the owner)
can edit most of it by hand, through the JSON files, WITHOUT touching
any code - name, bio, stats, skills, experience, education, contact
info, photo, etc. all come from data/profile.json.

PERSISTENCE: on Render's free tier (and most free PaaS tiers), the
local filesystem is wiped every time the service restarts/redeploys/
spins down - so edits made through the site (Edit Profile, Change
Password, Add Project) would otherwise vanish. Set a DATABASE_URL
environment variable (pointing at a Postgres database) and this app
automatically stores all of that in the database instead, so it
survives restarts. See storage.py and the README for setup steps.
Without DATABASE_URL set, everything still works exactly as before
(local files) - this matters only once you deploy.

Run locally:
    pip install -r requirements.txt
    python app.py

Then open http://127.0.0.1:5000 in your browser.

IMPORTANT - before you deploy this:
  1. Change ADMIN_PASSWORD below (or better, set it as an environment
     variable, see the note next to it).
  2. Change app.secret_key to your own random string.
"""

import json
import os
from datetime import datetime
from functools import wraps

from flask import Flask, render_template, request, redirect, url_for, flash, session, Response, abort
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

import storage

ALLOWED_IMAGE_EXT = {"png", "jpg", "jpeg", "webp"}
ALLOWED_RESUME_EXT = {"pdf"}


def has_allowed_ext(filename, allowed_exts):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in allowed_exts

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
PROFILE_PATH = os.path.join(DATA_DIR, "profile.json")
PROJECTS_PATH = os.path.join(DATA_DIR, "projects.json")
AUTH_PATH = os.path.join(DATA_DIR, "auth.json")

# ---------------------------------------------------------------------
# Starting owner password, used only the very first time the app runs
# (to create data/auth.json). Change this, or set it with:
#   export ADMIN_PASSWORD="your-own-password"   (Linux/Mac)
#   set ADMIN_PASSWORD=your-own-password        (Windows)
# before running the app for the first time.
#
# After that first run, the real password lives (hashed, not in plain
# text) in data/auth.json, and you change it any time from the site
# itself: log in, then click "Change Password" in the top nav.
# ---------------------------------------------------------------------
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "changeme123")

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "change-this-secret-key")


def get_password_hash():
    """Read the stored password hash. When DATABASE_URL is set, this
    lives in the database (survives restarts); otherwise it's
    data/auth.json, created from ADMIN_PASSWORD on first run."""
    if storage.USE_DB:
        data = storage.get_json("auth")
        if data is None:
            data = {"password_hash": generate_password_hash(ADMIN_PASSWORD)}
            storage.set_json("auth", data)
        return data["password_hash"]
    if not os.path.exists(AUTH_PATH):
        save_json(AUTH_PATH, {"password_hash": generate_password_hash(ADMIN_PASSWORD)})
    return load_json(AUTH_PATH)["password_hash"]


def set_password_hash(new_password):
    data = {"password_hash": generate_password_hash(new_password)}
    if storage.USE_DB:
        storage.set_json("auth", data)
    else:
        save_json(AUTH_PATH, data)


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_json(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def get_profile():
    """When DATABASE_URL is set, profile data lives in the database
    (survives restarts). The bundled data/profile.json is only used to
    seed the database the very first time it's empty."""
    if storage.USE_DB:
        data = storage.get_json("profile")
        if data is None:
            data = load_json(PROFILE_PATH)
            storage.set_json("profile", data)
        return data
    return load_json(PROFILE_PATH)


def save_profile(data):
    if storage.USE_DB:
        storage.set_json("profile", data)
    else:
        save_json(PROFILE_PATH, data)


def get_projects():
    if storage.USE_DB:
        data = storage.get_json("projects")
        if data is None:
            data = load_json(PROJECTS_PATH)
            storage.set_json("projects", data)
        return data
    return load_json(PROJECTS_PATH)


def save_projects(data):
    if storage.USE_DB:
        storage.set_json("projects", data)
    else:
        save_json(PROJECTS_PATH, data)


def resolve_media_url(value):
    """profile.photo / profile.resume_file can hold either a plain
    static/-relative path, or, when uploaded with DATABASE_URL set, a
    "media:photo" / "media:resume" marker pointing at the database."""
    if not value:
        return None
    if isinstance(value, str) and value.startswith("media:"):
        return url_for("media_file", name=value.split(":", 1)[1])
    return url_for("static", filename=value)


app.jinja_env.globals["resolve_media_url"] = resolve_media_url


@app.route("/media/<name>")
def media_file(name):
    if not storage.USE_DB or name not in ("photo", "resume"):
        abort(404)
    data, content_type = storage.get_file(name)
    if data is None:
        abort(404)
    resp = Response(data, mimetype=content_type or "application/octet-stream")
    resp.headers["Cache-Control"] = "no-store"
    return resp


def next_project_id(projects):
    return (max((p.get("id", 0) for p in projects), default=0) + 1)


def admin_required(view):
    """Only the logged-in owner can reach the wrapped route.
    Anyone else is sent to the login page."""
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("is_admin"):
            flash("এই কাজটি করার জন্য আপনাকে লগইন করতে হবে।", "error")
            return redirect(url_for("login", next=request.path))
        return view(*args, **kwargs)
    return wrapped


@app.context_processor
def inject_globals():
    # Makes {{ is_admin }} and {{ year }} available in every template
    # without passing them in each render_template() call.
    return {"is_admin": session.get("is_admin", False), "year": datetime.now().year}


@app.route("/")
def home():
    profile = get_profile()
    projects = get_projects()
    # Most recently added project first
    projects_sorted = sorted(projects, key=lambda p: p.get("id", 0), reverse=True)
    return render_template("index.html", profile=profile, projects=projects_sorted)


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        password = request.form.get("password", "")
        next_url = request.form.get("next") or url_for("home")
        if check_password_hash(get_password_hash(), password):
            session["is_admin"] = True
            flash("লগইন সফল হয়েছে।", "success")
            return redirect(next_url)
        flash("পাসওয়ার্ড ভুল হয়েছে।", "error")
    next_url = request.args.get("next", url_for("home"))
    return render_template("login.html", profile=get_profile(), next_url=next_url)


@app.route("/logout")
def logout():
    session.pop("is_admin", None)
    flash("লগ আউট হয়েছে।", "success")
    return redirect(url_for("home"))


@app.route("/account", methods=["GET", "POST"])
@admin_required
def account():
    if request.method == "POST":
        current_password = request.form.get("current_password", "")
        new_password = request.form.get("new_password", "")
        confirm_password = request.form.get("confirm_password", "")

        if not check_password_hash(get_password_hash(), current_password):
            flash("বর্তমান পাসওয়ার্ড সঠিক নয়।", "error")
        elif len(new_password) < 4:
            flash("নতুন পাসওয়ার্ড কমপক্ষে ৪ অক্ষরের হতে হবে।", "error")
        elif new_password != confirm_password:
            flash("নতুন পাসওয়ার্ড দুইবার একই রকম দিতে হবে।", "error")
        else:
            set_password_hash(new_password)
            flash("পাসওয়ার্ড সফলভাবে পরিবর্তন হয়েছে।", "success")
            return redirect(url_for("account"))

    return render_template("account.html", profile=get_profile())


@app.route("/admin/profile", methods=["GET", "POST"])
@admin_required
def edit_profile():
    profile = get_profile()

    if request.method == "POST":
        profile["name"] = request.form.get("name", "").strip()
        profile["title"] = request.form.get("title", "").strip()
        profile["kicker"] = request.form.get("kicker", "").strip()
        profile["tagline"] = request.form.get("tagline", "").strip()
        profile["bio"] = request.form.get("bio", "").strip()
        profile["about"] = request.form.get("about", "").strip()
        profile["email"] = request.form.get("email", "").strip()
        profile["phone"] = request.form.get("phone", "").strip()
        profile["location"] = request.form.get("location", "").strip()
        profile["resume_file"] = request.form.get("resume_file", "").strip()

        profile["social_links"] = {
            "linkedin": request.form.get("linkedin", "").strip(),
            "github": request.form.get("github", "").strip(),
            "whatsapp": request.form.get("whatsapp", "").strip(),
        }

        # Stats: parallel lists of value/label, one pair per row
        stat_values = request.form.getlist("stat_value")
        stat_labels = request.form.getlist("stat_label")
        profile["stats"] = [
            {"value": v.strip(), "label": l.strip()}
            for v, l in zip(stat_values, stat_labels)
            if v.strip() or l.strip()
        ]

        # Skills: one per line
        skills_text = request.form.get("skills_text", "")
        profile["skills"] = [s.strip() for s in skills_text.splitlines() if s.strip()]

        # Experience: parallel lists, one set of fields per row
        exp_roles = request.form.getlist("exp_role")
        exp_companies = request.form.getlist("exp_company")
        exp_periods = request.form.getlist("exp_period")
        exp_descriptions = request.form.getlist("exp_description")
        profile["experience"] = [
            {"role": r.strip(), "company": c.strip(), "period": p.strip(), "description": d.strip()}
            for r, c, p, d in zip(exp_roles, exp_companies, exp_periods, exp_descriptions)
            if r.strip() or c.strip()
        ]

        # Education: parallel lists, one set of fields per row
        edu_degrees = request.form.getlist("edu_degree")
        edu_institutions = request.form.getlist("edu_institution")
        edu_periods = request.form.getlist("edu_period")
        profile["education"] = [
            {"degree": d.strip(), "institution": i.strip(), "period": p.strip()}
            for d, i, p in zip(edu_degrees, edu_institutions, edu_periods)
            if d.strip() or i.strip()
        ]

        # Profile photo upload (optional) — replaces the current photo
        photo_file = request.files.get("photo_file")
        if photo_file and photo_file.filename:
            if has_allowed_ext(photo_file.filename, ALLOWED_IMAGE_EXT):
                ext = photo_file.filename.rsplit(".", 1)[1].lower()
                if storage.USE_DB:
                    storage.set_file("photo", photo_file.read(), photo_file.mimetype or f"image/{ext}")
                    profile["photo"] = "media:photo"
                else:
                    img_dir = os.path.join(BASE_DIR, "static", "img")
                    os.makedirs(img_dir, exist_ok=True)
                    filename = f"profile.{ext}"
                    photo_file.save(os.path.join(img_dir, filename))
                    profile["photo"] = f"img/{filename}"
            else:
                flash("ছবির ফরম্যাট সঠিক নয় (png, jpg, jpeg, webp সমর্থিত)।", "error")

        # Resume PDF upload (optional) — overrides the resume_file path above
        resume_upload = request.files.get("resume_file_upload")
        if resume_upload and resume_upload.filename:
            if has_allowed_ext(resume_upload.filename, ALLOWED_RESUME_EXT):
                if storage.USE_DB:
                    storage.set_file("resume", resume_upload.read(), "application/pdf")
                    profile["resume_file"] = "media:resume"
                else:
                    files_dir = os.path.join(BASE_DIR, "static", "files")
                    os.makedirs(files_dir, exist_ok=True)
                    filename = secure_filename(resume_upload.filename)
                    resume_upload.save(os.path.join(files_dir, filename))
                    profile["resume_file"] = f"files/{filename}"
            else:
                flash("শুধু PDF ফাইল আপলোড করা যাবে।", "error")

        save_profile(profile)
        flash("প্রোফাইল আপডেট হয়েছে!", "success")
        return redirect(url_for("edit_profile"))

    return render_template("admin_profile.html", profile=profile)


@app.route("/project/add", methods=["GET", "POST"])
@admin_required
def add_project():
    profile = get_profile()

    if request.method == "POST":
        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()
        tools = request.form.get("tools", "").strip()
        status = request.form.get("status", "In Progress").strip()
        link = request.form.get("link", "").strip()

        try:
            progress = int(request.form.get("progress", 0))
        except ValueError:
            progress = 0
        progress = max(0, min(100, progress))

        if not title:
            flash("প্রজেক্টের নাম দিতে হবে।", "error")
            return render_template("add_project.html", profile=profile, form=request.form)

        projects = get_projects()
        new_project = {
            "id": next_project_id(projects),
            "title": title,
            "description": description,
            "tools": tools,
            "progress": progress,
            "status": status,
            "link": link,
        }
        projects.append(new_project)
        save_projects(projects)
        flash("প্রজেক্ট যোগ হয়েছে!", "success")
        return redirect(url_for("home"))

    return render_template("add_project.html", profile=profile, form={})


@app.route("/project/delete/<int:project_id>", methods=["POST"])
@admin_required
def delete_project(project_id):
    projects = get_projects()
    projects = [p for p in projects if p.get("id") != project_id]
    save_projects(projects)
    flash("প্রজেক্ট মুছে ফেলা হয়েছে।", "success")
    return redirect(url_for("home"))


if __name__ == "__main__":
    app.run(debug=True)
