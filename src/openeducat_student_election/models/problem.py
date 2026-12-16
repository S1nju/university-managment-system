from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class OpStudentProblem(models.Model):
    _name = 'op.student.problem'
    _description = 'Student Representative Problem Report'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'create_date desc, id desc'

    reference = fields.Char(
        string='Reference', readonly=True, copy=False, default='New')
    name = fields.Char(string='Subject', required=True, tracking=True)
    description = fields.Text(string='Description', required=True)
    category = fields.Selection([
        ('academic', 'Academic / Courses'),
        ('facility', 'Classroom / Facilities'),
        ('discipline', 'Discipline / Conduct'),
        ('administrative', 'Administrative'),
        ('other', 'Other'),
    ], string='Category', default='academic', required=True, tracking=True)
    priority = fields.Selection([
        ('0', 'Low'),
        ('1', 'Normal'),
        ('2', 'High'),
        ('3', 'Urgent'),
    ], string='Priority', default='1', tracking=True)

    reporter_id = fields.Many2one(
        'op.student', string='Reported By', required=True,
        default=lambda self: self.env['op.student'].search(
            [('user_id', '=', self.env.uid)], limit=1),
        tracking=True)
    reporter_level = fields.Selection([
        ('class', 'Head of Class'),
        ('promo', 'Head of Promo'),
        ('school', 'Head of All School Students'),
    ], string='Representative Level', compute='_compute_reporter_scope',
        store=True, readonly=False, required=True, tracking=True)

    batch_id = fields.Many2one(
        'op.batch', string='Class / Batch',
        compute='_compute_reporter_scope', store=True, readonly=False)
    course_id = fields.Many2one(
        'op.course', string='Promo / Course',
        compute='_compute_reporter_scope', store=True, readonly=False)
    department_id = fields.Many2one(
        'op.department', string='Department',
        compute='_compute_reporter_scope', store=True, readonly=False, tracking=True)
    department_head_id = fields.Many2one(
        'op.faculty', string='Head of Department',
        related='department_id.head_id', store=True, readonly=True)

    promo_head_ids = fields.Many2many(
        'op.student', 'op_problem_promo_head_rel', 'problem_id', 'student_id',
        string='Visible to Head of Promo', compute='_compute_escalation_recipients', store=True)
    school_head_ids = fields.Many2many(
        'op.student', 'op_problem_school_head_rel', 'problem_id', 'student_id',
        string='Visible to Head of All Students', compute='_compute_escalation_recipients', store=True)
    visible_to_summary = fields.Char(
        string='Visible To', compute='_compute_visible_to_summary')

    state = fields.Selection([
        ('reported', 'Reported'),
        ('in_review', 'In Review'),
        ('escalated', 'Escalated'),
        ('resolved', 'Resolved'),
        ('closed', 'Closed'),
    ], string='Status', default='reported', required=True, tracking=True)
    resolution_note = fields.Text(string='Resolution / Response', tracking=True)
    resolved_by_id = fields.Many2one('res.users', string='Resolved By', readonly=True)
    resolved_date = fields.Datetime(string='Resolved Date', readonly=True)

    @api.depends('reporter_id')
    def _compute_reporter_scope(self):
        for rec in self:
            student = rec.reporter_id
            if not student:
                continue
            if student.representative_level in ('class', 'promo', 'school'):
                rec.reporter_level = student.representative_level
            if student.represented_batch_id:
                rec.batch_id = student.represented_batch_id
                rec.course_id = student.represented_batch_id.course_id
                rec.department_id = student.represented_batch_id.course_id.department_id
            elif student.represented_course_id:
                rec.course_id = student.represented_course_id
                rec.department_id = student.represented_course_id.department_id

    @api.depends('reporter_level', 'course_id')
    def _compute_escalation_recipients(self):
        Student = self.env['op.student'].sudo()
        school_heads = Student.search([('representative_level', '=', 'school')])
        for rec in self:
            if rec.reporter_level == 'class':
                rec.promo_head_ids = Student.search([
                    ('representative_level', '=', 'promo'),
                    ('represented_course_id', '=', rec.course_id.id),
                ]) if rec.course_id else Student.browse()
                rec.school_head_ids = school_heads
            elif rec.reporter_level == 'promo':
                rec.promo_head_ids = Student.browse()
                rec.school_head_ids = school_heads
            else:
                rec.promo_head_ids = Student.browse()
                rec.school_head_ids = Student.browse()

    @api.depends('reporter_level')
    def _compute_visible_to_summary(self):
        mapping = {
            'class': _('Head of Promo, Head of All Students, Head of Department, Administrators'),
            'promo': _('Head of All Students, Head of Department, Administrators'),
            'school': _('Head of Department (if set), Administrators'),
        }
        for rec in self:
            rec.visible_to_summary = mapping.get(rec.reporter_level, _('Administrators'))

    @api.constrains('reporter_id')
    def _check_reporter_is_representative(self):
        for rec in self:
            if rec.reporter_id and rec.reporter_id.representative_level == 'none':
                raise ValidationError(
                    _('Only elected student representatives (Head of Class, Promo, or School) can report problems.'))

    @api.model_create_multi
    def create(self, vals_list):
        Student = self.env['op.student'].sudo()
        for vals in vals_list:
            if vals.get('reference', 'New') == 'New':
                vals['reference'] = self.env['ir.sequence'].next_by_code('op.student.problem') or 'New'
            if not vals.get('reporter_level') and vals.get('reporter_id'):
                student = Student.browse(vals['reporter_id'])
                if student.exists():
                    if student.representative_level in ('class', 'promo', 'school'):
                        vals['reporter_level'] = student.representative_level
                    if student.represented_batch_id:
                        vals.setdefault('batch_id', student.represented_batch_id.id)
                        vals.setdefault('course_id', student.represented_batch_id.course_id.id)
                        vals.setdefault('department_id', student.represented_batch_id.course_id.department_id.id)
                    elif student.represented_course_id:
                        vals.setdefault('course_id', student.represented_course_id.id)
                        vals.setdefault('department_id', student.represented_course_id.department_id.id)
        return super().create(vals_list)

    def action_review(self):
        self.write({'state': 'in_review'})

    def action_escalate(self):
        self.write({'state': 'escalated'})

    def action_resolve(self):
        self.write({
            'state': 'resolved',
            'resolved_by_id': self.env.uid,
            'resolved_date': fields.Datetime.now(),
        })

    def action_close(self):
        self.write({'state': 'closed'})
