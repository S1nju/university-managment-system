# Visual Workflows & Portals Guide

This guide walks through every actor's workflow in **ENPO Oran University Management System**: Public Visitors, Students, Elected Representatives, Partner Companies, and University Administrators / Tutors (HODs).

---

## 1. ENPO Oran Landing Page & Campus Map (`/`)

Presents the **National Polytechnic School of Oran — Maurice Audin (ENPO)**, its 5 engineering departments (`GIMA`, `GE`, `GM`, `GP`, `CPST`), academic specialties, and campus locations with an interactive OpenStreetMap embed.

![ENPO Oran Landing Hero](screenshots/01_landing_hero.png)

---

## 2. LinkedIn-Style Side Jobs Board (`/campus/jobs`)

Students browse university-approved side jobs filtered by their **Department**, **Specialty/Course**, and **Schedule Type**, with **Project Type** (`Paid`, `Associative`, `Civil`, `Charity`) and **Company Type** badges, real-time **Campus Points** badges, and **Timetable Conflict Warnings**.

![LinkedIn-Style Jobs Board](screenshots/03_jobs_board.png)

---

## 3. Student Portal (`/campus/profile`)

Accessible from the top-right user dropdown (**Student Name → Student Portal**). Features a full-height ENPO Blue sidebar (collapsible on mobile) with:

### Overview, Numeric ID & CV Upload
Students have a unique numeric ID (`20260001`) and can upload their CV/Resume, which is automatically attached to every job application.

![Student Portal Overview](screenshots/04_student_overview.png)

### Filtered Side Jobs & Timetable Conflict Warning
Jobs whose schedule overlaps with the student's OpenEduCat timetable (`op.session`) automatically display a red **Timetable Conflict Warning**.

![Student Side Jobs & Conflict Warning](screenshots/05_student_jobs.png)

### Campus Points, Reward Store & My Benefits
Completed jobs award Campus Points that students spend in the **Reward Store** (refurbished laptops, +1 exam bonus points, 24/7 GPU lab pass, ENPO hoodie). Redeemed items show a green **Redeemed** button and appear in **My Benefits**.

![University Reward Store](screenshots/06_student_store.png)

![My Redeemed Benefits](screenshots/07_student_benefits.png)

### Weekly Timetable Calendar & Exam Grades
Pulls live class sessions from `op.session` (`openeducat_timetable`) and official exam marks from `op.result.line` (`openeducat_exam`).

![Timetable Calendar](screenshots/08_student_timetable.png)

![Exam Grades](screenshots/09_student_grades.png)

### Student Elections & Problem Reporting
Eligible students vote in active **Head of Class**, **Head of Promo**, and **Head of All School Students** elections. Elected representatives can submit tiered problem reports that escalate to Promo Heads, School Head, and HODs.

![Student Elections](screenshots/10_student_elections.png)

![Representative Problem Reporting](screenshots/11_student_problems.png)

### Student Ideas & Campus Feedback
Students propose new campus ideas or feedback (`Idea / Proposal`, `Campus Feedback`, `Suggestion`) and upvote proposals from fellow ENPO students.

![Student Ideas & Campus Feedback](screenshots/15_student_ideas.png)

---

## 4. Partner Company Portal (`/campus/company`)

Accessible from the top-right user dropdown (**Company Name → Company Portal**). Validated companies post side jobs with photos, schedules, `max_candidates`, and `points_reward`, review candidates (Numeric ID + CV download), **Accept** candidates (auto-closing the job when `max_candidates` is reached), and click **Mark Done (+pts)** to award Campus Points to the student.

![Company Portal Overview](screenshots/12_company_overview.png)

![Company Posted Jobs](screenshots/13_company_jobs.png)

![Company Candidates Management](screenshots/14_company_candidates.png)

![Company Post Job with Project Type](screenshots/19_company_post_job.png)

---

## 5. Interactive Campus Kiosk (`born` — `/born`)

Bilingual (`EN` / `FR`) touch-friendly self-service kiosk for ENPO departments featuring weekly timetable calendars, available paid & volunteer jobs with on-screen virtual keyboard, numeric-ID election voting, and campus maps.

![Born Kiosk Language Selector](screenshots/16_born_kiosk.png)

![Born Kiosk Timetable Calendar](screenshots/17_born_timetable.png)

![Born Kiosk Jobs & Volunteer Offers](screenshots/18_born_jobs.png)

---

## 6. Admin, Tutor & HOD Backend (`/odoo`)

Administrators, Back Office staff, Faculty/Tutors, Librarians, and Heads of Department manage admissions, students, timetables, exams, elections, escalated problems, company validations, job department/specialty assignments, student ideas, and reward redemptions from the Odoo 18 backend (`/odoo` → **SIS**).

See **[Admin Dashboard & Role Accounts](admin_roles.md)** for all role credentials and screenshots.

![Admin Dashboard](screenshots/20_admin_dashboard.png)
