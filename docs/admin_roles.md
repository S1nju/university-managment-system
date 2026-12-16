# Admin Dashboard & Role Accounts (`openeducat_demo`)

This guide lists every **Administrator, Staff, Student, and Company** role in the **ENPO Oran University Management System**, their verified demo credentials, permissions, and live Odoo 18 backend screenshots.

---

## Demo Accounts Directory

| Role | Login | Password | Security Groups / Access | Entry Point |
| :--- | :--- | :--- | :--- | :--- |
| **System Administrator** | `admin` | `admin` | `base.group_system`, `group_op_back_office_admin`, `group_op_faculty` | [Odoo Backend](/odoo) |
| **Back Office Super Admin** | `backofficeadmin@openeducat.com` | `backofficeadmin` | `base.group_system`, `group_op_back_office_admin`, `group_op_faculty` | [Odoo Backend](/odoo) |
| **Back Office Registrar** | `backoffice@openeducat.com` | `backoffice` | `group_op_back_office_admin`, `group_op_faculty` | [Odoo Backend](/odoo) |
| **HOD (GIMA) & Faculty / Tutor** | `faculty@openeducat.com` | `faculty` | `openeducat_core.group_op_faculty` (William D Mitchell) | [Odoo Backend](/odoo) |
| **Librarian** | `librarian@openeducat.com` | `librarian` | `openeducat_library` Media & Circulation (Parth) | [Library App](/odoo) |
| **Student & Head of Class** | `student@openeducat.com` | `student` | Portal Student (`20260001` — Harir Mahmoud) | [Student Portal](/campus/profile) |
| **Partner Company** | `company@orantechhub.dz` | `company` | Portal Company (`Oran Tech Hub HR`) | [Company Portal](/campus/company) |

---

## 1. System & Back Office Admin Dashboard

Administrators and Back Office staff (`admin`, `backofficeadmin@openeducat.com`, `backoffice@openeducat.com`) have full access to **SIS**, **Campus Jobs & Hub**, **Student Governance**, and **Born Kiosk** management:
- Validate partner companies (`private`, `public`, `association`, `ngo`, `civic`) and approve/assign side jobs (`paid`, `associative`, `civil`, `charity`) to ENPO departments and specialties.
- Manage **University Reward Store** items and **Student Ideas & Campus Feedback**.

![Admin Side Jobs & Campus Hub Dashboard](screenshots/20_admin_dashboard.png)

![Admin Student Ideas & Feedback Management](screenshots/21_admin_campus_hub.png)

---

## 2. Student Governance, Elections & Escalated Problems

Admins and Heads of Department review tiered problem reports submitted by elected student representatives (**Head of Class**, **Head of Promo**, **Head of All School Students**) and manage active university elections.

![Admin Reported Problems & Governance](screenshots/22_admin_elections_problems.png)

---

## 3. Head of Department (HOD) & Faculty / Tutor

Faculty and Heads of Department (`faculty@openeducat.com` — William D Mitchell, HOD of `GIMA`) manage department structures, courses, timetables (`op.session`), exams, and escalated department problems.

![HOD & Faculty Departments View](screenshots/23_hod_faculty_dashboard.png)

---

## 4. Librarian

Librarians (`librarian@openeducat.com` — Parth) manage the university library catalog, media types, ISBN records, library cards, and book movements.

![Librarian Media Catalog](screenshots/24_librarian_dashboard.png)
