from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class OpStudent(models.Model):
    _inherit = 'op.student'

    student_numeric_id = fields.Char(
        string='Numeric ID', copy=False, tracking=True,
        help='Numeric university identification number used for job applications.')
    cv_file = fields.Binary(string='CV / Resume', attachment=True)
    cv_filename = fields.Char(string='CV Filename')

    _sql_constraints = [
        ('unique_student_numeric_id',
         'unique(student_numeric_id)',
         'Student Numeric ID must be unique!'),
    ]

    @api.constrains('student_numeric_id')
    def _check_student_numeric_id(self):
        for rec in self:
            if rec.student_numeric_id and not rec.student_numeric_id.isdigit():
                raise ValidationError(_('Student Numeric ID must contain digits only.'))

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get('student_numeric_id'):
                vals['student_numeric_id'] = self.env['ir.sequence'].next_by_code('op.student.numeric.id') or False
        return super().create(vals_list)

    matching_job_ids = fields.Many2many(
        'op.student.job', string='Recommended Side Jobs',
        compute='_compute_matching_job_ids')
    matching_job_count = fields.Integer(
        string='Matching Jobs', compute='_compute_matching_job_ids')
    job_application_ids = fields.One2many(
        'op.student.job.application', 'student_id', string='Job Applications')
    job_application_count = fields.Integer(
        string='Applications', compute='_compute_job_application_count')
    bonus_points = fields.Integer(string='Bonus Campus Points', default=0)
    reward_order_ids = fields.One2many(
        'op.campus.reward.order', 'student_id', string='Reward Orders')
    campus_points = fields.Integer(
        string='Campus Points Balance', compute='_compute_campus_points')

    @api.depends(
        'bonus_points',
        'job_application_ids.state',
        'job_application_ids.job_id.points_reward',
        'reward_order_ids.state',
        'reward_order_ids.points_spent',
    )
    def _compute_campus_points(self):
        for rec in self:
            earned = sum(
                app.job_id.points_reward
                for app in rec.job_application_ids
                if app.state == 'accepted'
            )
            spent = sum(
                order.points_spent
                for order in rec.reward_order_ids
                if order.state != 'cancelled'
            )
            rec.campus_points = rec.bonus_points + earned - spent

    def _compute_matching_job_ids(self):
        approved_jobs = self.env['op.student.job'].search([('state', '=', 'approved')])
        for rec in self:
            matched = approved_jobs.filtered(lambda j: j.is_job_matching_student(rec))
            rec.matching_job_ids = matched
            rec.matching_job_count = len(matched)

    @api.depends('job_application_ids')
    def _compute_job_application_count(self):
        for rec in self:
            rec.job_application_count = len(rec.job_application_ids)

    def action_open_matching_jobs(self):
        self.ensure_one()
        return {
            'name': _('Recommended Side Jobs'),
            'type': 'ir.actions.act_window',
            'res_model': 'op.student.job',
            'view_mode': 'list,form',
            'domain': [('id', 'in', self.matching_job_ids.ids)],
        }

    def action_open_campus_hub(self):
        return {
            'type': 'ir.actions.act_url',
            'url': '/campus',
            'target': 'self',
        }
