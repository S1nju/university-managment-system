import json
import random

from odoo import http
from odoo.http import request


class BornController(http.Controller):

    def _get_lang(self, kwargs, persist=True):
        lang = kwargs.get('lang')
        if lang in ('en', 'fr'):
            if persist:
                request.session['born_lang'] = lang
            return lang
        return request.session.get('born_lang')

    def _get_department(self, department_id):
        department = request.env['op.department'].sudo().browse(department_id)
        return department if department.exists() else None

    def _base_context(self, department, lang):
        return {
            'department': department,
            'lang': lang or 'en',
        }

    def _find_student_by_numeric_id(self, numeric_id):
        num = (numeric_id or '').strip()
        if num:
            return request.env['op.student'].sudo().search([
                '|',
                ('student_numeric_id', '=', num),
                ('gr_no', '=', num),
            ], limit=1)
        return request.env['op.student'].sudo().search(
            [('user_id', '=', request.env.user.id)], limit=1)

    @http.route('/born/api/departments', type='http', auth='public', website=True)
    def born_api_departments(self, **kwargs):
        departments = request.env['op.department'].sudo().search([], order='name asc')
        data = [{
            'id': d.id,
            'name': d.name,
            'code': d.code or '',
            'head_faculty': d.head_faculty_id.name if d.head_faculty_id else '',
            'born_url': f'/born/{d.id}',
            'counts': {
                'specialties': d.course_count,
                'subjects': d.subject_count,
                'faculty': d.faculty_count,
                'jobs': d.job_count,
                'volunteer_jobs': d.volunteer_job_count,
                'elections': d.election_count,
                'projects': d.project_count,
            },
        } for d in departments]
        return request.make_json_response({'departments': data})

    @http.route('/born/api/department/<int:department_id>', type='http', auth='public', website=True)
    def born_api_department(self, department_id, **kwargs):
        department = self._get_department(department_id)
        if not department:
            return request.make_json_response({'error': 'Department not found'}, status=404)

        courses = request.env['op.course'].sudo().search([('department_id', '=', department.id)], order='name asc')
        subjects = request.env['op.subject'].sudo().search([('department_id', '=', department.id)], order='name asc')
        faculties = request.env['op.faculty'].sudo().search([
            '|', ('main_department_id', '=', department.id), ('allowed_department_ids', 'in', [department.id]),
        ], order='name asc')
        Job = request.env['op.student.job'].sudo()
        jobs = Job.search([
            ('state', '=', 'approved'), ('is_volunteer', '=', False),
            '|', ('department_ids', 'in', [department.id]), ('department_ids', '=', False),
        ], order='create_date desc', limit=20)
        volunteer_jobs = Job.search([
            ('state', '=', 'approved'), ('is_volunteer', '=', True),
            '|', ('department_ids', 'in', [department.id]), ('department_ids', '=', False),
        ], order='create_date desc', limit=20)
        elections = request.env['op.student.election'].sudo().search([
            ('state', '=', 'active'),
            '|', ('department_id', '=', department.id), ('level', '=', 'school'),
        ], order='start_date desc, id desc')
        projects = request.env['born.project'].sudo().search([('department_id', '=', department.id)], order='vote_count desc, id desc')

        return request.make_json_response({
            'department': {'id': department.id, 'name': department.name, 'code': department.code or ''},
            'specialties': [{'id': c.id, 'name': c.name, 'code': c.code or ''} for c in courses],
            'subjects': [{'id': s.id, 'name': s.name, 'code': s.code or ''} for s in subjects],
            'faculty': [{
                'id': f.id,
                'name': f.name,
                'email': f.email or '',
                'phone': f.phone or f.mobile or '',
                'subjects': [s.name for s in f.faculty_subject_ids],
            } for f in faculties],
            'jobs': [{
                'id': j.id,
                'name': j.name,
                'company': j.company_id.name if j.company_id else '',
                'location': j.location or '',
                'compensation': j.compensation or '',
                'points_reward': j.points_reward or 0,
            } for j in jobs],
            'volunteer_jobs': [{
                'id': v.id,
                'name': v.name,
                'company': v.company_id.name if v.company_id else '',
                'location': v.location or '',
                'compensation': v.compensation or '',
                'points_reward': v.points_reward or 0,
            } for v in volunteer_jobs],
            'elections': [{'id': e.id, 'name': e.name, 'level': e.level, 'total_votes': e.total_votes} for e in elections],
            'projects': [{'id': p.id, 'name': p.name, 'vote_count': p.vote_count, 'is_chosen': p.is_chosen} for p in projects],
        })

    @http.route('/born', type='http', auth='public', website=True)
    def born_index(self, **kwargs):
        lang = kwargs.get('lang')
        if lang not in ('en', 'fr'):
            return request.render('born.born_language_template', {
                'target_url': '/born',
                'department': None,
                'lang': request.session.get('born_lang', 'en'),
            })
        request.session['born_lang'] = lang
        departments = request.env['op.department'].sudo().search([], order='name asc')
        return request.render('born.born_index_template', {
            'departments': departments,
            'lang': lang,
        })

    @http.route('/born/map', type='http', auth='public', website=True)
    def born_univ_map(self, **kwargs):
        lang = self._get_lang(kwargs) or 'en'
        departments = request.env['op.department'].sudo().search([], order='name asc')
        # ENPO (Ecole Nationale Polytechnique d'Oran - Maurice Audin) campus center
        enpo_center = [-0.6062, 35.6395]
        enpo_presets = [
            {'code': 'GM', 'name': 'Génie Mécanique', 'lng': -0.6074, 'lat': 35.6402, 'color': '#FFD53D'},
            {'code': 'GE', 'name': 'Génie Électrique', 'lng': -0.6052, 'lat': 35.6404, 'color': '#8CD3C5'},
            {'code': 'GP', 'name': 'Génie des Procédés', 'lng': -0.6048, 'lat': 35.6388, 'color': '#F4A261'},
            {'code': 'GC', 'name': 'Génie Civil', 'lng': -0.6076, 'lat': 35.6387, 'color': '#BDE0FE'},
            {'code': 'IS', 'name': 'Informatique & Systèmes', 'lng': -0.6062, 'lat': 35.6396, 'color': '#A8DADC'},
            {'code': 'CP', 'name': 'Classes Préparatoires', 'lng': -0.6065, 'lat': 35.6410, 'color': '#E9C46A'},
        ]
        markers = []
        if departments:
            for idx, dept in enumerate(departments):
                preset = enpo_presets[idx % len(enpo_presets)]
                markers.append({
                    'id': dept.id,
                    'name': dept.name,
                    'code': dept.code or preset['code'],
                    'lng': preset['lng'] + (idx // len(enpo_presets)) * 0.0005,
                    'lat': preset['lat'] + (idx // len(enpo_presets)) * 0.0004,
                    'color': preset['color'],
                    'url': f'/born/{dept.id}?lang={lang}',
                })
        else:
            for preset in enpo_presets:
                markers.append({
                    'id': None,
                    'name': preset['name'],
                    'code': preset['code'],
                    'lng': preset['lng'],
                    'lat': preset['lat'],
                    'color': preset['color'],
                    'url': f'/born?lang={lang}',
                })
        return request.render('born.born_univ_map_template', {
            'departments': departments,
            'markers': markers,
            'markers_json': json.dumps(markers),
            'center_json': json.dumps(enpo_center),
            'department': None,
            'lang': lang,
        })

    @http.route('/born/<int:department_id>/map', type='http', auth='public', website=True)
    def born_dept_map(self, department_id, **kwargs):
        department = self._get_department(department_id)
        if not department:
            return request.not_found()
        lang = self._get_lang(kwargs) or 'en'
        rng = random.Random(department.id * 7919 + 42)
        base_lng = -0.6062 + ((department.id % 5) - 2) * 0.0006
        base_lat = 35.6395 + ((department.id % 3) - 1) * 0.0005
        room_types = [
            ('Amphi A', '#FFD53D'),
            ('Lab 01', '#8CD3C5'),
            ('Lab 02', '#8CD3C5'),
            ('Room 101', '#BDE0FE'),
            ('Dean Office', '#F4A261'),
            ('Study Hall', '#A8DADC'),
        ]
        rng.shuffle(room_types)
        rooms = []
        for idx, (label, color) in enumerate(room_types):
            rooms.append({
                'label': f"{department.code or 'ENPO'} - {label}",
                'color': color,
                'lng': base_lng + ((idx % 3) - 1) * 0.00025,
                'lat': base_lat + ((idx // 3) - 0.5) * 0.0002,
            })
        ctx = self._base_context(department, lang)
        ctx.update({
            'rooms': rooms,
            'rooms_json': json.dumps(rooms),
            'center_json': json.dumps([base_lng, base_lat]),
        })
        return request.render('born.born_dept_map_template', ctx)
    @http.route('/born/language', type='http', auth='public', website=True)
    def born_language(self, **kwargs):
        return request.render('born.born_language_template', {
            'target_url': '/born',
            'department': None,
            'lang': request.session.get('born_lang', 'en'),
        })

    @http.route('/born/<int:department_id>', type='http', auth='public', website=True)
    def born_department(self, department_id, **kwargs):
        department = self._get_department(department_id)
        if not department:
            return request.not_found()

        lang = self._get_lang(kwargs)
        if not lang:
            return request.render('born.born_language_template', {
                'target_url': f'/born/{department.id}',
                'department': department,
                'lang': 'en',
            })

        return request.render('born.born_department_template', self._base_context(department, lang))

    @http.route('/born/<int:department_id>/language', type='http', auth='public', website=True)
    def born_department_language(self, department_id, **kwargs):
        department = self._get_department(department_id)
        if not department:
            return request.not_found()
        return request.render('born.born_language_template', {
            'target_url': f'/born/{department.id}',
            'department': department,
            'lang': request.session.get('born_lang', 'en'),
        })

    @http.route('/born/<int:department_id>/specialties', type='http', auth='public', website=True)
    def born_specialties(self, department_id, **kwargs):
        department = self._get_department(department_id)
        if not department:
            return request.not_found()
        lang = self._get_lang(kwargs) or 'en'
        courses = request.env['op.course'].sudo().search([
            ('department_id', '=', department.id),
        ], order='name asc')
        ctx = self._base_context(department, lang)
        ctx['courses'] = courses
        return request.render('born.born_specialties_template', ctx)

    @http.route('/born/<int:department_id>/subjects', type='http', auth='public', website=True)
    def born_subjects(self, department_id, **kwargs):
        department = self._get_department(department_id)
        if not department:
            return request.not_found()
        lang = self._get_lang(kwargs) or 'en'
        subjects = request.env['op.subject'].sudo().search([
            ('department_id', '=', department.id),
        ], order='name asc')
        ctx = self._base_context(department, lang)
        ctx['subjects'] = subjects
        return request.render('born.born_subjects_template', ctx)

    @http.route('/born/<int:department_id>/timetable', type='http', auth='public', website=True)
    def born_timetable(self, department_id, course_id=None, **kwargs):
        department = self._get_department(department_id)
        if not department:
            return request.not_found()
        lang = self._get_lang(kwargs) or 'en'
        all_courses = request.env['op.course'].sudo().search([
            ('department_id', '=', department.id),
        ], order='name asc')
        selected_course_id = int(course_id) if course_id and str(course_id).isdigit() else None
        courses = all_courses.filtered(lambda c: c.id == selected_course_id) if selected_course_id else all_courses
        if not courses and selected_course_id:
            courses = all_courses
            selected_course_id = None

        sessions_by_course = {}
        calendar_by_course = {}
        week_days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday']
        Session = request.env['op.session'].sudo()
        for course in courses:
            sessions = Session.search([
                ('course_id', '=', course.id),
                ('state', '!=', 'cancel'),
            ], order='start_datetime asc', limit=50)
            sessions_by_course[course.id] = sessions
            day_map = {d: [] for d in week_days}
            for s in sessions:
                day_name = s.type or (s.start_datetime.strftime('%A') if s.start_datetime else '')
                if day_name in day_map:
                    day_map[day_name].append(s)
            calendar_by_course[course.id] = day_map

        ctx = self._base_context(department, lang)
        ctx.update({
            'all_courses': all_courses,
            'courses': courses,
            'sessions_by_course': sessions_by_course,
            'calendar_by_course': calendar_by_course,
            'week_days': week_days,
            'selected_course_id': selected_course_id,
        })
        return request.render('born.born_timetable_template', ctx)

    @http.route('/born/<int:department_id>/faculty', type='http', auth='public', website=True)
    def born_faculty(self, department_id, **kwargs):
        department = self._get_department(department_id)
        if not department:
            return request.not_found()
        lang = self._get_lang(kwargs) or 'en'
        faculties = request.env['op.faculty'].sudo().search([
            '|',
            ('main_department_id', '=', department.id),
            ('allowed_department_ids', 'in', [department.id]),
        ], order='name asc')
        ctx = self._base_context(department, lang)
        ctx['faculties'] = faculties
        return request.render('born.born_faculty_template', ctx)

    @http.route('/born/<int:department_id>/jobs', type='http', auth='public', website=True)
    def born_jobs(self, department_id, **kwargs):
        department = self._get_department(department_id)
        if not department:
            return request.not_found()
        lang = self._get_lang(kwargs) or 'en'
        Job = request.env['op.student.job'].sudo()
        jobs = Job.search([
            ('state', '=', 'approved'),
            ('is_volunteer', '=', False),
            '|',
            ('department_ids', 'in', [department.id]),
            ('department_ids', '=', False),
        ], order='create_date desc', limit=20)
        volunteer_jobs = Job.search([
            ('state', '=', 'approved'),
            ('is_volunteer', '=', True),
            '|',
            ('department_ids', 'in', [department.id]),
            ('department_ids', '=', False),
        ], order='create_date desc', limit=20)
        ctx = self._base_context(department, lang)
        ctx.update({
            'jobs': jobs,
            'volunteer_jobs': volunteer_jobs,
            'apply_status': kwargs.get('status'),
            'applied_job_name': kwargs.get('job_name'),
        })
        return request.render('born.born_jobs_template', ctx)

    @http.route(
        '/born/<int:department_id>/jobs/apply/<int:job_id>',
        type='http',
        auth='public',
        methods=['POST'],
        website=True,
        csrf=True,
    )
    def born_apply_job(self, department_id, job_id, student_numeric_id=None, **kwargs):
        department = self._get_department(department_id)
        if not department:
            return request.not_found()
        lang = self._get_lang(kwargs) or 'en'
        job = request.env['op.student.job'].sudo().browse(job_id)
        numeric_id = (student_numeric_id or '').strip()
        if not numeric_id:
            return request.redirect(f'/born/{department_id}/jobs?lang={lang}&status=missing_id')
        student = request.env['op.student'].sudo().search([
            '|',
            ('student_numeric_id', '=', numeric_id),
            ('gr_no', '=', numeric_id),
        ], limit=1)
        if not student or not job.exists():
            return request.redirect(f'/born/{department_id}/jobs?lang={lang}&status=not_found')
        Application = request.env['op.student.job.application'].sudo()
        existing = Application.search([
            ('job_id', '=', job.id),
            ('student_id', '=', student.id),
        ], limit=1)
        if existing:
            return request.redirect(f'/born/{department_id}/jobs?lang={lang}&status=already_applied')
        Application.create({
            'job_id': job.id,
            'student_id': student.id,
        })
        return request.redirect(f'/born/{department_id}/jobs?lang={lang}&status=applied')

    @http.route('/born/<int:department_id>/elections', type='http', auth='public', website=True)
    def born_elections(self, department_id, **kwargs):
        department = self._get_department(department_id)
        if not department:
            return request.not_found()
        lang = self._get_lang(kwargs) or 'en'
        elections = request.env['op.student.election'].sudo().search([
            ('state', '=', 'active'),
            '|',
            ('department_id', '=', department.id),
            ('level', '=', 'school'),
        ], order='start_date desc, id desc')
        projects = request.env['born.project'].sudo().search([
            ('department_id', '=', department.id),
        ], order='vote_count desc, id desc')
        ctx = self._base_context(department, lang)
        ctx.update({
            'elections': elections,
            'projects': projects,
            'vote_status': kwargs.get('vote_status'),
        })
        return request.render('born.born_elections_template', ctx)

    @http.route('/born/<int:department_id>/projects', type='http', auth='public', website=True)
    def born_projects(self, department_id, **kwargs):
        department = self._get_department(department_id)
        if not department:
            return request.not_found()
        lang = self._get_lang(kwargs) or 'en'
        projects = request.env['born.project'].sudo().search([
            ('department_id', '=', department.id),
        ], order='vote_count desc, id desc')
        ctx = self._base_context(department, lang)
        ctx['projects'] = projects
        ctx['vote_status'] = kwargs.get('vote_status')
        return request.render('born.born_projects_template', ctx)

    @http.route(
        '/born/<int:department_id>/vote/<int:project_id>',
        type='http',
        auth='public',
        methods=['POST'],
        website=True,
        csrf=True,
    )
    def born_vote_project(self, department_id, project_id, student_numeric_id=None, voter_name=None, next_page=None, **kwargs):
        lang = self._get_lang(kwargs) or 'en'
        target = 'elections' if next_page == 'elections' else 'projects'
        project = request.env['born.project'].sudo().browse(project_id)
        numeric_id = (student_numeric_id or '').strip()
        student = request.env['op.student'].sudo().search([
            '|',
            ('student_numeric_id', '=', numeric_id),
            ('gr_no', '=', numeric_id),
        ], limit=1) if numeric_id else request.env['op.student'].sudo().search(
            [('user_id', '=', request.env.user.id)], limit=1)

        if numeric_id and not student:
            return request.redirect(f'/born/{department_id}/{target}?lang={lang}&vote_status=not_found')

        if project.exists() and project.department_id.id == department_id:
            Vote = request.env['born.project.vote'].sudo()
            if student:
                existing = Vote.search([
                    ('project_id', '=', project.id),
                    ('student_id', '=', student.id),
                ], limit=1)
                if existing:
                    return request.redirect(f'/born/{department_id}/{target}?lang={lang}&vote_status=already_voted')
                Vote.create({
                    'project_id': project.id,
                    'student_id': student.id,
                    'user_id': student.user_id.id if student.user_id else False,
                    'voter_name': student.name,
                })
                return request.redirect(f'/born/{department_id}/{target}?lang={lang}&vote_status=voted')
            return request.redirect(f'/born/{department_id}/{target}?lang={lang}&vote_status=missing_id')
        return request.redirect(f'/born/{department_id}/{target}?lang={lang}')

    @http.route(
        '/born/<int:department_id>/choose/<int:project_id>',
        type='http',
        auth='user',
        methods=['POST'],
        website=True,
        csrf=True,
    )
    def born_choose_project(self, department_id, project_id, next_page=None, **kwargs):
        project = request.env['born.project'].sudo().browse(project_id)
        if project.exists() and project.department_id.id == department_id:
            project.action_choose_project()
        target = 'elections' if next_page == 'elections' else 'projects'
        return request.redirect(f'/born/{department_id}/{target}')

    @http.route(
        '/born/<int:department_id>/election/<int:election_id>/vote/<int:candidate_id>',
        type='http',
        auth='public',
        methods=['POST'],
        website=True,
        csrf=True,
    )
    def born_vote_election(self, department_id, election_id, candidate_id, student_numeric_id=None, **kwargs):
        lang = self._get_lang(kwargs) or 'en'
        election = request.env['op.student.election'].sudo().browse(election_id)
        candidate = request.env['op.student.election.candidate'].sudo().browse(candidate_id)
        numeric_id = (student_numeric_id or '').strip()
        student = request.env['op.student'].sudo().search([
            '|',
            ('student_numeric_id', '=', numeric_id),
            ('gr_no', '=', numeric_id),
        ], limit=1) if numeric_id else request.env['op.student'].sudo().search(
            [('user_id', '=', request.env.user.id)], limit=1)

        if not numeric_id and not student:
            return request.redirect(f'/born/{department_id}/elections?lang={lang}&vote_status=missing_id')
        if not student:
            return request.redirect(f'/born/{department_id}/elections?lang={lang}&vote_status=not_found')
        if not (election.exists() and candidate.exists() and candidate.election_id.id == election.id and election.state == 'active'):
            return request.redirect(f'/born/{department_id}/elections?lang={lang}&vote_status=invalid')
        if not election.is_student_eligible(student):
            return request.redirect(f'/born/{department_id}/elections?lang={lang}&vote_status=not_eligible')

        existing = request.env['op.student.election.vote'].sudo().search([
            ('election_id', '=', election.id),
            ('voter_id', '=', student.id),
        ], limit=1)
        if existing:
            return request.redirect(f'/born/{department_id}/elections?lang={lang}&vote_status=already_voted')

        request.env['op.student.election.vote'].sudo().create({
            'election_id': election.id,
            'candidate_id': candidate.id,
            'voter_id': student.id,
        })
        return request.redirect(f'/born/{department_id}/elections?lang={lang}&vote_status=voted')

    @http.route('/born/<int:department_id>/ideas', type='http', auth='public', website=True)
    def born_ideas(self, department_id, **kwargs):
        department = self._get_department(department_id)
        if not department:
            return request.not_found()
        lang = self._get_lang(kwargs) or 'en'
        ideas = request.env['op.student.idea'].sudo().search([], order='vote_count desc, id desc')
        ctx = self._base_context(department, lang)
        ctx.update({
            'ideas': ideas,
            'idea_status': kwargs.get('idea_status'),
        })
        return request.render('born.born_ideas_template', ctx)

    @http.route(
        '/born/<int:department_id>/ideas/propose',
        type='http',
        auth='public',
        methods=['POST'],
        website=True,
        csrf=True,
    )
    def born_propose_idea(self, department_id, student_numeric_id=None, name=None, idea_type='idea', category='campus', description=None, **kwargs):
        lang = self._get_lang(kwargs) or 'en'
        numeric_id = (student_numeric_id or '').strip()
        student = self._find_student_by_numeric_id(numeric_id)
        if not numeric_id and not student:
            return request.redirect(f'/born/{department_id}/ideas?lang={lang}&idea_status=missing_id')
        if not student:
            return request.redirect(f'/born/{department_id}/ideas?lang={lang}&idea_status=not_found')
        title = (name or '').strip()
        details = (description or '').strip()
        if not title or not details:
            return request.redirect(f'/born/{department_id}/ideas?lang={lang}&idea_status=missing_fields')
        request.env['op.student.idea'].sudo().create({
            'name': title,
            'idea_type': idea_type if idea_type in ('idea', 'feedback') else 'idea',
            'category': category if category in ('campus', 'academic', 'jobs', 'facilities', 'other') else 'campus',
            'description': details,
            'student_id': student.id,
            'department_id': department_id,
        })
        return request.redirect(f'/born/{department_id}/ideas?lang={lang}&idea_status=proposed')

    @http.route(
        '/born/<int:department_id>/ideas/<int:idea_id>/vote',
        type='http',
        auth='public',
        methods=['POST'],
        website=True,
        csrf=True,
    )
    def born_vote_idea(self, department_id, idea_id, student_numeric_id=None, **kwargs):
        lang = self._get_lang(kwargs) or 'en'
        numeric_id = (student_numeric_id or '').strip()
        student = self._find_student_by_numeric_id(numeric_id)
        if not numeric_id and not student:
            return request.redirect(f'/born/{department_id}/ideas?lang={lang}&idea_status=missing_id')
        if not student:
            return request.redirect(f'/born/{department_id}/ideas?lang={lang}&idea_status=not_found')
        idea = request.env['op.student.idea'].sudo().browse(idea_id)
        if not idea.exists():
            return request.redirect(f'/born/{department_id}/ideas?lang={lang}')
        Vote = request.env['op.student.idea.vote'].sudo()
        if Vote.search([('idea_id', '=', idea.id), ('voter_id', '=', student.id)], limit=1):
            return request.redirect(f'/born/{department_id}/ideas?lang={lang}&idea_status=already_voted')
        Vote.create({'idea_id': idea.id, 'voter_id': student.id})
        return request.redirect(f'/born/{department_id}/ideas?lang={lang}&idea_status=voted')
