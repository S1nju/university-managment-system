from odoo import _, api, fields, models


class OpStudent(models.Model):
    _inherit = 'op.student'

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
