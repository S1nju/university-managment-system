from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError


class OpStudentElection(models.Model):
    _name = 'op.student.election'
    _description = 'Student Representative Election'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'start_date desc, id desc'

    name = fields.Char(string='Election Title', required=True, tracking=True)
    level = fields.Selection([
        ('class', 'Head of Class'),
        ('promo', 'Head of Promo'),
        ('school', 'Head of All School Students'),
    ], string='Representative Level', required=True, default='class', tracking=True)
    batch_id = fields.Many2one(
        'op.batch', string='Class / Batch', tracking=True)
    course_id = fields.Many2one(
        'op.course', string='Promo / Course', tracking=True)
    department_id = fields.Many2one(
        'op.department', string='Department',
        compute='_compute_department_id', store=True, readonly=False, tracking=True)
    academic_year_id = fields.Many2one(
        'op.academic.year', string='Academic Year', tracking=True)
    start_date = fields.Datetime(
        string='Start Date', default=fields.Datetime.now, required=True, tracking=True)
    end_date = fields.Datetime(string='End Date', tracking=True)
    state = fields.Selection([
        ('draft', 'Draft'),
        ('active', 'Active'),
        ('closed', 'Closed'),
        ('cancelled', 'Cancelled'),
    ], string='Status', default='draft', required=True, tracking=True)
    candidate_ids = fields.One2many(
        'op.student.election.candidate', 'election_id', string='Candidates')
    vote_ids = fields.One2many(
        'op.student.election.vote', 'election_id', string='Votes')
    total_votes = fields.Integer(
        string='Total Votes', compute='_compute_vote_stats', store=True)
    winner_id = fields.Many2one(
        'op.student', string='Elected Representative', readonly=True, tracking=True)
    user_has_voted = fields.Boolean(
        string='You Have Voted', compute='_compute_user_has_voted')

    @api.depends('batch_id', 'batch_id.course_id', 'course_id', 'course_id.department_id', 'level')
    def _compute_department_id(self):
        for rec in self:
            if rec.level == 'class' and rec.batch_id:
                rec.course_id = rec.batch_id.course_id
                rec.department_id = rec.batch_id.course_id.department_id
            elif rec.level == 'promo' and rec.course_id:
                rec.department_id = rec.course_id.department_id
            elif rec.level == 'school':
                rec.department_id = False

    @api.depends('vote_ids')
    def _compute_vote_stats(self):
        for rec in self:
            rec.total_votes = len(rec.vote_ids)

    def _compute_user_has_voted(self):
        student = self.env['op.student'].search(
            [('user_id', '=', self.env.uid)], limit=1)
        for rec in self:
            if not student:
                rec.user_has_voted = False
            else:
                rec.user_has_voted = bool(
                    rec.vote_ids.filtered(lambda v: v.voter_id == student))

    @api.constrains('level', 'batch_id', 'course_id')
    def _check_scope(self):
        for rec in self:
            if rec.level == 'class' and not rec.batch_id:
                raise ValidationError(_('Please select a Class / Batch for a Head of Class election.'))
            if rec.level == 'promo' and not rec.course_id:
                raise ValidationError(_('Please select a Promo / Course for a Head of Promo election.'))

    @api.constrains('start_date', 'end_date')
    def _check_dates(self):
        for rec in self:
            if rec.end_date and rec.start_date and rec.end_date < rec.start_date:
                raise ValidationError(_('End Date cannot be earlier than Start Date.'))

    def is_student_eligible(self, student):
        """Return True if the given student is eligible to vote in this election."""
        self.ensure_one()
        if not student or not student.active:
            return False
        if self.level == 'school':
            return True
        courses = student.course_detail_ids.filtered(lambda c: c.state == 'running')
        if self.level == 'class':
            return bool(courses.filtered(lambda c: c.batch_id == self.batch_id))
        if self.level == 'promo':
            return bool(courses.filtered(lambda c: c.course_id == self.course_id))
        return False

    def action_start(self):
        for rec in self:
            if not rec.candidate_ids:
                raise UserError(_('Add at least one candidate before starting the election.'))
            rec.state = 'active'

    def action_close(self):
        for rec in self:
            if rec.state != 'active':
                continue
            winner_candidate = rec.candidate_ids.sorted(
                key=lambda c: c.vote_count, reverse=True)[:1]
            if winner_candidate and winner_candidate.vote_count > 0:
                winner = winner_candidate.student_id
                rec.winner_id = winner
                # Clear previous holder of the exact same mandate
                domain = [('representative_level', '=', rec.level)]
                if rec.level == 'class':
                    domain.append(('represented_batch_id', '=', rec.batch_id.id))
                elif rec.level == 'promo':
                    domain.append(('represented_course_id', '=', rec.course_id.id))
                prev_holders = self.env['op.student'].search(domain)
                prev_holders.write({
                    'representative_level': 'none',
                    'represented_batch_id': False,
                    'represented_course_id': False,
                })
                winner.write({
                    'representative_level': rec.level,
                    'represented_batch_id': rec.batch_id.id if rec.level == 'class' else False,
                    'represented_course_id': (
                        rec.course_id.id if rec.level in ('class', 'promo') and rec.course_id
                        else False
                    ),
                })
            rec.state = 'closed'

    def action_cancel(self):
        self.write({'state': 'cancelled'})

    def action_reset_draft(self):
        self.write({'state': 'draft', 'winner_id': False})


class OpStudentElectionCandidate(models.Model):
    _name = 'op.student.election.candidate'
    _description = 'Student Election Candidate'
    _order = 'vote_count desc, id asc'

    election_id = fields.Many2one(
        'op.student.election', string='Election', required=True, ondelete='cascade')
    student_id = fields.Many2one(
        'op.student', string='Candidate Student', required=True)
    manifesto = fields.Text(string='Program / Manifesto')
    vote_ids = fields.One2many(
        'op.student.election.vote', 'candidate_id', string='Votes')
    vote_count = fields.Integer(
        string='Votes', compute='_compute_vote_count', store=True)

    _sql_constraints = [
        ('unique_candidate_per_election',
         'unique(election_id, student_id)',
         'A student can only be a candidate once in the same election!'),
    ]

    @api.depends('vote_ids')
    def _compute_vote_count(self):
        for rec in self:
            rec.vote_count = len(rec.vote_ids)

    def action_vote(self):
        """Cast a vote for this candidate as the logged-in student."""
        self.ensure_one()
        student = self.env['op.student'].search(
            [('user_id', '=', self.env.uid)], limit=1)
        if not student:
            raise UserError(_('Your user account is not linked to a Student profile.'))
        self.env['op.student.election.vote'].create({
            'election_id': self.election_id.id,
            'voter_id': student.id,
            'candidate_id': self.id,
        })
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Vote Recorded'),
                'message': _('Your vote for %s has been recorded.') % self.student_id.name,
                'type': 'success',
                'sticky': False,
            },
        }


class OpStudentElectionVote(models.Model):
    _name = 'op.student.election.vote'
    _description = 'Student Election Vote'
    _order = 'vote_date desc'

    election_id = fields.Many2one(
        'op.student.election', string='Election', required=True, ondelete='cascade')
    voter_id = fields.Many2one(
        'op.student', string='Voter', required=True, ondelete='cascade')
    candidate_id = fields.Many2one(
        'op.student.election.candidate', string='Candidate', required=True, ondelete='cascade')
    vote_date = fields.Datetime(
        string='Vote Date', default=fields.Datetime.now, required=True)

    _sql_constraints = [
        ('unique_vote_per_student_election',
         'unique(election_id, voter_id)',
         'Each student can only vote once per election!'),
    ]

    @api.constrains('election_id', 'voter_id', 'candidate_id')
    def _check_vote_validity(self):
        for rec in self:
            if rec.election_id.state != 'active':
                raise ValidationError(_('You can only vote in an active election.'))
            if rec.candidate_id.election_id != rec.election_id:
                raise ValidationError(_('Selected candidate does not belong to this election.'))
            if not rec.election_id.is_student_eligible(rec.voter_id):
                raise ValidationError(_('This student is not eligible to vote in this election.'))
