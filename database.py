import sqlite3, os
from werkzeug.security import generate_password_hash

DB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "devtrack.db")

def _conn():
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA foreign_keys = ON")
    return c

def query(sql, args=()):
    with _conn() as c:
        return c.execute(sql, args).fetchall()

def one(sql, args=()):
    r = query(sql, args)
    return r[0] if r else None

def execute(sql, args=()):
    c = _conn()
    with c:
        cur = c.execute(sql, args)
    last = cur.lastrowid
    c.close()
    return last

SCHEMA = """
CREATE TABLE IF NOT EXISTS users(
  id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, email TEXT UNIQUE NOT NULL,
  password_hash TEXT NOT NULL, bio TEXT DEFAULT '', created_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS projects(
  id INTEGER PRIMARY KEY AUTOINCREMENT, owner_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  title TEXT NOT NULL, description TEXT DEFAULT '', deadline TEXT, priority TEXT DEFAULT 'Medium',
  status TEXT DEFAULT 'Planning', progress INTEGER DEFAULT 0, repo_url TEXT DEFAULT '', branch TEXT DEFAULT 'main',
  created_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS members(
  id INTEGER PRIMARY KEY AUTOINCREMENT, owner_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  name TEXT NOT NULL, email TEXT NOT NULL, role TEXT DEFAULT 'Developer');
CREATE TABLE IF NOT EXISTS project_members(
  project_id INTEGER NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
  member_id INTEGER NOT NULL REFERENCES members(id) ON DELETE CASCADE,
  PRIMARY KEY(project_id, member_id));
CREATE TABLE IF NOT EXISTS activities(
  id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  project_id INTEGER, message TEXT NOT NULL, kind TEXT DEFAULT 'update', created_at TEXT DEFAULT CURRENT_TIMESTAMP);
"""

def init_db():
    c = _conn(); c.executescript(SCHEMA); c.commit(); c.close()
    if not one("SELECT id FROM users"):
        seed()

def seed():
    u = execute("INSERT INTO users(name,email,password_hash,bio) VALUES(?,?,?,?)",
        ("Aarav Sharma", "demo@devtrack.com", generate_password_hash("demo1234"),
         "5th-semester B.E. Computer Science student interested in DevOps and backend development."))
    team = [("Meera Nair","meera@college.edu","Frontend Developer"),("Rohan Gowda","rohan@college.edu","Backend Developer"),
            ("Ananya Rao","ananya@college.edu","UI/UX Designer"),("Karthik Iyer","karthik@college.edu","DevOps Engineer"),
            ("Sneha Patil","sneha@college.edu","QA Tester")]
    m = [execute("INSERT INTO members(owner_id,name,email,role) VALUES(?,?,?,?)", (u,)+t) for t in team]
    projs = [
      ("Smart Attendance System","Face-recognition based attendance tracking for classrooms.","2026-12-20","High","Active",65,"https://github.com/devtrack-demo/smart-attendance","main",[0,1,4]),
      ("Campus Event Portal","Web portal to publish and register for college events.","2026-12-05","Medium","Active",40,"https://github.com/devtrack-demo/event-portal","develop",[0,2]),
      ("Library Management App","Catalogue, issue and return tracking for the central library.","2026-10-30","Low","Completed",100,"https://github.com/devtrack-demo/library-app","main",[1,3]),
      ("CI/CD Pipeline Study","Mini research project comparing CI tools for student teams.","2027-01-15","Medium","Planning",10,"","main",[3]),
      ("Placement Tracker","Dashboard for tracking company drives and student applications.","2026-11-10","High","On Hold",30,"https://github.com/devtrack-demo/placement-tracker","main",[1,2])]
    for t,d,dl,pr,st,pg,url,br,mem in projs:
        p = execute("INSERT INTO projects(owner_id,title,description,deadline,priority,status,progress,repo_url,branch) VALUES(?,?,?,?,?,?,?,?,?)",
                    (u,t,d,dl,pr,st,pg,url,br))
        for i in mem: execute("INSERT INTO project_members VALUES(?,?)", (p, m[i]))
        execute("INSERT INTO activities(user_id,project_id,message,kind) VALUES(?,?,?,?)", (u,p,f'Created project "{t}"',"create"))
        if st == "Completed":
            execute("INSERT INTO activities(user_id,project_id,message,kind) VALUES(?,?,?,?)", (u,p,f'Completed project "{t}"',"complete"))
