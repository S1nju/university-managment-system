from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError


class OpStudentJobProfile(models.Model):
    _name = 'op.student.job.profile'
    _description = 'Target Student Profile Tag'
    _order = 'name'

    name = fields.Char(string='Profile Name', required=True)
    color = fields.Integer(string='Color Index')

    _sql_constraints = [
        ('unique_profile_name', 'unique(name)', 'Profile name must be unique!'),
    ]


class OpStudentJob(models.Model):
    _name = 'op.student.job'
    _description = 'Student Side Job Offer'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'create_date desc, id desc'

    reference = fields.Char(
        string='Reference', readonly=True, copy=False, default='New')
    name = fields.Char(string='Job Title', required=True, tracking=True)
    company_id = fields.Many2one(
        'op.partner.company', string='Company', required=True, tracking=True)
    company_type = fields.Selection(
        related='company_id.company_type', string='Company Type', store=True, readonly=True)
    project_type = fields.Selection([
        ('paid', 'Paid'),
        ('associative', 'Associative'),
        ('civil', 'Civil'),
        ('charity', 'Charity'),
    ], string='Project Type', default='paid', required=True, tracking=True)
    description = fields.Text(string='Job Description & Requirements', required=True)

    schedule_type = fields.Selection([
        ('part_time', 'Part-Time'),
        ('weekend', 'Weekends Only'),
        ('evening', 'Evenings'),
        ('flexible', 'Flexible / Remote'),
        ('internship', 'Side Project / Internship'),
    ], string='Schedule Type', default='part_time', required=True, tracking=True)
    time_slot = fields.Char(
        string='Time / Schedule Details',
        help='e.g. Mon & Wed 14:00-18:00, or 10h/week flexible')
    hours_per_week = fields.Float(string='Hours / Week', default=12.0)
    start_date = fields.Date(string='Start Date')
    end_date = fields.Date(string='End Date')
    location = fields.Char(string='Location / Remote', default='On-site / Hybrid')
    compensation = fields.Char(string='Compensation / Stipend')
    points_reward = fields.Integer(string='Campus Points Reward', default=150)
    max_candidates = fields.Integer(string='Max Candidates', default=3)
    image_1920 = fields.Image(string='Job Photo', max_width=1024, max_height=1024)
    work_day = fields.Selection([
        ('Monday', 'Monday'),
        ('Tuesday', 'Tuesday'),
        ('Wednesday', 'Wednesday'),
        ('Thursday', 'Thursday'),
        ('Friday', 'Friday'),
        ('Saturday', 'Saturday'),
        ('Sunday', 'Sunday'),
    ], string='Primary Work Day')
    start_hour = fields.Float(string='Start Hour (24h)', default=14.0)
    end_hour = fields.Float(string='End Hour (24h)', default=18.0)

    target_profile_ids = fields.Many2many(
        'op.student.job.profile', string='Target Student Profiles')

    # University Admin Assignment
    department_ids = fields.Many2many(
        'op.department', string='Assigned Departments', tracking=True)
    course_ids = fields.Many2many(
        'op.course', string='Assigned Specialties / Courses', tracking=True)

    state = fields.Selection([
        ('draft', 'Draft'),
        ('submitted', 'Pending University Approval'),
        ('approved', 'Approved & Published'),
        ('rejected', 'Rejected'),
        ('closed', 'Closed'),
    ], string='Status', default='draft', required=True, tracking=True)
    validated_by_id = fields.Many2one('res.users', string='Approved By', readonly=True)
    validated_date = fields.Datetime(string='Approved Date', readonly=True)
    admin_note = fields.Text(string='University Admin Note')

    application_ids = fields.One2many(
        'op.student.job.application', 'job_id', string='Applications')
    application_count = fields.Integer(
        string='Applications', compute='_compute_application_count')
    accepted_count = fields.Integer(
        string='Accepted Candidates', compute='_compute_application_count')

    @api.depends('application_ids', 'application_ids.state')
    def _compute_application_count(self):
        for rec in self:
            rec.application_count = len(rec.application_ids)
            rec.accepted_count = len(
                rec.application_ids.filtered(lambda a: a.state in ('accepted', 'done')))

    @api.constrains('company_id')
    def _check_company_validated(self):
        for rec in self:
            if rec.company_id and rec.company_id.state != 'validated':
                raise ValidationError(
                    _('Only validated companies can post side jobs. Please wait for administrator approval.'))

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('reference', 'New') == 'New':
                vals['reference'] = self.env['ir.sequence'].next_by_code('op.student.job') or 'New'
        return super().create(vals_list)

    def action_submit(self):
        for rec in self:
            if rec.company_id.state != 'validated':
                raise UserError(_('Your company must be validated before submitting a job.'))
            rec.state = 'submitted'

    def action_approve(self):
        for rec in self:
            if not rec.department_ids and not rec.course_ids:
                raise UserError(
                    _('Please assign at least one Department or Specialty/Course before publishing.'))
            rec.write({
                'state': 'approved',
                'validated_by_id': self.env.uid,
                'validated_date': fields.Datetime.now(),
            })

    def action_reject(self):
        self.write({'state': 'rejected'})

    def action_close(self):
        self.write({'state': 'closed'})

    def action_reset_draft(self):
        self.write({'state': 'draft', 'validated_by_id': False, 'validated_date': False})

    def is_job_matching_student(self, student):
        """Return True if this approved job matches the student's department or course/specialty."""
        self.ensure_one()
        if self.state != 'approved' or not student:
            return False
        if not self.department_ids and not self.course_ids:
            return True
        running_courses = student.course_detail_ids.filtered(lambda c: c.state == 'running')
        student_courses = running_courses.mapped('course_id')
        student_depts = student_courses.mapped('department_id')
        if self.course_ids and (student_courses & self.course_ids):
            return True
        if self.department_ids and (student_depts & self.department_ids):
            return True
        return False

    def check_timetable_conflict(self, student):
        """Return a list of conflicting op.session descriptions if job schedule overlaps student's timetable."""
        self.ensure_one()
        if not student or not self.work_day or not self.end_hour:
            return []
        running_batches = student.course_detail_ids.filtered(
            lambda c: c.state == 'running' and c.batch_id
        ).mapped('batch_id')
        if not running_batches:
            return []
        sessions = self.env['op.session'].sudo().search([
            ('batch_id', 'in', running_batches.ids),
            ('state', '!=', 'cancel'),
            ('type', '=', self.work_day),
        ])
        conflicts = []
        for sess in sessions:
            if not sess.start_datetime or not sess.end_datetime:
                continue
            s_start = sess.start_datetime.hour + sess.start_datetime.minute / 60.0
            s_end = sess.end_datetime.hour + sess.end_datetime.minute / 60.0
            if self.start_hour < s_end and self.end_hour > s_start:
                conflicts.append(
                    '%s %02d:%02d-%02d:%02d (%s)' % (
                        self.work_day,
                        sess.start_datetime.hour, sess.start_datetime.minute,
                        sess.end_datetime.hour, sess.end_datetime.minute,
                        sess.subject_id.name or sess.name,
                    )
                )
        return conflicts


class OpStudentJobApplication(models.Model):
    _name = 'op.student.job.application'
    _description = 'Student Job Application'
    _inherit = ['mail.thread']
    _order = 'create_date desc, id desc'

    job_id = fields.Many2one(
        'op.student.job', string='Job Offer', required=True, ondelete='cascade')
    company_id = fields.Many2one(
        'op.partner.company', string='Company',
        related='job_id.company_id', store=True, readonly=True)
    student_id = fields.Many2one(
        'op.student', string='Student', required=True, ondelete='cascade',
        default=lambda self: self.env['op.student'].search(
            [('user_id', '=', self.env.uid)], limit=1))
    student_numeric_id = fields.Char(
        string='Student Numeric ID', related='student_id.student_numeric_id',
        store=True, readonly=True)
    cv_file = fields.Binary(string='Attached CV', attachment=True)
    cv_filename = fields.Char(string='CV Filename')
    motivation = fields.Text(string='Cover Note / Availability')
    state = fields.Selection([
        ('submitted', 'Submitted'),
        ('shortlisted', 'Shortlisted'),
        ('accepted', 'Accepted'),
        ('done', 'Completed'),
        ('rejected', 'Rejected'),
    ], string='Status', default='submitted', required=True, tracking=True)

    _sql_constraints = [
        ('unique_application_per_student_job',
         'unique(job_id, student_id)',
         'You have already applied to this job offer!'),
    ]

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('student_id') and not vals.get('cv_file'):
                student = self.env['op.student'].sudo().browse(vals['student_id'])
                if student.cv_file:
                    vals['cv_file'] = student.cv_file
                    vals['cv_filename'] = student.cv_filename or 'cv.pdf'
                else:
                    raise ValidationError(_('Please attach your CV / Resume before applying to a job.'))
        return super().create(vals_list)

    def action_shortlist(self):
        self.write({'state': 'shortlisted'})

    def action_accept(self):
        for rec in self:
            job = rec.job_id
            if job.max_candidates and job.accepted_count >= job.max_candidates:
                raise UserError(_('This job has already reached its maximum number of candidates (%s).') % job.max_candidates)
            rec.write({'state': 'accepted'})
            if job.max_candidates and job.accepted_count >= job.max_candidates:
                job.sudo().write({'state': 'closed'})

    def action_mark_done(self):
        self.write({'state': 'done'})

    def action_reject(self):
        self.write({'state': 'rejected'})
