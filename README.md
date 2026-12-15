# Mahara School Odoo

School and training center management module for Odoo 18.0.
## Overview

The **Mahara School Odoo Suite** (`school_management_dz`) is an enterprise modular school and training center management system engineered for Odoo 18.0 and tailored for Algerian establishments:

- **Multi-Branch Data Scoping**: Complete physical campus isolation via `school.center` with branch-level record rules and purchase limits.
- **Course Catalog & Admissions**: PJAX filtering, course FAQs, marketing price proposals with finance approval gating, and multi-step online student registration.
- **Cashier Register & Reconciliation**: Reception Daily Cash Reports with line-level discounts, mandatory justifications, and branch accountant invoice/payment reconciliation.
- **Smart Scheduling & Attendance**: Classroom collision checks, substitute tutor assignments, and a fullscreen 100dvh QR barcode scanner for instant check-in.
- **Pedagogy & Competency Mastery**: Quizzes, auto-grading, student report cards, and topic mastery progression tracking.
- **Multi-Provider WhatsApp Hub**: Meta Cloud API & Custom HTTP Gateways, non-blocking asynchronous event dispatches, dedicated retry cron, and live console (`/school/whatsapp/web`).
- **Interactive OWL Dashboards**: Executive KPI suite with subject/grade BI heatmaps, plus specialized dashboards for tutors, receptionists, and accountants.

## Modular Architecture

The codebase is structured into focused, decoupled sub-modules coordinated by the metapackage:

1. **`school_core`**: Foundational domain models (centers, academic terms, classrooms, courses, categories, groups, students, parents, and canonical Algerian phone normalization tools).
2. **`school_admission`**: CRM lead pipeline synchronization, course registrations, coupons, payment methods, and daily cash reception reports with accountant reconciliation.
3. **`school_pedagogy`**: Course schedules, session generation, substitute tutors, QR attendance tracking, quizzes, grading, and competency mastery.
4. **`school_whatsapp`**: WhatsApp messaging hub, live console, webhook routing, template mappings, and non-blocking asynchronous notification dispatch worker.
5. **`school_portal`**: Public website catalog, online student registration wizard, parent & student portal, and multi-role OWL dashboards.
6. **`school_management_dz`**: Unified metapackage bundling the entire suite.

## Documentation

- [UML class diagram](file:///home/amine/mahara-school-odoo/src/school_management_dz/docs/uml.md): Model structures, attributes, and relationships.
- [Database ERD](file:///home/amine/mahara-school-odoo/src/school_management_dz/docs/erd.md): Relational schema, field types, and foreign keys.
- [RBAC security matrix](file:///home/amine/mahara-school-odoo/src/school_management_dz/docs/rbac.md): 17 system roles, model CRUD permissions, and branch scoping rules.
- [System architecture](file:///home/amine/mahara-school-odoo/src/school_management_dz/docs/architecture.md): Modular package layers, edge proxy, async queues, and database engines.
- [Sequence diagrams](file:///home/amine/mahara-school-odoo/src/school_management_dz/docs/sequence_diagrams.md): Enrollment, QR attendance, CRM sync, WhatsApp delivery, pricing, and cash reconciliation.
- [State diagrams](file:///home/amine/mahara-school-odoo/src/school_management_dz/docs/state_diagrams.md): Registration, cash reports, pricing proposals, and WhatsApp message lifecycles.
- [Use case diagrams](file:///home/amine/mahara-school-odoo/src/school_management_dz/docs/use_cases.md): Functional packages and role actor interactions.
- [BPMN workflows (English)](file:///home/amine/mahara-school-odoo/src/school_management_dz/docs/bpmn.md) and [BPMN workflows (Arabic)](file:///home/amine/mahara-school-odoo/src/school_management_dz/docs/bpmn_ar.md): Role swimlanes and business process flows.

## Local setup

### Requirements
- Docker and Docker Compose

### Initial start
```bash
docker-compose build
docker-compose up -d
```

Web interface: [http://localhost:8069](http://localhost:8069)

### Restart after Python changes
```bash
docker container restart mahara-school-odoo
```

### Module upgrade via CLI
```bash
docker exec -it mahara-school-odoo odoo -u school_management_dz -d odoo --stop-after-init
```
