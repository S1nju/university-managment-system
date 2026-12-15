# OpenEduCat ERP & Student Governance (Odoo 18.0)

University & school management system built on **OpenEduCat 18.0** with a custom **Student Election & Governance** module (`openeducat_student_election`).

## Modules

Located in [src/](src/):

- **OpenEduCat Core & Suite (`openeducat_*`, `theme_web_openeducat`)**:
  - Students (`op.student`), Faculties (`op.faculty`), Departments (`op.department`), Programs (`op.program`), Courses / Promos (`op.course`), Batches / Classes (`op.batch`), Subjects (`op.subject`).
  - Admissions, Attendance, Assignments, Classroom, Exams, Facility, Fees, Library, Parents, Timetable, and Website Theme.
- **Student Election & Governance (`openeducat_student_election`)**:
  - **Head of Department (`head_id`)** on `op.department`.
  - **Student Elections (`op.student.election`)** for three levels:
    1. **Head of Class** (`op.batch`)
    2. **Head of Promo** (`op.course`)
    3. **Head of All School Students**
  - **Student Profile Integration**: Active elections appear on the student profile (`op.student`) so eligible students can vote directly.
  - **Tiered Problem Reporting (`op.student.problem`)**: Elected representatives can report problems that automatically route to higher-level representatives, the Head of Department, and Administrators based on level.

## Local Setup

### Requirements
- Docker and Docker Compose

### Start Locally
```bash
docker compose up -d
```

- Web interface: [http://localhost:8069](http://localhost:8069)
- Containers: `openeducat-odoo` and `openeducat-db` (project `openeducat-erp`).

*(If you have another Odoo/Postgres stack running on ports `8069` or `5432`, update the host port mappings in `docker-compose.yml` before starting.)*

### Install / Upgrade Modules via CLI
```bash
docker exec -it openeducat-odoo odoo -i openeducat_erp,openeducat_student_election -d odoo --stop-after-init
docker restart openeducat-odoo
```

### Run Tests
```bash
docker exec -it openeducat-odoo odoo -i openeducat_core,openeducat_student_election -d test_db --test-enable --stop-after-init
```
