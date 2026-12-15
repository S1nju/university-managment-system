from odoo import api, fields, models


class OpStudentIdea(models.Model):
    _name = 'op.student.idea'
    _description = 'Student Idea & Campus Feedback'
    _inherit = ['mail.thread']
    _order = 'vote_count desc, create_date desc, id desc'

    name = fields.Char(string='Title', required=True, tracking=True)
    idea_type = fields.Selection([
        ('idea', 'Idea / Proposal'),
        ('feedback', 'Campus Feedback'),
    ], string='Type', default='idea', required=True, tracking=True)
    category = fields.Selection([
        ('campus', 'Campus Life'),
        ('academic', 'Academics & Labs'),
        ('jobs', 'Jobs & Internships'),
        ('facilities', 'Facilities'),
        ('other', 'Other'),
    ], string='Category', default='campus', required=True)
    description = fields.Text(string='Details', required=True)
    student_id = fields.Many2one('op.student', string='Proposed By', required=True)
    department_id = fields.Many2one('op.department', string='Department')
    vote_ids = fields.One2many('op.student.idea.vote', 'idea_id', string='Votes')
    vote_count = fields.Integer(string='Votes', compute='_compute_vote_count', store=True)
    state = fields.Selection([
        ('open', 'Open for Voting'),
        ('under_review', 'Under Review'),
        ('approved', 'Approved'),
        ('implemented', 'Implemented'),
    ], string='Status', default='open', required=True, tracking=True)
    admin_response = fields.Text(string='Administration Response')

    @api.depends('vote_ids')
    def _compute_vote_count(self):
        for rec in self:
            rec.vote_count = len(rec.vote_ids)


class OpStudentIdeaVote(models.Model):
    _name = 'op.student.idea.vote'
    _description = 'Student Idea Vote'

    idea_id = fields.Many2one('op.student.idea', string='Idea', required=True, ondelete='cascade')
    voter_id = fields.Many2one('op.student', string='Student', required=True, ondelete='cascade')

    _sql_constraints = [
        ('unique_idea_vote_per_student',
         'unique(idea_id, voter_id)',
         'You have already voted for this idea!'),
    ]
