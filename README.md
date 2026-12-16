# ENPO Oran — University Management System (Odoo 18 + OpenEduCat)

University management, student governance, and career platform built on **Odoo 18.0** and **OpenEduCat** for **École Nationale Polytechnique d'Oran — Maurice Audin (ENPO)**.

![ENPO Oran Landing Page](docs/screenshots/01_landing_hero.png)

## Documentation

- **[Visual Workflows & Screenshots](docs/workflows.md)** — Walkthroughs with live screenshots for the Landing Page, Student Portal, Company Portal, Elections, Problem Reporting, Timetable, Exams, and Admin/Tutor Backend.
- **[Admin Dashboard & Role Accounts](docs/admin_roles.md)** — Full role matrix, credentials, permissions, and screenshots for System Admin, Back Office Admin, HOD/Faculty, Librarian, Student, and Company accounts.
- **[Modular Architecture & Data Models](docs/modules.md)** — Full inventory of the 15 OpenEduCat & custom ENPO modules, dependency graph, and entity-relationship diagram.
- **[Technical Architecture (10,000+ Users)](docs/architecture.md)** — Production scaling guide with Nginx reverse proxy config, WebSocket routing, Odoo multi-worker tuning, PgBouncer pooling, and Redis.
- **[AI Agent Tools API](docs/ai_agent_api.md)** — JSON REST endpoints for an AI student companion (profile, grades, timetable, jobs, apply, vote, store, problems) identified by `student_numeric_id`.

---

## Key Features

- **ENPO Academic Structure**: 5 Engineering Departments (`GIMA`, `GE`, `GM`, `GP`, `CPST`), Specialties, Batches, Admissions, Timetable (`op.session`), and Exams (`op.exam`, `op.result.line`).
- **Student Governance (`openeducat_student_election`)**: Head of Department (`head_id`), 3-tier student elections (Head of Class, Head of Promo, Head of All School Students), and hierarchical problem escalation.
- **Career Hub, Gamification & Store (`openeducat_student_jobs`)**:
  - **Company Portal**: Admin-validated partner companies (`private`, `public`, `association`, `ngo`, `civic`) post side jobs by **Project Type** (`paid`, `associative`, `civil`, `charity`) with photos, schedules, `max_candidates` (auto-closing when full), and Campus Points rewards.
  - **Student Portal**: Full-height sidebar dashboard with Numeric ID, auto-attached CV (with upload modal), Timetable Conflict Warnings, Weekly Timetable Calendar, Exam Grades, Campus Points, **Reward Store / My Benefits**, and **Ideas & Feedback** voting.
- **Interactive Campus Kiosk (`born`)**: Bilingual (`EN` / `FR`) touch-friendly kiosk (`/born`) per department with weekly timetable calendar, jobs & volunteer offers (with virtual keyboard), numeric-ID election voting, and campus map.
- **AI Agent Companion API**: JSON REST endpoints (`/api/v1/student/...`) for AI assistants to query grades/timetable/jobs, apply, vote, redeem rewards, and propose/vote on ideas using `student_numeric_id`.

---

## Quick Start (Local Docker)

```bash
docker compose up -d
```

- **Website / ENPO Landing**: [http://localhost:8069/](http://localhost:8069/)
- **Odoo Admin Backend**: [http://localhost:8069/odoo](http://localhost:8069/odoo)

### Demo Accounts (`openeducat_demo`)

| Role | Login | Password | Portal / Entry |
| :--- | :--- | :--- | :--- |
| **System Administrator** | `admin` | `admin` | [Odoo Backend](http://localhost:8069/odoo) |
| **Back Office Super Admin** | `backofficeadmin@openeducat.com` | `backofficeadmin` | [Odoo Backend](http://localhost:8069/odoo) |
| **Back Office Registrar** | `backoffice@openeducat.com` | `backoffice` | [Odoo Backend](http://localhost:8069/odoo) |
| **HOD (GIMA) & Faculty / Tutor** | `faculty@openeducat.com` | `faculty` | [Odoo Backend](http://localhost:8069/odoo) |
| **Librarian** | `librarian@openeducat.com` | `librarian` | [Library Backend](http://localhost:8069/odoo) |
| **Student (ENPO ING-3 IA, Head of Class)** | `student@openeducat.com` | `student` | [Student Portal](http://localhost:8069/campus/profile) |
| **Partner Company (Oran Tech Hub)** | `company@orantechhub.dz` | `company` | [Company Portal](http://localhost:8069/campus/company) |

### Upgrade Modules & Run Tests

```bash
# Upgrade custom modules
docker exec -it openeducat-odoo odoo -u openeducat_student_election,openeducat_student_jobs -d openeducat_demo --stop-after-init
docker restart openeducat-odoo

# Run automated tests
docker exec -it openeducat-odoo odoo -i openeducat_core,openeducat_student_election,openeducat_student_jobs -d test_db --test-enable --stop-after-init
```


## Telegram AI Agent (Ollama `gemma4-7b`)

A local AI Student Companion running on **Telegram** and powered by **Ollama (`gemma4-7b`)**, connected to Odoo via [docs/ai_agent_api.md](docs/ai_agent_api.md):

- **Files**: [agent/bot.py](agent/bot.py), [agent/requirements.txt](agent/requirements.txt), [agent/README.md](agent/README.md).
- **Flow**: Send `/start` → enter your University Student ID (`student_numeric_id`) → receive the list of all 12 capabilities (profile & points, timetable, grades, matching side jobs, apply to jobs, elections & voting, store & rewards, problem reporting) → chat naturally or reply with list numbers (`1`, `3`, etc.).

### Quick Start
```bash
ollama pull gemma4-7b
pip install -r agent/requirements.txt
export TELEGRAM_BOT_TOKEN="your-telegram-bot-token"
python3 agent/bot.py
```

### Screenshots
![Telegram AI Agent - Screenshot 1](docs/screenshots/screenshot_2026-12-16_00-18-52.png)
![Telegram AI Agent - Screenshot 2](docs/screenshots/screenshot_2026-12-16_00-19-20.png)
![Telegram AI Agent - Screenshot 3](docs/screenshots/screenshot_2026-12-16_00-19-42.png)
![Telegram AI Agent - Screenshot 4](docs/screenshots/screenshot_2026-12-16_00-19-50.png)
