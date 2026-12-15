from urllib.parse import quote_plus
from odoo import http
from odoo.http import request
from odoo.addons.website.controllers.main import Website


class CampusHubController(Website):

    def _get_current_student(self):
        if request.env.user._is_public():
            return request.env['op.student']
        return request.env['op.student'].sudo().search(
            [('user_id', '=', request.env.uid)], limit=1)

    @http.route(['/', '/campus'], type='http', auth='public', website=True, sitemap=True)
    def index(self, **kw):
        return self.campus_landing(**kw)

    def campus_landing(self, **kwargs):
        student = self._get_current_student()
        Department = request.env['op.department'].sudo()
        Course = request.env['op.course'].sudo()
        Student = request.env['op.student'].sudo()
        Job = request.env['op.student.job'].sudo()
        Election = request.env['op.student.election'].sudo()
        Company = request.env['op.partner.company'].sudo()

        departments = Department.search([('code', 'in', ['GIMA', 'GE', 'GM', 'GP', 'CPST'])])
        if not departments:
            departments = Department.search([], limit=6)
        courses = Course.search([])

        return request.render('openeducat_student_jobs.campus_landing_page', {
            'active_nav': 'home',
            'student': student,
            'departments': departments,
            'courses': courses,
            'stats': {
                'departments': Department.search_count([]),
                'specialties': Course.search_count([]),
                'students': Student.search_count([]),
                'jobs': Job.search_count([('state', '=', 'approved')]),
                'elections': Election.search_count([('state', '=', 'active')]),
                'companies': Company.search_count([('state', '=', 'validated')]),
            },
        })

    @http.route(['/campus/jobs', '/campus/jobs/<int:job_id>'], type='http', auth='public', website=True)
    def campus_jobs(self, job_id=None, dept_id=None, schedule=None, q='', msg=None, err=None, **kwargs):
        student = self._get_current_student()
        Job = request.env['op.student.job'].sudo()
        Department = request.env['op.department'].sudo()

        approved_jobs = Job.search([('state', '=', 'approved')])
        if student:
            jobs = approved_jobs.filtered(lambda j: j.is_job_matching_student(student))
            applied_job_ids = set(student.job_application_ids.mapped('job_id').ids)
        else:
            jobs = approved_jobs
            applied_job_ids = set()

        if dept_id and str(dept_id).isdigit():
            did = int(dept_id)
            jobs = jobs.filtered(lambda j: did in j.department_ids.ids or not j.department_ids)
        if schedule:
            jobs = jobs.filtered(lambda j: j.schedule_type == schedule)
        if q:
            ql = q.lower()
            jobs = jobs.filtered(
                lambda j: ql in (j.name or '').lower()
                or ql in (j.company_id.name or '').lower()
                or ql in (j.description or '').lower()
            )

        selected_job = Job.browse(job_id) if job_id else jobs[:1]
        if selected_job and selected_job not in jobs:
            selected_job = jobs[:1]

        job_conflicts = {
            j.id: j.check_timetable_conflict(student) for j in jobs
        } if student else {}

        return request.render('openeducat_student_jobs.campus_jobs_page', {
            'active_nav': 'jobs',
            'student': student,
            'jobs': jobs,
            'selected_job': selected_job,
            'applied_job_ids': applied_job_ids,
            'job_conflicts': job_conflicts,
            'departments': Department.search([]),
            'filter_dept_id': int(dept_id) if dept_id and str(dept_id).isdigit() else 0,
            'filter_schedule': schedule or '',
            'filter_q': q,
            'msg': msg,
            'err': err,
        })

    @http.route(['/campus/job/apply'], type='http', auth='user', website=True, methods=['POST'])
    def campus_job_apply(self, job_id=None, motivation='', cv_upload=None, next_url='', **kwargs):
        import base64
        student = self._get_current_student()
        if not student:
            return request.redirect('/campus/jobs?err=No+student+profile+linked+to+your+account')
        try:
            job = request.env['op.student.job'].sudo().browse(int(job_id))
            if not job.exists() or not job.is_job_matching_student(student):
                return request.redirect('/campus/jobs?err=Job+is+not+available+for+your+department/specialty')
            if cv_upload and getattr(cv_upload, 'filename', None):
                student.sudo().write({
                    'cv_file': base64.b64encode(cv_upload.read()),
                    'cv_filename': cv_upload.filename,
                })
            if not student.cv_file:
                err_msg = quote_plus('Error: No CV attached. Please upload your CV to apply.')
                if next_url:
                    return request.redirect(f'{next_url}&err={err_msg}')
                return request.redirect(f'/campus/jobs/{job.id}?err={err_msg}')
            request.env['op.student.job.application'].sudo().create({
                'job_id': job.id,
                'student_id': student.id,
                'motivation': motivation or 'Interested in this position.',
            })
            if next_url:
                return request.redirect(f'{next_url}&msg=Application+submitted+successfully')
            return request.redirect(f'/campus/jobs/{job.id}?msg=Application+submitted+successfully')
        except Exception as e:
            err_msg = quote_plus(str(e))
            if next_url:
                return request.redirect(f'{next_url}&err={err_msg}')
            return request.redirect(f'/campus/jobs?err={err_msg}')

    @http.route(['/campus/elections'], type='http', auth='public', website=True)
    def campus_elections(self, msg=None, err=None, **kwargs):
        student = self._get_current_student()
        Election = request.env['op.student.election'].sudo()
        all_active = Election.search([('state', '=', 'active')])
        if student:
            active_elections = all_active.filtered(lambda e: e.is_student_eligible(student))
            voted_election_ids = set(
                request.env['op.student.election.vote'].sudo().search([
                    ('voter_id', '=', student.id),
                    ('election_id', 'in', active_elections.ids),
                ]).mapped('election_id').ids)
        else:
            active_elections = all_active
            voted_election_ids = set()

        return request.render('openeducat_student_jobs.campus_elections_page', {
            'active_nav': 'elections',
            'student': student,
            'active_elections': active_elections,
            'closed_elections': Election.search([('state', '=', 'closed')], limit=6),
            'voted_election_ids': voted_election_ids,
            'msg': msg,
            'err': err,
        })

    @http.route(['/campus/election/vote'], type='http', auth='user', website=True, methods=['POST'])
    def campus_election_vote(self, election_id=None, candidate_id=None, next_url='', **kwargs):
        student = self._get_current_student()
        if not student:
            return request.redirect('/campus/elections?err=No+student+profile+linked+to+your+account')
        try:
            request.env['op.student.election.vote'].sudo().create({
                'election_id': int(election_id),
                'voter_id': student.id,
                'candidate_id': int(candidate_id),
            })
            if next_url:
                return request.redirect(f'{next_url}&msg=Your+vote+has+been+recorded')
            return request.redirect('/campus/elections?msg=Your+vote+has+been+recorded')
        except Exception as e:
            return request.redirect(f'/campus/elections?err={quote_plus(str(e))}')

    @http.route(['/campus/problems'], type='http', auth='user', website=True)
    def campus_problems(self, msg=None, err=None, **kwargs):
        student = self._get_current_student()
        Problem = request.env['op.student.problem'].sudo()
        problems = Problem.search([
            '|', '|',
            ('reporter_id', '=', student.id),
            ('promo_head_ids', 'in', [student.id]),
            ('school_head_ids', 'in', [student.id]),
        ]) if student else Problem.browse()

        return request.render('openeducat_student_jobs.campus_problems_page', {
            'active_nav': 'problems',
            'student': student,
            'problems': problems,
            'msg': msg,
            'err': err,
        })

    @http.route(['/campus/problem/report'], type='http', auth='user', website=True, methods=['POST'])
    def campus_problem_report(self, name='', category='academic', priority='1', description='', next_url='', **kwargs):
        student = self._get_current_student()
        if not student or not student.is_representative:
            return request.redirect('/campus/problems?err=Only+elected+representatives+can+report+problems')
        try:
            request.env['op.student.problem'].sudo().create({
                'name': name,
                'category': category,
                'priority': priority,
                'description': description,
                'reporter_id': student.id,
            })
            if next_url:
                return request.redirect(f'{next_url}&msg=Problem+reported+and+routed+to+administrators')
            return request.redirect('/campus/problems?msg=Problem+reported+and+routed+to+administrators')
        except Exception as e:
            return request.redirect(f'/campus/problems?err={quote_plus(str(e))}')

    @http.route(['/campus/company'], type='http', auth='user', website=True)
    def campus_company(self, tab='overview', msg=None, err=None, **kwargs):
        student = self._get_current_student()
        Company = request.env['op.partner.company'].sudo()
        my_company = Company.search([('user_id', '=', request.env.uid)], limit=1)
        all_apps = my_company.job_ids.mapped('application_ids') if my_company else request.env['op.student.job.application'].browse()
        return request.render('openeducat_student_jobs.campus_company_page', {
            'active_nav': 'company',
            'tab': tab,
            'student': student,
            'my_company': my_company,
            'all_apps': all_apps,
            'msg': msg,
            'err': err,
        })

    @http.route(['/campus/company/register'], type='http', auth='user', website=True, methods=['POST'])
    def campus_company_register(self, name='', company_type='private', industry='', email='', phone='', website_url='', description='', **kwargs):
        try:
            request.env['op.partner.company'].sudo().create({
                'name': name,
                'company_type': company_type or 'private',
                'industry': industry,
                'email': email,
                'phone': phone,
                'website': website_url,
                'description': description,
                'user_id': request.env.uid,
                'state': 'draft',
            })
            return request.redirect('/campus/company?msg=Company+registered+and+awaiting+admin+validation')
        except Exception as e:
            return request.redirect(f'/campus/company?err={quote_plus(str(e))}')

    @http.route(['/campus/job/post'], type='http', auth='user', website=True, methods=['POST'])
    def campus_job_post(self, name='', project_type='paid', schedule_type='part_time', time_slot='', hours_per_week='10',
                        compensation='', location='', max_candidates='3', points_reward='150',
                        job_photo=None, description='', **kwargs):
        import base64
        company = request.env['op.partner.company'].sudo().search([
            ('user_id', '=', request.env.uid),
            ('state', '=', 'validated'),
        ], limit=1)
        if not company:
            return request.redirect('/campus/company?err=Only+validated+companies+can+post+jobs')
        try:
            vals = {
                'name': name,
                'company_id': company.id,
                'project_type': project_type or 'paid',
                'schedule_type': schedule_type,
                'time_slot': time_slot,
                'hours_per_week': float(hours_per_week or 10),
                'compensation': compensation,
                'location': location or 'Oran / Hybrid',
                'max_candidates': int(max_candidates or 3),
                'points_reward': int(points_reward or 150),
                'description': description,
                'state': 'submitted',
            }
            if job_photo and getattr(job_photo, 'filename', None):
                vals['image_1920'] = base64.b64encode(job_photo.read())
            request.env['op.student.job'].sudo().create(vals)
            return request.redirect('/campus/company?msg=Job+submitted+for+university+admin+validation')
        except Exception as e:
            return request.redirect(f'/campus/company?err={quote_plus(str(e))}')

    @http.route(['/campus/company/application/action'], type='http', auth='user', website=True, methods=['POST'])
    def campus_company_application_action(self, app_id=None, action_type='', **kwargs):
        company = request.env['op.partner.company'].sudo().search([
            ('user_id', '=', request.env.uid),
            ('state', '=', 'validated'),
        ], limit=1)
        if not company:
            return request.redirect('/campus/company?err=Unauthorized')
        try:
            app = request.env['op.student.job.application'].sudo().browse(int(app_id))
            if not app.exists() or app.company_id != company:
                return request.redirect('/campus/company?err=Application+not+found')
            if action_type == 'accept':
                app.action_accept()
                return request.redirect('/campus/company?tab=candidates&msg=Candidate+accepted')
            elif action_type == 'done':
                app.action_mark_done()
                return request.redirect('/campus/company?tab=candidates&msg=Job+marked+completed+and+points+awarded+to+student')
            elif action_type == 'reject':
                app.action_reject()
                return request.redirect('/campus/company?tab=candidates&msg=Candidate+rejected')
            return request.redirect('/campus/company?tab=candidates')
        except Exception as e:
            return request.redirect(f'/campus/company?err={quote_plus(str(e))}')

    @http.route(['/campus/store/redeem'], type='http', auth='user', website=True, methods=['POST'])
    def campus_store_redeem(self, reward_id=None, **kwargs):
        student = self._get_current_student()
        if not student:
            return request.redirect('/campus/profile?tab=store&err=No+student+profile+linked')
        try:
            reward = request.env['op.campus.reward'].sudo().browse(int(reward_id))
            request.env['op.campus.reward.order'].sudo().create({
                'student_id': student.id,
                'reward_id': reward.id,
                'points_spent': reward.points_cost,
            })
            return request.redirect('/campus/profile?tab=store&msg=Reward+redeemed+successfully')
        except Exception as e:
            return request.redirect(f'/campus/profile?tab=store&err={quote_plus(str(e))}')

    @http.route(['/campus/profile/cv'], type='http', auth='user', website=True, methods=['POST'])
    def campus_profile_cv(self, cv_upload=None, **kwargs):
        import base64
        student = self._get_current_student()
        if not student:
            return request.redirect('/campus/profile?err=No+student+profile+linked')
        if not cv_upload or not getattr(cv_upload, 'filename', None):
            return request.redirect('/campus/profile?err=Please+select+a+CV+file+to+upload')
        try:
            data = cv_upload.read()
            student.sudo().write({
                'cv_file': base64.b64encode(data),
                'cv_filename': cv_upload.filename,
            })
            return request.redirect('/campus/profile?msg=CV+uploaded+and+saved+to+your+profile')
        except Exception as e:
            return request.redirect(f'/campus/profile?err={quote_plus(str(e))}')

    @http.route(['/campus/idea/propose'], type='http', auth='user', website=True, methods=['POST'])
    def campus_idea_propose(self, name='', idea_type='idea', category='campus', description='', **kwargs):
        student = self._get_current_student()
        if not student:
            return request.redirect('/campus/profile?tab=ideas&err=No+student+profile+linked')
        try:
            request.env['op.student.idea'].sudo().create({
                'name': name,
                'idea_type': idea_type or 'idea',
                'category': category or 'campus',
                'description': description,
                'student_id': student.id,
            })
            return request.redirect('/campus/profile?tab=ideas&msg=Your+proposal+has+been+published+for+voting')
        except Exception as e:
            return request.redirect(f'/campus/profile?tab=ideas&err={quote_plus(str(e))}')

    @http.route(['/campus/idea/vote'], type='http', auth='user', website=True, methods=['POST'])
    def campus_idea_vote(self, idea_id=None, **kwargs):
        student = self._get_current_student()
        if not student:
            return request.redirect('/campus/profile?tab=ideas&err=No+student+profile+linked')
        try:
            request.env['op.student.idea.vote'].sudo().create({
                'idea_id': int(idea_id),
                'voter_id': student.id,
            })
            return request.redirect('/campus/profile?tab=ideas&msg=Vote+recorded')
        except Exception as e:
            return request.redirect(f'/campus/profile?tab=ideas&err={quote_plus(str(e))}')

    @http.route(['/campus/profile'], type='http', auth='user', website=True)
    def campus_profile(self, tab='overview', msg=None, err=None, **kwargs):
        student = self._get_current_student()
        Job = request.env['op.student.job'].sudo()
        Election = request.env['op.student.election'].sudo()
        Problem = request.env['op.student.problem'].sudo()
        Reward = request.env['op.campus.reward'].sudo()

        week_days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday']
        sessions_by_day = {d: [] for d in week_days}

        if student:
            matching_jobs = Job.search([('state', '=', 'approved')]).filtered(
                lambda j: j.is_job_matching_student(student))
            job_conflicts = {j.id: j.check_timetable_conflict(student) for j in matching_jobs}
            applied_job_ids = set(student.job_application_ids.mapped('job_id').ids)
            active_elections = Election.search([('state', '=', 'active')]).filtered(
                lambda e: e.is_student_eligible(student))
            voted_election_ids = set(
                request.env['op.student.election.vote'].sudo().search([
                    ('voter_id', '=', student.id),
                    ('election_id', 'in', active_elections.ids),
                ]).mapped('election_id').ids)
            problems = Problem.search([
                '|', '|',
                ('reporter_id', '=', student.id),
                ('promo_head_ids', 'in', [student.id]),
                ('school_head_ids', 'in', [student.id]),
            ])
            running_batches = student.course_detail_ids.filtered(
                lambda c: c.state == 'running' and c.batch_id
            ).mapped('batch_id')
            sessions = request.env['op.session'].sudo().search([
                ('batch_id', 'in', running_batches.ids),
                ('state', '!=', 'cancel'),
            ], order='start_datetime asc') if running_batches else request.env['op.session'].browse()
            for s in sessions:
                if s.type in sessions_by_day:
                    sessions_by_day[s.type].append(s)
            exam_results = request.env['op.result.line'].sudo().search([
                ('student_id', '=', student.id),
            ])
            reward_orders = student.reward_order_ids
            redeemed_reward_ids = set(
                reward_orders.filtered(lambda o: o.state != 'cancelled').mapped('reward_id').ids
            )
            ideas = request.env['op.student.idea'].sudo().search([])
            voted_idea_ids = set(
                request.env['op.student.idea.vote'].sudo().search([
                    ('voter_id', '=', student.id),
                ]).mapped('idea_id').ids
            )
        else:
            matching_jobs = Job.browse()
            job_conflicts = {}
            applied_job_ids = set()
            active_elections = Election.browse()
            voted_election_ids = set()
            problems = Problem.browse()
            exam_results = request.env['op.result.line'].browse()
            reward_orders = request.env['op.campus.reward.order'].browse()
            redeemed_reward_ids = set()
            ideas = request.env['op.student.idea'].browse()
            voted_idea_ids = set()

        return request.render('openeducat_student_jobs.campus_profile_page', {
            'active_nav': 'profile',
            'tab': tab,
            'student': student,
            'matching_jobs': matching_jobs,
            'job_conflicts': job_conflicts,
            'applied_job_ids': applied_job_ids,
            'active_elections': active_elections,
            'voted_election_ids': voted_election_ids,
            'problems': problems,
            'rewards': Reward.search([('active', '=', True)]),
            'reward_orders': reward_orders,
            'redeemed_reward_ids': redeemed_reward_ids,
            'ideas': ideas,
            'voted_idea_ids': voted_idea_ids,
            'week_days': week_days,
            'sessions_by_day': sessions_by_day,
            'exam_results': exam_results,
            'msg': msg,
            'err': err,
        })
