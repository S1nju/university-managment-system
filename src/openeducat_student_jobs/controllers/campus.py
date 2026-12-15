from odoo import http
from odoo.http import request


class CampusHubController(http.Controller):

    def _get_current_student(self):
        if request.env.user._is_public():
            return request.env['op.student']
        return request.env['op.student'].sudo().search(
            [('user_id', '=', request.env.uid)], limit=1)

    @http.route(['/campus'], type='http', auth='public', website=True)
    def campus_landing(self, msg=None, err=None, **kwargs):
        student = self._get_current_student()
        Job = request.env['op.student.job'].sudo()
        Election = request.env['op.student.election'].sudo()
        Problem = request.env['op.student.problem'].sudo()
        Company = request.env['op.partner.company'].sudo()
        Profile = request.env['op.student.job.profile'].sudo()

        approved_jobs = Job.search([('state', '=', 'approved')])
        if student:
            jobs = approved_jobs.filtered(lambda j: j.is_job_matching_student(student))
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
        else:
            jobs = approved_jobs
            applied_job_ids = set()
            active_elections = Election.search([('state', '=', 'active')])
            voted_election_ids = set()
            problems = Problem.browse()

        my_company = Company.search([('user_id', '=', request.env.uid)], limit=1) if not request.env.user._is_public() else Company.browse()

        return request.render('openeducat_student_jobs.campus_landing_page', {
            'student': student,
            'jobs': jobs,
            'applied_job_ids': applied_job_ids,
            'active_elections': active_elections,
            'voted_election_ids': voted_election_ids,
            'problems': problems,
            'my_company': my_company,
            'job_profiles': Profile.search([]),
            'msg': msg,
            'err': err,
        })

    @http.route(['/campus/job/apply'], type='http', auth='user', website=True, methods=['POST'])
    def campus_job_apply(self, job_id=None, motivation='', **kwargs):
        student = self._get_current_student()
        if not student:
            return request.redirect('/campus?err=No+student+profile+linked+to+your+account')
        try:
            job = request.env['op.student.job'].sudo().browse(int(job_id))
            if not job.exists() or not job.is_job_matching_student(student):
                return request.redirect('/campus?err=Job+is+not+available+for+your+department/specialty')
            request.env['op.student.job.application'].sudo().create({
                'job_id': job.id,
                'student_id': student.id,
                'motivation': motivation or 'Interested in this position.',
            })
            return request.redirect('/campus?msg=Application+submitted+successfully')
        except Exception as e:
            return request.redirect(f'/campus?err={e}')

    @http.route(['/campus/election/vote'], type='http', auth='user', website=True, methods=['POST'])
    def campus_election_vote(self, election_id=None, candidate_id=None, **kwargs):
        student = self._get_current_student()
        if not student:
            return request.redirect('/campus?err=No+student+profile+linked+to+your+account')
        try:
            request.env['op.student.election.vote'].sudo().create({
                'election_id': int(election_id),
                'voter_id': student.id,
                'candidate_id': int(candidate_id),
            })
            return request.redirect('/campus?msg=Your+vote+has+been+recorded')
        except Exception as e:
            return request.redirect(f'/campus?err={e}')

    @http.route(['/campus/problem/report'], type='http', auth='user', website=True, methods=['POST'])
    def campus_problem_report(self, name='', category='academic', priority='1', description='', **kwargs):
        student = self._get_current_student()
        if not student or not student.is_representative:
            return request.redirect('/campus?err=Only+elected+representatives+can+report+problems')
        try:
            request.env['op.student.problem'].sudo().create({
                'name': name,
                'category': category,
                'priority': priority,
                'description': description,
                'reporter_id': student.id,
            })
            return request.redirect('/campus?msg=Problem+reported+and+routed+to+administrators')
        except Exception as e:
            return request.redirect(f'/campus?err={e}')

    @http.route(['/campus/company/register'], type='http', auth='user', website=True, methods=['POST'])
    def campus_company_register(self, name='', industry='', email='', phone='', website_url='', description='', **kwargs):
        try:
            request.env['op.partner.company'].sudo().create({
                'name': name,
                'industry': industry,
                'email': email,
                'phone': phone,
                'website': website_url,
                'description': description,
                'user_id': request.env.uid,
                'state': 'draft',
            })
            return request.redirect('/campus?msg=Company+registered+and+awaiting+admin+validation')
        except Exception as e:
            return request.redirect(f'/campus?err={e}')

    @http.route(['/campus/job/post'], type='http', auth='user', website=True, methods=['POST'])
    def campus_job_post(self, name='', schedule_type='part_time', time_slot='', hours_per_week='10',
                        compensation='', location='', description='', **kwargs):
        company = request.env['op.partner.company'].sudo().search([
            ('user_id', '=', request.env.uid),
            ('state', '=', 'validated'),
        ], limit=1)
        if not company:
            return request.redirect('/campus?err=Only+validated+companies+can+post+jobs')
        try:
            request.env['op.student.job'].sudo().create({
                'name': name,
                'company_id': company.id,
                'schedule_type': schedule_type,
                'time_slot': time_slot,
                'hours_per_week': float(hours_per_week or 10),
                'compensation': compensation,
                'location': location or 'Hybrid',
                'description': description,
                'state': 'submitted',
            })
            return request.redirect('/campus?msg=Job+submitted+for+university+admin+validation')
        except Exception as e:
            return request.redirect(f'/campus?err={e}')
