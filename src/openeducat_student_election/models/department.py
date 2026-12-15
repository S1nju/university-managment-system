from odoo import fields, models


class OpDepartment(models.Model):
    _inherit = 'op.department'

    head_id = fields.Many2one(
        'op.faculty',
        string='Head of Department',
        help='Faculty member acting as Head of this Department.',
    )
