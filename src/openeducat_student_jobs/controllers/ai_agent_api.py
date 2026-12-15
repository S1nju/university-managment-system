import json
from odoo import http
from odoo.http import request


class StudentAIAgentAPI(http.Controller):

    def _json(self, data, status=200):
        return request.make_response(
            json.dumps(data, default=str),
            status=status,
            headers=[('Content-Type', 'application/json')],
        )

    def _get_student_by_numeric_id(self, numeric_id):
        nid = str(numeric_id or '').strip()
        if not nid:
            return None
        return request.env['op.student'].sudo().search([
            '|',
            ('student_numeric_id', '=', nid),
            ('gr_no', '=', nid),
        ], limit=1)

    def _read_json_body(self):
        try:
            raw = request.httprequest.get_data(as_text=True) or '{}'
            return json.loads(raw)
        except Exception:
            return {}

    @http.route('/api/agent/tools', type='http', auth='public', methods=['GET'], csrf=False)
    def list_tools(self, **kwargs):
        return self._json({
            'ok': True,
            'service': 'ENPO Student AI Agent Tools API',
            'identification': 'student_numeric_id (e.g. 20260001)',
            'tools': [
                {'method': 'GET', 'path': '/api/agent/student/<student_numeric_id>', 'description': 'Get student profile, points, CV status, and ENPO enrollment'},
                {'method': 'GET', 'path': '/api/agent/student/<student_numeric_id>/timetable', 'description': 'Get weekly timetable sessions'},
                {'method': 'GET', 'path': '/api/agent/student/<student_numeric_id>/grades', 'description': 'Get exam marks and pass/fail results'},
                {'method': 'GET', 'path': '/api/agent/student/<student_numeric_id>/jobs', 'description': 'Get filtered side jobs with timetable conflict warnings'},
                {'method': 'POST', 'path': '/api/agent/student/<student_numeric_id>/jobs/apply', 'body': {'job_id': 'int', 'motivation': 'str'}, 'description': 'Apply to a side job (auto-attaches student CV)'},
                {'method': 'GET', 'path': '/api/agent/student/<student_numeric_id>/applications', 'description': 'Get student job applications and statuses'},
                {'method': 'GET', 'path': '/api/agent/student/<student_numeric_id>/elections', 'description': 'Get eligible active elections and candidates'},
                {'method': 'POST', 'path': '/api/agent/student/<student_numeric_id>/elections/vote', 'body': {'election_id': 'int', 'candidate_id': 'int'}, 'description': 'Cast a vote in an active election'},
                {'method': 'GET', 'path': '/api/agent/student/<student_numeric_id>/store', 'description': 'Get Campus Points, available rewards, and redeemed benefits'},
                {'method': 'POST', 'path': '/api/agent/student/<student_numeric_id>/store/redeem', 'body': {'reward_id': 'int'}, 'description': 'Redeem a reward item with Campus Points'},
                {'method': 'GET', 'path': '/api/agent/student/<student_numeric_id>/problems', 'description': 'Get problem reports visible to this student'},
                {'method': 'POST', 'path': '/api/agent/student/<student_numeric_id>/problems/report', 'body': {'name': 'str', 'category': 'str', 'priority': 'str', 'description': 'str'}, 'description': 'Submit a problem report (elected representatives only)'},
            ],
        })

    @http.route('/api/agent/student/<string:numeric_id>', type='http', auth='public', methods=['GET'], csrf=False)
    def get_student_profile(self, numeric_id, **kwargs):
        student = self._get_student_by_numeric_id(numeric_id)
        if not student:
            return self._json({'ok': False, 'error': 'Student not found'}, status=404)
        enrollments = [
            {
                'course_id': sc.course_id.id,
                'course': sc.course_id.name,
                'department_id': sc.course_id.department_id.id if sc.course_id.department_id else None,
                'department': sc.course_id.department_id.name if sc.course_id.department_id else None,
                'batch_id': sc.batch_id.id if sc.batch_id else None,
                'batch': sc.batch_id.name if sc.batch_id else None,
                'roll_number': sc.roll_number,
            }
            for sc in student.course_detail_ids.filtered(lambda c: c.state == 'running')
        ]
        return self._json({
            'ok': True,
            'student': {
                'id': student.id,
                'student_numeric_id': student.student_numeric_id,
                'name': student.name,
                'email': student.email,
                'campus_points': student.campus_points,
                'has_cv': bool(student.cv_file),
                'cv_filename': student.cv_filename or None,
                'is_representative': student.is_representative,
                'representative_level': student.representative_level,
                'enrollments': enrollments,
            },
        })

    @http.route('/api/agent/student/<string:numeric_id>/timetable', type='http', auth='public', methods=['GET'], csrf=False)
    def get_student_timetable(self, numeric_id, **kwargs):
        student = self._get_student_by_numeric_id(numeric_id)
        if not student:
            return self._json({'ok': False, 'error': 'Student not found'}, status=404)
        batches = student.course_detail_ids.filtered(
            lambda c: c.state == 'running' and c.batch_id
        ).mapped('batch_id')
        sessions = request.env['op.session'].sudo().search([
            ('batch_id', 'in', batches.ids),
            ('state', '!=', 'cancel'),
        ], order='start_datetime asc') if batches else request.env['op.session'].browse()
        return self._json({
            'ok': True,
            'student_numeric_id': student.student_numeric_id,
            'sessions': [
                {
                    'id': s.id,
                    'day': s.type,
                    'start_datetime': s.start_datetime,
                    'end_datetime': s.end_datetime,
                    'subject': s.subject_id.name,
                    'faculty': s.faculty_id.name,
                    'classroom': s.classroom_id.name or None,
                    'batch': s.batch_id.name,
                }
                for s in sessions
            ],
        })

    @http.route('/api/agent/student/<string:numeric_id>/grades', type='http', auth='public', methods=['GET'], csrf=False)
    def get_student_grades(self, numeric_id, **kwargs):
        student = self._get_student_by_numeric_id(numeric_id)
        if not student:
            return self._json({'ok': False, 'error': 'Student not found'}, status=404)
        results = request.env['op.result.line'].sudo().search([('student_id', '=', student.id)])
        return self._json({
            'ok': True,
            'student_numeric_id': student.student_numeric_id,
            'grades': [
                {
                    'id': r.id,
                    'exam': r.exam_id.name,
                    'subject': r.exam_id.subject_id.name,
                    'marks': r.marks,
                    'total_marks': r.exam_id.total_marks,
                    'min_marks': r.exam_id.min_marks,
                    'grade': r.grade or None,
                    'status': r.status,
                }
                for r in results
            ],
        })

    @http.route('/api/agent/student/<string:numeric_id>/jobs', type='http', auth='public', methods=['GET'], csrf=False)
    def get_student_jobs(self, numeric_id, **kwargs):
        student = self._get_student_by_numeric_id(numeric_id)
        if not student:
            return self._json({'ok': False, 'error': 'Student not found'}, status=404)
        approved = request.env['op.student.job'].sudo().search([('state', '=', 'approved')])
        jobs = approved.filtered(lambda j: j.is_job_matching_student(student))
        applied_ids = set(student.job_application_ids.mapped('job_id').ids)
        return self._json({
            'ok': True,
            'student_numeric_id': student.student_numeric_id,
            'jobs': [
                {
                    'id': j.id,
                    'reference': j.reference,
                    'name': j.name,
                    'company': j.company_id.name,
                    'schedule_type': j.schedule_type,
                    'time_slot': j.time_slot,
                    'location': j.location,
                    'compensation': j.compensation,
                    'points_reward': j.points_reward,
                    'max_candidates': j.max_candidates,
                    'accepted_count': j.accepted_count,
                    'already_applied': j.id in applied_ids,
                    'timetable_conflicts': j.check_timetable_conflict(student),
                }
                for j in jobs
            ],
        })

    @http.route('/api/agent/student/<string:numeric_id>/jobs/apply', type='http', auth='public', methods=['POST'], csrf=False)
    def apply_student_job(self, numeric_id, **kwargs):
        student = self._get_student_by_numeric_id(numeric_id)
        if not student:
            return self._json({'ok': False, 'error': 'Student not found'}, status=404)
        body = self._read_json_body()
        job_id = body.get('job_id')
        motivation = body.get('motivation') or 'Applied via ENPO Student AI Assistant.'
        if not job_id:
            return self._json({'ok': False, 'error': 'job_id is required'}, status=400)
        job = request.env['op.student.job'].sudo().browse(int(job_id))
        if not job.exists() or not job.is_job_matching_student(student):
            return self._json({'ok': False, 'error': 'Job not found or not eligible for student'}, status=400)
        try:
            app = request.env['op.student.job.application'].sudo().create({
                'job_id': job.id,
                'student_id': student.id,
                'motivation': motivation,
            })
            return self._json({
                'ok': True,
                'application_id': app.id,
                'job_id': job.id,
                'status': app.state,
                'cv_attached': bool(app.cv_file),
                'timetable_conflicts': job.check_timetable_conflict(student),
            })
        except Exception as e:
            return self._json({'ok': False, 'error': str(e)}, status=400)

    @http.route('/api/agent/student/<string:numeric_id>/applications', type='http', auth='public', methods=['GET'], csrf=False)
    def get_student_applications(self, numeric_id, **kwargs):
        student = self._get_student_by_numeric_id(numeric_id)
        if not student:
            return self._json({'ok': False, 'error': 'Student not found'}, status=404)
        return self._json({
            'ok': True,
            'student_numeric_id': student.student_numeric_id,
            'applications': [
                {
                    'id': a.id,
                    'job_id': a.job_id.id,
                    'job_name': a.job_id.name,
                    'company': a.company_id.name,
                    'points_reward': a.job_id.points_reward,
                    'state': a.state,
                    'cv_attached': bool(a.cv_file),
                }
                for a in student.job_application_ids
            ],
        })

    @http.route('/api/agent/student/<string:numeric_id>/elections', type='http', auth='public', methods=['GET'], csrf=False)
    def get_student_elections(self, numeric_id, **kwargs):
        student = self._get_student_by_numeric_id(numeric_id)
        if not student:
            return self._json({'ok': False, 'error': 'Student not found'}, status=404)
        elections = request.env['op.student.election'].sudo().search([('state', '=', 'active')]).filtered(
            lambda e: e.is_student_eligible(student)
        )
        voted_ids = set(request.env['op.student.election.vote'].sudo().search([
            ('voter_id', '=', student.id),
            ('election_id', 'in', elections.ids),
        ]).mapped('election_id').ids)
        return self._json({
            'ok': True,
            'student_numeric_id': student.student_numeric_id,
            'elections': [
                {
                    'id': e.id,
                    'name': e.name,
                    'level': e.level,
                    'already_voted': e.id in voted_ids,
                    'candidates': [
                        {
                            'id': c.id,
                            'student_name': c.student_id.name,
                            'manifesto': c.manifesto,
                            'vote_count': c.vote_count,
                        }
                        for c in e.candidate_ids
                    ],
                }
                for e in elections
            ],
        })

    @http.route('/api/agent/student/<string:numeric_id>/elections/vote', type='http', auth='public', methods=['POST'], csrf=False)
    def vote_student_election(self, numeric_id, **kwargs):
        student = self._get_student_by_numeric_id(numeric_id)
        if not student:
            return self._json({'ok': False, 'error': 'Student not found'}, status=404)
        body = self._read_json_body()
        election_id = body.get('election_id')
        candidate_id = body.get('candidate_id')
        if not election_id or not candidate_id:
            return self._json({'ok': False, 'error': 'election_id and candidate_id are required'}, status=400)
        try:
            vote = request.env['op.student.election.vote'].sudo().create({
                'election_id': int(election_id),
                'voter_id': student.id,
                'candidate_id': int(candidate_id),
            })
            return self._json({
                'ok': True,
                'vote_id': vote.id,
                'election_id': int(election_id),
                'candidate_id': int(candidate_id),
            })
        except Exception as e:
            return self._json({'ok': False, 'error': str(e)}, status=400)

    @http.route('/api/agent/student/<string:numeric_id>/store', type='http', auth='public', methods=['GET'], csrf=False)
    def get_student_store(self, numeric_id, **kwargs):
        student = self._get_student_by_numeric_id(numeric_id)
        if not student:
            return self._json({'ok': False, 'error': 'Student not found'}, status=404)
        rewards = request.env['op.campus.reward'].sudo().search([('active', '=', True)])
        redeemed_ids = set(
            student.reward_order_ids.filtered(lambda o: o.state != 'cancelled').mapped('reward_id').ids
        )
        return self._json({
            'ok': True,
            'student_numeric_id': student.student_numeric_id,
            'campus_points': student.campus_points,
            'rewards': [
                {
                    'id': r.id,
                    'name': r.name,
                    'category': r.category,
                    'points_cost': r.points_cost,
                    'stock_qty': r.stock_qty,
                    'already_redeemed': r.id in redeemed_ids,
                }
                for r in rewards
            ],
            'my_benefits': [
                {
                    'reference': o.reference,
                    'reward': o.reward_id.name,
                    'points_spent': o.points_spent,
                    'state': o.state,
                }
                for o in student.reward_order_ids
            ],
        })

    @http.route('/api/agent/student/<string:numeric_id>/store/redeem', type='http', auth='public', methods=['POST'], csrf=False)
    def redeem_student_reward(self, numeric_id, **kwargs):
        student = self._get_student_by_numeric_id(numeric_id)
        if not student:
            return self._json({'ok': False, 'error': 'Student not found'}, status=404)
        body = self._read_json_body()
        reward_id = body.get('reward_id')
        if not reward_id:
            return self._json({'ok': False, 'error': 'reward_id is required'}, status=400)
        try:
            reward = request.env['op.campus.reward'].sudo().browse(int(reward_id))
            order = request.env['op.campus.reward.order'].sudo().create({
                'student_id': student.id,
                'reward_id': reward.id,
                'points_spent': reward.points_cost,
            })
            return self._json({
                'ok': True,
                'order_reference': order.reference,
                'reward': reward.name,
                'remaining_points': student.campus_points,
            })
        except Exception as e:
            return self._json({'ok': False, 'error': str(e)}, status=400)

    @http.route('/api/agent/student/<string:numeric_id>/problems', type='http', auth='public', methods=['GET'], csrf=False)
    def get_student_problems(self, numeric_id, **kwargs):
        student = self._get_student_by_numeric_id(numeric_id)
        if not student:
            return self._json({'ok': False, 'error': 'Student not found'}, status=404)
        problems = request.env['op.student.problem'].sudo().search([
            '|', '|',
            ('reporter_id', '=', student.id),
            ('promo_head_ids', 'in', [student.id]),
            ('school_head_ids', 'in', [student.id]),
        ])
        return self._json({
            'ok': True,
            'student_numeric_id': student.student_numeric_id,
            'problems': [
                {
                    'reference': p.reference,
                    'name': p.name,
                    'category': p.category,
                    'priority': p.priority,
                    'state': p.state,
                    'visible_to': p.visible_to_summary,
                }
                for p in problems
            ],
        })

    @http.route('/api/agent/student/<string:numeric_id>/problems/report', type='http', auth='public', methods=['POST'], csrf=False)
    def report_student_problem(self, numeric_id, **kwargs):
        student = self._get_student_by_numeric_id(numeric_id)
        if not student:
            return self._json({'ok': False, 'error': 'Student not found'}, status=404)
        if not student.is_representative:
            return self._json({'ok': False, 'error': 'Only elected student representatives can report problems'}, status=403)
        body = self._read_json_body()
        if not body.get('name') or not body.get('description'):
            return self._json({'ok': False, 'error': 'name and description are required'}, status=400)
        try:
            prb = request.env['op.student.problem'].sudo().create({
                'name': body['name'],
                'category': body.get('category', 'academic'),
                'priority': str(body.get('priority', '1')),
                'description': body['description'],
                'reporter_id': student.id,
            })
            return self._json({
                'ok': True,
                'reference': prb.reference,
                'state': prb.state,
                'routed_to': prb.visible_to_summary,
            })
        except Exception as e:
            return self._json({'ok': False, 'error': str(e)}, status=400)
