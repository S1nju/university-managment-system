# Modular Architecture & Data Model

The codebase in [src/](../src/) combines **OpenEduCat 18.0 Community** with two custom ENPO Oran modules: `openeducat_student_election` and `openeducat_student_jobs`.

---

## Module Dependency Graph

```mermaid
flowchart LR
    Core["openeducat_core\n(Students, Faculty, Departments, Courses, Batches)"]
    Timetable["openeducat_timetable\n(op.session)"]
    Exam["openeducat_exam\n(op.exam, op.result.line)"]
    Admission["openeducat_admission"]
    Attendance["openeducat_attendance"]
    Fees["openeducat_fees"]
    ERP["openeducat_erp\n(Metapackage)"]

    Election["openeducat_student_election\n(HOD, Elections, Tiered Problems)"]
    Jobs["openeducat_student_jobs\n(Companies, Side Jobs, Store, ENPO Portal)"]

    Core --> Timetable
    Core --> Exam
    Core --> Admission
    Core --> Attendance
    Core --> Fees
    Admission --> ERP
    Exam --> ERP
    Attendance --> ERP

    Core --> Election
    Core --> Jobs
    Election --> Jobs
    Timetable --> Jobs
    Exam --> Jobs
```

---

## Module Inventory

### Custom ENPO Modules

| Module | Purpose | Key Models |
| :--- | :--- | :--- |
| **`openeducat_student_election`** | Student governance, Head of Department (`head_id`), 3-tier elections (Class, Promo, School), and hierarchical problem reporting. | `op.department` (extended), `op.student.election`, `op.student.election.candidate`, `op.student.election.vote`, `op.student.problem` |
| **`openeducat_student_jobs`** | ENPO Oran landing page (`/`), LinkedIn-style job board (`/campus/jobs`), Student Portal (`/campus/profile`), Company Portal (`/campus/company`), Timetable conflict detection, Gamification & Reward Store. | `op.partner.company`, `op.student.job`, `op.student.job.profile`, `op.student.job.application`, `op.campus.reward`, `op.campus.reward.order`, `op.student` (extended) |

### OpenEduCat 18.0 Core & Suite Modules

| Module | Purpose |
| :--- | :--- |
| `openeducat_core` | Base academic entities: `op.student`, `op.faculty`, `op.department`, `op.program`, `op.course`, `op.batch`, `op.subject`, `op.academic.year`, `op.academic.term`. |
| `openeducat_admission` | Student admission applications, review, and enrollment into courses/batches. |
| `openeducat_timetable` | Weekly class sessions (`op.session`), timings (`op.timing`), and faculty/classroom schedules. |
| `openeducat_exam` | Exam sessions (`op.exam.session`), exams (`op.exam`), marksheets, and student grades (`op.result.line`). |
| `openeducat_attendance` | Attendance registers, sheets, and per-session student attendance lines. |
| `openeducat_assignment` | Coursework assignments and student submissions. |
| `openeducat_classroom` | Physical classrooms and capacity management. |
| `openeducat_facility` | Campus facilities and infrastructure allocation. |
| `openeducat_fees` | Tuition fee terms, invoices, and student payment tracking. |
| `openeducat_library` | Library media catalog, cards, and book lending movements. |
| `openeducat_parent` | Parent profiles and student-parent portal links. |
| `openeducat_activity` | Extracurricular student activity logs. |
| `openeducat_erp` | Unified OpenEduCat ERP metapackage. |
| `theme_web_openeducat` | Base OpenEduCat website theme assets. |

---

## Core Custom Data Model (ERD)

```mermaid
erDiagram
    OP_DEPARTMENT ||--o{ OP_COURSE : contains
    OP_DEPARTMENT }o--|| OP_FACULTY : "head_id (HOD)"
    OP_COURSE ||--o{ OP_BATCH : has
    OP_STUDENT ||--o{ OP_STUDENT_COURSE : enrolls
    OP_BATCH ||--o{ OP_STUDENT_COURSE : groups

    OP_STUDENT_ELECTION ||--o{ OP_STUDENT_ELECTION_CANDIDATE : lists
    OP_STUDENT_ELECTION ||--o{ OP_STUDENT_ELECTION_VOTE : collects
    OP_STUDENT ||--o{ OP_STUDENT_PROBLEM : reports

    OP_PARTNER_COMPANY ||--o{ OP_STUDENT_JOB : posts
    OP_STUDENT_JOB ||--o{ OP_STUDENT_JOB_APPLICATION : receives
    OP_STUDENT ||--o{ OP_STUDENT_JOB_APPLICATION : submits
    OP_STUDENT ||--o{ OP_CAMPUS_REWARD_ORDER : redeems
    OP_CAMPUS_REWARD ||--o{ OP_CAMPUS_REWARD_ORDER : fulfills
```
