from odoo import fields, models


class OpStudentJob(models.Model):
    _inherit = 'op.student.job'

    is_volunteer = fields.Boolean(
        string='Volunteer Job',
        default=False,
        tracking=True,
        help='Mark this offer as a campus or community volunteer opportunity.',
    )
