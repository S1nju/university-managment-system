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
