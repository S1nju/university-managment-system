from odoo import api, fields, models


class OpPartnerCompany(models.Model):
    _name = 'op.partner.company'
    _description = 'Partner Company Profile'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'create_date desc, id desc'

    name = fields.Char(string='Company Name', required=True, tracking=True)
    company_type = fields.Selection([
        ('private', 'Private Company / Startup'),
        ('public', 'Public / State Enterprise'),
        ('association', 'Association / Club'),
        ('ngo', 'Charity / NGO'),
        ('civic', 'Civic / Community Initiative'),
    ], string='Company Type', default='private', required=True, tracking=True)
    industry = fields.Char(string='Industry / Sector', tracking=True)
    registration_number = fields.Char(string='Registration / Tax ID', tracking=True)
    email = fields.Char(string='Email', required=True, tracking=True)
    phone = fields.Char(string='Phone')
    website = fields.Char(string='Website')
    address = fields.Text(string='Address')
    description = fields.Text(string='About Company')

    partner_id = fields.Many2one('res.partner', string='Contact Partner')
    user_id = fields.Many2one(
        'res.users', string='Company Account',
        default=lambda self: self.env.uid, tracking=True)

    state = fields.Selection([
        ('draft', 'Pending Validation'),
        ('validated', 'Validated'),
        ('rejected', 'Rejected'),
    ], string='Status', default='draft', required=True, tracking=True)
    validated_by_id = fields.Many2one('res.users', string='Validated By', readonly=True)
    validated_date = fields.Datetime(string='Validated Date', readonly=True)

    job_ids = fields.One2many('op.student.job', 'company_id', string='Side Jobs')
    job_count = fields.Integer(string='Jobs Count', compute='_compute_job_count')

    @api.depends('job_ids')
    def _compute_job_count(self):
        for rec in self:
            rec.job_count = len(rec.job_ids)

    def action_validate(self):
        self.write({
            'state': 'validated',
            'validated_by_id': self.env.uid,
            'validated_date': fields.Datetime.now(),
        })

    def action_reject(self):
        self.write({'state': 'rejected'})

    def action_reset_draft(self):
        self.write({'state': 'draft', 'validated_by_id': False, 'validated_date': False})
