from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class OpCampusReward(models.Model):
    _name = 'op.campus.reward'
    _description = 'University Campus Reward Store Item'
    _order = 'points_cost asc, id desc'

    name = fields.Char(string='Reward Name', required=True)
    category = fields.Selection([
        ('equipment', 'Old PCs & Hardware'),
        ('academic', 'Exam Bonus Points'),
        ('campus', 'Campus Perks & Lab Access'),
        ('merch', 'ENPO Merchandise'),
    ], string='Category', default='equipment', required=True)
    points_cost = fields.Integer(string='Points Cost', required=True, default=100)
    stock_qty = fields.Integer(string='Available Stock', required=True, default=5)
    image_1920 = fields.Image(string='Product Image', max_width=1024, max_height=1024)
    image_url = fields.Char(string='Static Image Path')
    description = fields.Text(string='Description')
    active = fields.Boolean(default=True)


class OpCampusRewardOrder(models.Model):
    _name = 'op.campus.reward.order'
    _description = 'Student Reward Redemption Order'
    _inherit = ['mail.thread']
    _order = 'create_date desc, id desc'

    reference = fields.Char(string='Reference', readonly=True, copy=False, default='New')
    student_id = fields.Many2one(
        'op.student', string='Student', required=True, ondelete='cascade')
    reward_id = fields.Many2one(
        'op.campus.reward', string='Reward Item', required=True)
    points_spent = fields.Integer(string='Points Spent', required=True)
    state = fields.Selection([
        ('pending', 'Pending Pickup / Validation'),
        ('approved', 'Approved'),
        ('delivered', 'Delivered'),
        ('cancelled', 'Cancelled'),
    ], string='Status', default='pending', required=True, tracking=True)
    note = fields.Text(string='Notes')

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('reference', 'New') == 'New':
                vals['reference'] = self.env['ir.sequence'].next_by_code('op.campus.reward.order') or 'New'
            reward = self.env['op.campus.reward'].browse(vals.get('reward_id'))
            student = self.env['op.student'].browse(vals.get('student_id'))
            cost = vals.get('points_spent') or reward.points_cost
            vals['points_spent'] = cost
            if reward.stock_qty <= 0:
                raise ValidationError(_('Sorry, "%s" is out of stock.') % reward.name)
            existing = self.search([
                ('student_id', '=', student.id),
                ('reward_id', '=', reward.id),
                ('state', '!=', 'cancelled'),
            ], limit=1)
            if existing:
                raise ValidationError(_('You have already redeemed "%s".') % reward.name)
            if student.campus_points < cost:
                raise ValidationError(
                    _('Not enough Campus Points! You have %s pts but need %s pts.') % (student.campus_points, cost))
            reward.sudo().write({'stock_qty': reward.stock_qty - 1})
        return super().create(vals_list)

    def action_approve(self):
        self.write({'state': 'approved'})

    def action_deliver(self):
        self.write({'state': 'delivered'})

    def action_cancel(self):
        for rec in self:
            if rec.state != 'cancelled':
                rec.reward_id.sudo().write({'stock_qty': rec.reward_id.stock_qty + 1})
                rec.state = 'cancelled'
