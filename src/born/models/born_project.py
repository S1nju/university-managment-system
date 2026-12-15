from odoo import api, fields, models


class BornProject(models.Model):
    _name = 'born.project'
    _description = 'Department Side Project'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'vote_count desc, id desc'

    name = fields.Char(string='Project Title', required=True, tracking=True)
    department_id = fields.Many2one(
        'op.department',
        string='Department',
        required=True,
        tracking=True,
    )
    course_id = fields.Many2one(
        'op.course',
        string='Specialty / Course',
        domain="[('department_id', '=', department_id)]",
        tracking=True,
    )
    supervisor_id = fields.Many2one(
        'op.faculty',
        string='Supervisor (Teacher)',
        tracking=True,
    )
    description = fields.Text(string='Project Description')
    state = fields.Selection(
        [
            ('draft', 'Proposed'),
            ('open', 'Open for Voting'),
            ('selected', 'Chosen'),
            ('done', 'Completed'),
        ],
        string='Status',
        default='open',
        tracking=True,
    )
    is_chosen = fields.Boolean(string='Chosen Project', default=False, tracking=True)
    vote_ids = fields.One2many('born.project.vote', 'project_id', string='Votes')
    vote_count = fields.Integer(
        string='Votes',
        compute='_compute_vote_count',
        store=True,
    )
    color = fields.Integer(string='Color Index', default=0)

    @api.depends('vote_ids')
    def _compute_vote_count(self):
        for project in self:
            project.vote_count = len(project.vote_ids)

    def action_vote(self):
        for project in self:
            existing = self.env['born.project.vote'].search([
                ('project_id', '=', project.id),
                ('user_id', '=', self.env.user.id),
            ], limit=1)
            if not existing:
                self.env['born.project.vote'].create({
                    'project_id': project.id,
                    'user_id': self.env.user.id,
                    'voter_name': self.env.user.name,
                })

    def action_choose_project(self):
        for project in self:
            project.write({
                'is_chosen': True,
                'state': 'selected',
            })


class BornProjectVote(models.Model):
    _name = 'born.project.vote'
    _description = 'Side Project Vote'
    _order = 'create_date desc'

    project_id = fields.Many2one(
        'born.project',
        string='Side Project',
        required=True,
        ondelete='cascade',
    )
    user_id = fields.Many2one(
        'res.users',
        string='Voter',
        default=lambda self: self.env.user,
    )
    student_id = fields.Many2one('op.student', string='Student')
    voter_name = fields.Char(string='Voter Name')
