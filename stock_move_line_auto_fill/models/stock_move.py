# Copyright 2017 Pedro M. Baeza <pedro.baeza@tecnativa.com>
# Copyright 2018 David Vidal <david.vidal@tecnativa.com>
# Copyright 2020 Tecnativa - Sergio Teruel
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from odoo import models


class StockMove(models.Model):
    _inherit = "stock.move"

    def _get_auto_fill_flag(self):
        return self.picking_id.auto_fill_operation

    def _get_avoid_lot_assignment_flag(self):
        return self.picking_id.picking_type_id.avoid_lot_assignment

    def _prepare_move_line_vals(self, quantity=None, reserved_quant=None):
        """
        Auto-assign as picked the quantity proposed for the lots.
        Keep this method to avoid extra write after picking _action_assign
        """
        self.ensure_one()
        res = super()._prepare_move_line_vals(quantity, reserved_quant)
        if not self._get_auto_fill_flag() or not self._should_bypass_reservation():
            # Reserved moves are picked in _action_assign once fully assigned
            return res
        if self._get_avoid_lot_assignment_flag() and res.get("lot_id"):
            return res
        if res.get("quantity") and self._get_picked_quantity() != self.product_uom_qty:
            # Not pick extra moves in over processed quantities
            res.update({"picked": True})
        return res

    def _action_assign(self, force_qty=False):
        """
        Mark as picked the reserved quantity of the fully assigned moves.
        Picking a partially reserved move would block its later reservation.
        """
        res = super()._action_assign(force_qty=force_qty)
        for line in self.filtered(lambda m: m.state == "assigned"):
            if not line._get_auto_fill_flag():
                continue
            lines_to_update = line.move_line_ids.filtered(lambda l: not l.picked)
            for move_line in lines_to_update:
                if not line._get_avoid_lot_assignment_flag() or not move_line.lot_id:
                    move_line.picked = True
        return res
