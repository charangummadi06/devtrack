import os, re
from datetime import date
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash, abort
from werkzeug.security import generate_password_hash, check_password_hash
import database as db

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "devtrack-dev-secret-change-me")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
REPO_RE = re.compile(r"^https://github\.com/([\w.-]+/[\w.-]+)$")
STATUSES = ["Planning", "Active", "On Hold", "Completed"]
PRIORITIES = ["Low", "Medium", "High"]
KIND_ICON = {"create": "plus-circle", "update": "pencil", "member": "person-plus", "status": "arrow-repeat",
             "complete": "check-circle", "repo": "github", "delete": "trash"}

def login_required(f):
    @wraps(f)
    def w(*a, **k):
        if "uid" not in session:
            flash("Please log in to continue.", "warning")
            return redirect(url_for("login"))
        return f(*a, **k)
    return w

def uid(): return session["uid"]

def log(pid, msg, kind="update"):
    db.execute("INSERT INTO activities(user_id,project_id,message,kind) VALUES(?,?,?,?)", (uid(), pid, msg, kind))

def own(pid):
    p = db.one("SELECT * FROM projects WHERE id=? AND owner_id=?", (pid, uid()))
    if not p: abort(404)
    return p

PROJ_SQL = """SELECT p.*, (SELECT COUNT(*) FROM project_members pm WHERE pm.project_id=p.id) AS member_count
              FROM projects p WHERE p.owner_id=? """

@app.context_processor
def inject():
    return dict(statuses=STATUSES, priorities=PRIORITIES, kind_icon=KIND_ICON, today=date.today().isoformat(),
                repo_name=lambda u: (REPO_RE.match(u or "") or [None, u])[1],
                user=db.one("SELECT * FROM users WHERE id=?", (session["uid"],)) if "uid" in session else None)

@app.errorhandler(404)
def nf(e): return render_template("base.html", error404=True), 404

# ---------- auth ----------
@app.route("/")
def index(): return redirect(url_for("dashboard" if "uid" in session else "login"))

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        n, e, pw, pw2 = (request.form.get(k, "").strip() for k in ("name", "email", "password", "confirm"))
        e = e.lower(); err = []
        if len(n) < 2: err.append("Enter your full name.")
        if not EMAIL_RE.match(e): err.append("Enter a valid email address.")
        elif db.one("SELECT id FROM users WHERE email=?", (e,)): err.append("That email is already registered.")
        if len(pw) < 8: err.append("Password must be at least 8 characters.")
        if pw != pw2: err.append("Passwords do not match.")
        if not err:
            session["uid"] = db.execute("INSERT INTO users(name,email,password_hash) VALUES(?,?,?)", (n, e, generate_password_hash(pw)))
            flash(f"Welcome to DevTrack, {n}!", "success")
            return redirect(url_for("dashboard"))
        for m in err: flash(m, "danger")
    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        u = db.one("SELECT * FROM users WHERE email=?", (request.form.get("email", "").strip().lower(),))
        if u and check_password_hash(u["password_hash"], request.form.get("password", "")):
            session.clear(); session["uid"] = u["id"]
            return redirect(url_for("dashboard"))
        flash("Incorrect email or password.", "danger")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear(); flash("You have been logged out.", "success")
    return redirect(url_for("login"))

# ---------- dashboard ----------
@app.route("/dashboard")
@login_required
def dashboard():
    ps = db.query(PROJ_SQL + "ORDER BY p.created_at DESC, p.id DESC", (uid(),))
    stats = dict(total=len(ps), active=sum(p["status"] == "Active" for p in ps),
                 done=sum(p["status"] == "Completed" for p in ps),
                 members=db.one("SELECT COUNT(*) c FROM members WHERE owner_id=?", (uid(),))["c"])
    acts = db.query("SELECT * FROM activities WHERE user_id=? ORDER BY id DESC LIMIT 6", (uid(),))
    return render_template("dashboard.html", stats=stats, projects=ps[:6], acts=acts, page="dashboard")

# ---------- projects ----------
@app.route("/projects")
@login_required
def projects():
    st, q = request.args.get("status", ""), request.args.get("q", "").strip()
    sql, args = PROJ_SQL, [uid()]
    if st in STATUSES: sql += "AND p.status=? "; args.append(st)
    if q: sql += "AND p.title LIKE ? "; args.append(f"%{q}%")
    return render_template("projects.html", projects=db.query(sql + "ORDER BY p.id DESC", args), st=st, q=q, page="projects")

def read_project():
    f = request.form
    d = dict(title=f.get("title", "").strip(), description=f.get("description", "").strip(), deadline=f.get("deadline", ""),
             priority=f.get("priority"), status=f.get("status"), progress=f.get("progress", "0"),
             repo_url=f.get("repo_url", "").strip().rstrip("/"), branch=f.get("branch", "").strip() or "main")
    err = []
    if len(d["title"]) < 3: err.append("Title must be at least 3 characters.")
    if d["priority"] not in PRIORITIES: err.append("Choose a priority.")
    if d["status"] not in STATUSES: err.append("Choose a status.")
    try: d["progress"] = max(0, min(100, int(d["progress"])))
    except ValueError: err.append("Progress must be a number between 0 and 100.")
    if not d["deadline"]: err.append("Set a deadline.")
    if d["repo_url"] and not REPO_RE.match(d["repo_url"]): err.append("Repository must look like https://github.com/owner/repo.")
    if d["status"] == "Completed": d["progress"] = 100
    return d, err

@app.route("/projects/new", methods=["GET", "POST"])
@login_required
def project_new():
    p = {"status": "Planning", "priority": "Medium", "progress": 0, "branch": "main"}
    if request.method == "POST":
        p, err = read_project()
        if not err:
            pid = db.execute("INSERT INTO projects(owner_id,title,description,deadline,priority,status,progress,repo_url,branch) VALUES(?,?,?,?,?,?,?,?,?)",
                (uid(), p["title"], p["description"], p["deadline"], p["priority"], p["status"], p["progress"], p["repo_url"], p["branch"]))
            log(pid, f'Created project "{p["title"]}"', "create")
            flash("Project created.", "success")
            return redirect(url_for("project_detail", pid=pid))
        for m in err: flash(m, "danger")
    return render_template("project_form.html", p=p, edit=False, page="new")

@app.route("/projects/<int:pid>/edit", methods=["GET", "POST"])
@login_required
def project_edit(pid):
    old = own(pid); p = old
    if request.method == "POST":
        p, err = read_project()
        if not err:
            db.execute("UPDATE projects SET title=?,description=?,deadline=?,priority=?,status=?,progress=?,repo_url=?,branch=? WHERE id=?",
                (p["title"], p["description"], p["deadline"], p["priority"], p["status"], p["progress"], p["repo_url"], p["branch"], pid))
            log(pid, f'Updated project "{p["title"]}"')
            if p["status"] != old["status"]:
                log(pid, f'Status of "{p["title"]}" changed to {p["status"]}', "complete" if p["status"] == "Completed" else "status")
            flash("Project updated.", "success")
            return redirect(url_for("project_detail", pid=pid))
        for m in err: flash(m, "danger")
    return render_template("project_form.html", p=p, edit=True, pid=pid, page="projects")

@app.route("/projects/<int:pid>")
@login_required
def project_detail(pid):
    p = own(pid)
    mem = db.query("SELECT m.* FROM members m JOIN project_members pm ON pm.member_id=m.id WHERE pm.project_id=?", (pid,))
    avail = db.query("SELECT * FROM members WHERE owner_id=? AND id NOT IN (SELECT member_id FROM project_members WHERE project_id=?)", (uid(), pid))
    acts = db.query("SELECT * FROM activities WHERE project_id=? ORDER BY id DESC LIMIT 8", (pid,))
    return render_template("project_detail.html", p=p, mem=mem, avail=avail, acts=acts, page="projects")

@app.post("/projects/<int:pid>/delete")
@login_required
def project_delete(pid):
    p = own(pid)
    db.execute("DELETE FROM projects WHERE id=?", (pid,))
    log(None, f'Deleted project "{p["title"]}"', "delete")
    flash("Project deleted.", "success")
    return redirect(url_for("projects"))

@app.post("/projects/<int:pid>/status")
@login_required
def project_status(pid):
    p, s = own(pid), request.form.get("status")
    if s in STATUSES and s != p["status"]:
        db.execute("UPDATE projects SET status=?, progress=? WHERE id=?", (s, 100 if s == "Completed" else p["progress"], pid))
        log(pid, f'Status of "{p["title"]}" changed to {s}', "complete" if s == "Completed" else "status")
        flash(f"Status updated to {s}.", "success")
    return redirect(url_for("project_detail", pid=pid))

@app.post("/projects/<int:pid>/members/add")
@login_required
def project_member_add(pid):
    p = own(pid)
    m = db.one("SELECT * FROM members WHERE id=? AND owner_id=?", (request.form.get("member_id", type=int), uid()))
    if not m: flash("Choose a team member to assign.", "danger")
    elif not db.one("SELECT 1 FROM project_members WHERE project_id=? AND member_id=?", (pid, m["id"])):
        db.execute("INSERT INTO project_members VALUES(?,?)", (pid, m["id"]))
        log(pid, f'Added {m["name"]} to "{p["title"]}"', "member")
        flash(f'{m["name"]} assigned.', "success")
    return redirect(url_for("project_detail", pid=pid))

@app.post("/projects/<int:pid>/members/<int:mid>/remove")
@login_required
def project_member_remove(pid, mid):
    p = own(pid)
    m = db.one("SELECT * FROM members WHERE id=? AND owner_id=?", (mid, uid()))
    if m:
        db.execute("DELETE FROM project_members WHERE project_id=? AND member_id=?", (pid, mid))
        log(pid, f'Removed {m["name"]} from "{p["title"]}"', "member")
        flash(f'{m["name"]} removed from project.', "success")
    return redirect(url_for("project_detail", pid=pid))

@app.post("/projects/<int:pid>/repo")
@login_required
def project_repo(pid):
    p = own(pid)
    url, br = request.form.get("repo_url", "").strip().rstrip("/"), request.form.get("branch", "").strip() or "main"
    if url and not REPO_RE.match(url):
        flash("Repository must look like https://github.com/owner/repo.", "danger")
    else:
        db.execute("UPDATE projects SET repo_url=?, branch=? WHERE id=?", (url, br, pid))
        log(pid, f'Updated repository for "{p["title"]}"', "repo")
        flash("Repository saved.", "success")
    return redirect(request.form.get("next") or url_for("project_detail", pid=pid))

# ---------- team ----------
@app.route("/team", methods=["GET", "POST"])
@login_required
def team():
    if request.method == "POST":
        n, e, r = (request.form.get(k, "").strip() for k in ("name", "email", "role"))
        if len(n) < 2 or not EMAIL_RE.match(e.lower()): flash("Enter a name and a valid email.", "danger")
        elif db.one("SELECT 1 FROM members WHERE owner_id=? AND email=?", (uid(), e.lower())): flash("That member is already on your team.", "danger")
        else:
            db.execute("INSERT INTO members(owner_id,name,email,role) VALUES(?,?,?,?)", (uid(), n, e.lower(), r or "Developer"))
            log(None, f"Added {n} to your team", "member"); flash(f"{n} added to your team.", "success")
        return redirect(url_for("team"))
    ms = db.query("""SELECT m.*, GROUP_CONCAT(p.id||'::'||p.title, '||') AS projs FROM members m
        LEFT JOIN project_members pm ON pm.member_id=m.id LEFT JOIN projects p ON p.id=pm.project_id
        WHERE m.owner_id=? GROUP BY m.id ORDER BY m.name""", (uid(),))
    ms = [dict(m, projs=[x.split("::", 1) for x in m["projs"].split("||")] if m["projs"] else []) for m in ms]
    return render_template("team.html", members=ms, page="team")

@app.post("/team/<int:mid>/delete")
@login_required
def team_delete(mid):
    m = db.one("SELECT * FROM members WHERE id=? AND owner_id=?", (mid, uid()))
    if m:
        db.execute("DELETE FROM members WHERE id=?", (mid,)); log(None, f"Removed {m['name']} from your team", "member")
        flash(f"{m['name']} removed.", "success")
    return redirect(url_for("team"))

# ---------- repos / activity / profile ----------
@app.route("/repos")
@login_required
def repos():
    return render_template("repos.html", projects=db.query(PROJ_SQL + "ORDER BY p.title", (uid(),)), page="repos")

@app.route("/activity")
@login_required
def activity():
    return render_template("activity.html", acts=db.query("SELECT * FROM activities WHERE user_id=? ORDER BY id DESC", (uid(),)), page="activity")

@app.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    if request.method == "POST":
        n, b = request.form.get("name", "").strip(), request.form.get("bio", "").strip()[:300]
        if len(n) < 2: flash("Enter your full name.", "danger")
        else: db.execute("UPDATE users SET name=?, bio=? WHERE id=?", (n, b, uid())); flash("Profile saved.", "success")
        return redirect(url_for("profile"))
    me = db.one("SELECT * FROM users WHERE id=?", (uid(),))
    created = db.query(PROJ_SQL + "ORDER BY p.id DESC", (uid(),))
    joined = db.query("""SELECT p.*, u.name AS owner FROM projects p JOIN users u ON u.id=p.owner_id
        JOIN members m ON m.owner_id=p.owner_id JOIN project_members pm ON pm.member_id=m.id AND pm.project_id=p.id
        WHERE m.email=? AND p.owner_id!=?""", (me["email"], uid()))
    return render_template("profile.html", created=created, joined=joined, page="profile")

db.init_db()
if __name__ == "__main__":
    app.run(debug=True)
