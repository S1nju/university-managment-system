# AI Agent Tools API (Student Companion)

A JSON REST API in [ai_agent_api.py](../src/openeducat_student_jobs/controllers/ai_agent_api.py) that lets an AI agent act on behalf of any student using their **Student Numeric ID** (`student_numeric_id`, e.g. `20260001`).

---

## Tool Discovery

- `GET /api/agent/tools` — Returns the full JSON manifest of available tools, HTTP methods, and request schemas.

---

## Endpoints

| Action | Method & Endpoint | Request Body (JSON) |
| :--- | :--- | :--- |
| **Get Student Profile & Points** | `GET /api/agent/student/<student_numeric_id>` | — |
| **Get Weekly Timetable** | `GET /api/agent/student/<student_numeric_id>/timetable` | — |
| **Get Exam Marks & Grades** | `GET /api/agent/student/<student_numeric_id>/grades` | — |
| **Get Matching Side Jobs** | `GET /api/agent/student/<student_numeric_id>/jobs` | — |
| **Apply to a Side Job** | `POST /api/agent/student/<student_numeric_id>/jobs/apply` | `{"job_id": 1, "motivation": "..."}` |
| **Get Job Applications** | `GET /api/agent/student/<student_numeric_id>/applications` | — |
| **Get Eligible Elections** | `GET /api/agent/student/<student_numeric_id>/elections` | — |
| **Vote in an Election** | `POST /api/agent/student/<student_numeric_id>/elections/vote` | `{"election_id": 1, "candidate_id": 2}` |
| **Get Store & Benefits** | `GET /api/agent/student/<student_numeric_id>/store` | — |
| **Redeem a Reward** | `POST /api/agent/student/<student_numeric_id>/store/redeem` | `{"reward_id": 3}` |
| **Get Problem Reports** | `GET /api/agent/student/<student_numeric_id>/problems` | — |
| **Report a Problem (Rep)** | `POST /api/agent/student/<student_numeric_id>/problems/report` | `{"name": "...", "category": "academic", "priority": "1", "description": "..."}` |

---

## Quick Example (`curl`)

```bash
# 1. Get student profile & points
curl http://localhost:8069/api/agent/student/20260001

# 2. Check exam grades
curl http://localhost:8069/api/agent/student/20260001/grades

# 3. Check matching jobs & timetable conflicts
curl http://localhost:8069/api/agent/student/20260001/jobs

# 4. Vote in an election
curl -X POST http://localhost:8069/api/agent/student/20260001/elections/vote \
  -H "Content-Type: application/json" \
  -d '{"election_id": 1, "candidate_id": 2}'
```
