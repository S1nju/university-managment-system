from odoo import _, api, fields, models


class OpStudent(models.Model):
    _inherit = 'op.student'

    representative_level = fields.Selection([
        ('none', 'None'),
        ('class', 'Head of Class'),
        ('promo', 'Head of Promo'),
        ('school', 'Head of All School Students'),
    ], string='Representative Role', default='none', tracking=True)
    represented_batch_id = fields.Many2one(
        'op.batch', string='Represented Class / Batch', tracking=True)
    represented_course_id = fields.Many2one(
        'op.course', string='Represented Promo / Course', tracking=True)
    is_representative = fields.Boolean(
        string='Is Elected Representative',
        compute='_compute_is_representative', store=True)

    active_election_ids = fields.Many2many(
        'op.student.election', string='Active Elections',
        compute='_compute_active_election_ids')
    active_election_count = fields.Integer(
        string='Active Elections Count',
        compute='_compute_active_election_ids')
    reported_problem_ids = fields.One2many(
        'op.student.problem', 'reporter_id', string='Reported Problems')
    reported_problem_count = fields.Integer(
        string='Reported Problems Count',
        compute='_compute_reported_problem_count')

    @api.depends('representative_level')
    def _compute_is_representative(self):
        for rec in self:
            rec.is_representative = rec.representative_level not in (False, 'none')

    def _compute_active_election_ids(self):
        active_elections = self.env['op.student.election'].search([('state', '=', 'active')])
        for rec in self:
            eligible = active_elections.filtered(lambda e: e.is_student_eligible(rec))
            rec.active_election_ids = eligible
            rec.active_election_count = len(eligible)

    @api.depends('reported_problem_ids')
    def _compute_reported_problem_count(self):
        for rec in self:
            rec.reported_problem_count = len(rec.reported_problem_ids)

    def action_open_active_elections(self):
        self.ensure_one()
        return {
            'name': _('Active Elections'),
            'type': 'ir.actions.act_window',
            'res_model': 'op.student.election',
            'view_mode': 'list,form',
            'domain': [('id', 'in', self.active_election_ids.ids)],
        }

    def action_report_problem(self):
        self.ensure_one()
        return {
            'name': _('Report a Problem'),
            'type': 'ir.actions.act_window',
            'res_model': 'op.student.problem',
            'view_mode': 'form',
            'context': {'default_reporter_id': self.id},
        }
