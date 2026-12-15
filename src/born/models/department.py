from odoo import api, fields, models


class OpDepartment(models.Model):
    _inherit = 'op.department'

    description = fields.Text(
        string='Department Description',
        help='Information displayed on the department Born interface.',
    )
    head_faculty_id = fields.Many2one(
        'op.faculty',
        string='Head of Department',
    )
    color = fields.Integer(string='Color Index', default=0)
    born_url = fields.Char(
        string='Born Route',
        compute='_compute_born_url',
    )
    course_count = fields.Integer(
        string='Specialties',
        compute='_compute_born_counts',
    )
    subject_count = fields.Integer(
        string='Subjects',
        compute='_compute_born_counts',
    )
    faculty_count = fields.Integer(
        string='Teachers',
        compute='_compute_born_counts',
    )
    project_count = fields.Integer(
        string='Side Projects',
        compute='_compute_born_counts',
    )
    job_count = fields.Integer(
        string='Available Jobs',
        compute='_compute_born_counts',
    )
    volunteer_job_count = fields.Integer(
        string='Volunteer Jobs',
        compute='_compute_born_counts',
    )
    election_count = fields.Integer(
        string='Active Elections',
        compute='_compute_born_counts',
    )

    @api.depends('code')
    def _compute_born_url(self):
        for dept in self:
            dept.born_url = f'/born/{dept.id}'

    def _compute_born_counts(self):
        Course = self.env['op.course'].sudo()
        Subject = self.env['op.subject'].sudo()
        Faculty = self.env['op.faculty'].sudo()
        Project = self.env['born.project'].sudo()
        Job = self.env['op.student.job'].sudo()
        Election = self.env['op.student.election'].sudo()
        for dept in self:
            dept.course_count = Course.search_count([('department_id', '=', dept.id)])
            dept.subject_count = Subject.search_count([('department_id', '=', dept.id)])
            dept.faculty_count = Faculty.search_count([
                '|',
                ('main_department_id', '=', dept.id),
                ('allowed_department_ids', 'in', [dept.id]),
            ])
            dept.project_count = Project.search_count([('department_id', '=', dept.id)])
            dept.job_count = Job.search_count([
                ('state', '=', 'approved'),
                ('is_volunteer', '=', False),
                '|',
                ('department_ids', 'in', [dept.id]),
                ('department_ids', '=', False),
            ])
            dept.volunteer_job_count = Job.search_count([
                ('state', '=', 'approved'),
                ('is_volunteer', '=', True),
                '|',
                ('department_ids', 'in', [dept.id]),
                ('department_ids', '=', False),
            ])
            dept.election_count = Election.search_count([
                ('state', '=', 'active'),
                '|',
                ('department_id', '=', dept.id),
                ('level', '=', 'school'),
            ])

    def action_open_born(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_url',
            'url': f'/born/{self.id}',
            'target': 'new',
        }
