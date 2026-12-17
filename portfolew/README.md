# Taj Uddin Ahmed Badol — Portfolio

## Run it locally
```
pip install -r requirements.txt
python app.py
```
Then open http://127.0.0.1:5000 — this still works exactly as before,
no setup needed for local use.

## Deploying this on Render (full settings)

When you create the web service on Render and connect this repo, use:

- **Root Directory:** leave this **blank**. This only needs a value if
  `app.py` sits inside a subfolder of your repo — if you uploaded the
  contents of this zip straight to the top level of your GitHub repo
  (so `app.py` is right at the root), leave it empty.
- **Build Command:** `pip install -r requirements.txt`
- **Start Command:** `gunicorn app:app`
  (not `python app.py` — that runs Flask's development server, which
  isn't meant for real traffic. `gunicorn` is the production server;
  I added it to `requirements.txt` and tested it runs this app
  correctly.)
- **Environment Variable:** `DATABASE_URL` → your Postgres connection
  string (see the persistence section right below — this is the part
  that actually stops your edits from disappearing).

## Why your edits (CV, text, anything) kept disappearing

This is a hosting limitation, not a bug in the code. Render's **free**
web services have what's called an "ephemeral filesystem" — any file
your app writes while running (an edited profile.json, an uploaded
photo, an uploaded resume) is wiped out every time the service
restarts, redeploys, or "spins down" from being idle. Since the whole
site was reading/writing plain files, every edit you made was being
silently erased the next time the free instance restarted (which
happens often — any time it's idle for 15 minutes).

**The fix:** this app can now store everything (profile text, stats,
projects, the password, the photo, the resume) in a **database**
instead of local files, and a database is not affected by restarts.
I tested this myself end-to-end — edited text, uploaded a photo,
then force-restarted the app and confirmed the edits were still
there, read from the database, not the (wiped) local files.

### How to turn this on for your Render site
1. In your Render Dashboard, click **New → Postgres** and create a
   free database.
2. Open that database's page and copy its **Internal Database URL**.
3. Go to your web service → **Environment** tab → add a new
   environment variable: key `DATABASE_URL`, value = the URL you
   copied.
4. Save — Render will redeploy your service automatically. From then
   on, anything you edit (Edit Profile, Add Project, Change Password,
   photo/resume uploads) is saved in that database and will survive
   restarts.

**One thing to know:** Render's *free* Postgres database expires 30
days after creation (then becomes read-only unless you upgrade it to
a paid plan, a few dollars/month). If you'd rather have something
that never expires for free, create a free Postgres database at
[supabase.com](https://supabase.com) instead, copy its connection
string, and use that as `DATABASE_URL` the same way — everything
else about the setup is identical.

Without `DATABASE_URL` set, the site still works exactly as it did
before (local files) — this only matters once it's deployed.

## Why the site feels slow to load

This is also specific to Render's free tier, not something in the
code: a free web service "falls asleep" after 15 minutes with no
visitors, and the next visitor has to wait about a minute while it
wakes back up. There's no way to remove this for free from the app's
side — it's a Render free-tier limitation.

**Free workaround:** use a free "uptime" service to ping your site
every 10–14 minutes so it never gets the chance to fall asleep:
- [cron-job.org](https://cron-job.org) or
  [UptimeRobot](https://uptimerobot.com) — both free. Create an
  account, add a new monitor/cron job pointed at
  `https://tajuddinahmedbadol.onrender.com`, set the interval to
  10–14 minutes, save. That's it.

**Permanent fix (costs money):** upgrading the Render web service to
its cheapest paid tier removes both the spin-down delay and the
ephemeral-filesystem problem at once, since paid instances stay
running and support persistent disks.

## Stats strip redesign
The "2+ / 2+ / 5+ / 60%" box now has a colored accent bar and glow
across the top of each cell (teal, violet, green, amber in turn), the
number colors match, and each cell lifts slightly on hover — no
longer four identical flat boxes.

## Everything else, unchanged
Edit Profile, Change Password, Add/Delete Project, the glowing hero
name, the mobile layout fix — all still there, untouched by this
update.

## Files in this package
```
app.py
storage.py                      (new — database-backed persistence)
requirements.txt                (now includes psycopg2-binary + gunicorn)
data/profile.json
data/projects.json
templates/ (all pages)
static/css/style.css
static/js/script.js
static/img/profile.jpg
```
