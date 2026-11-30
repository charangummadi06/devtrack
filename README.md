# DevTrack – Student Project Management System

[![CI](https://github.com/charangummadi06/devtrack/actions/workflows/ci.yml/badge.svg)](https://github.com/charangummadi06/devtrack/actions/workflows/ci.yml)

A web application that helps students plan and track their projects, manage teammates and link GitHub repositories, all from one dashboard. Built as a 5th-semester B.E. Computer Science DevOps mini-project.

**Live demo:** https://devtrack-fox1.onrender.com

**Demo login:** `demo@devtrack.com` / `demo1234`

> The demo runs on a free Render instance. It may take about a minute to wake up on the first visit, and its data resets whenever the service restarts.

## Screenshots

| Dashboard | Project details |
|---|---|
| ![Dashboard](docs/screenshots/dashboard.png) | ![Project details](docs/screenshots/project-details.png) |

| GitHub Actions pipeline | Docker container |
|---|---|
| ![CI pipeline](docs/screenshots/ci-pipeline.png) | ![Docker](docs/screenshots/docker.png) |

## Features

- **Authentication:** student registration, login and logout, with hashed passwords and session management.
- **Dashboard:** total, active and completed project counts, team size, project progress overview and recent activity.
- **Project management:** create, edit, delete and view projects with a description, deadline, priority, status and progress.
- **Team management:** add team members, assign them to projects and see each member's assigned projects.
- **GitHub repositories:** link a repository URL and branch to a project, view repository names and open them with one click.
- **Activity tracking:** project creation, updates, member changes, status changes and completion are logged automatically.
- **Profile:** edit your details and see the projects you created and joined.
- **Validation:** server-side checks on all forms, including email format, password length and GitHub URL format.

## Tech stack

| Layer | Technology |
|---|---|
| Frontend | HTML, CSS, JavaScript, Bootstrap 5 |
| Backend | Python, Flask |
| Database | SQLite |
| Testing | PyTest |
| CI/CD | GitHub Actions |
| Containers | Docker, Gunicorn |
| Hosting | Render |

## Project structure

```
devtrack/
├── app.py                  # Flask routes and application logic
├── database.py             # SQLite schema, helpers and sample data
├── test_app.py             # PyTest test suite
├── requirements.txt
├── Dockerfile
├── .dockerignore
├── .github/workflows/ci.yml
├── templates/              # Jinja2 HTML templates
└── static/
    ├── css/style.css
    └── js/main.js
```

## Run locally

Requires Python 3.9 or newer.

```bash
git clone https://github.com/charangummadi06/devtrack.git
cd devtrack
python -m venv venv

# Windows
venv\Scripts\activate
# macOS / Linux
source venv/bin/activate

pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5000 and log in with the demo account. The SQLite database (`devtrack.db`) is created and filled with sample data on first run.

## Run with Docker

```bash
docker build -t devtrack .
docker run -p 5000:5000 devtrack
```

Open http://localhost:5000. To set your own session secret, add `-e SECRET_KEY=your-secret-here` to the `docker run` command.

## Run the tests

```bash
pip install pytest
pytest -v
```

The tests use a temporary database, so they never touch your local data.

## DevOps pipeline

1. **Source control:** code lives on GitHub, with changes made on feature branches and merged through pull requests.
2. **Continuous integration:** on every push to `main` and every pull request, GitHub Actions installs the dependencies and runs the PyTest suite.
3. **Containerisation:** the `Dockerfile` packages the app with Gunicorn as the production server.
4. **Deployment:** Render builds the Docker image from the `main` branch and redeploys automatically after each merge.

## Environment variables

| Variable | Purpose | Default |
|---|---|---|
| `SECRET_KEY` | Signs login sessions | Development value in `app.py` (set your own in production) |
| `PORT` | Port the container listens on (used on Render) | `5000` |

## Author

CD Chandan Gowda - 0363
Channakeshava K - 0397
Charan Gummadi - 0401
Charan Tej. V - 0404
Charanraj K.N - 0407
5CSE - 07
5th-semester B.E. Computer Science.