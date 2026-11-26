# Copyright 2017 ACSONE SA/NV
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from odoo.exceptions import UserError
from odoo.tests import common

from odoo.addons.base.tests.common import DISABLED_MAIL_CREATE_CONTEXT


@common.tagged("-at_install", "post_install")
class TestStockPicking(common.TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()

        cls.env = cls.env(context=dict(cls.env.context, **DISABLED_MAIL_CREATE_CONTEXT))

        # models
        cls.picking_model = cls.env["stock.picking"]
        cls.move_model = cls.env["stock.move"]

        # warehouse and picking types
        cls.warehouse = cls.env.ref("stock.warehouse0")
        cls.picking_type_in = cls.warehouse.in_type_id
        cls.picking_type_out = cls.warehouse.out_type_id
        cls.supplier_location = cls.env.ref("stock.stock_location_suppliers")
        cls.customer_location = cls.env.ref("stock.stock_location_customers")

        # Allow all companies for OdooBot user and set default user company
        # to warehouse company
        companies = cls.env["res.company"].search([])
        cls.env.user.company_ids = [(6, 0, companies.ids)]
        cls.env.user.company_id = cls.warehouse.company_id

        # products
        cls.product_8 = cls.env["product.product"].create(
            {"name": "Product 8", "is_storable": True}
        )
        cls.product_9 = cls.env["product.product"].create(
            {"name": "Product 9", "is_storable": True}
        )
        cls.product_10 = cls.env["product.product"].create(
            {"name": "Product 10", "is_storable": True}
        )
        cls.product_11 = cls.env["product.product"].create(
            {"name": "Product 11", "is_storable": True}
        )
        cls.product_12 = cls.env["product.product"].create(
            {"name": "Product 12", "is_storable": True}
        )

        # supplier
        cls.supplier = cls.env["res.partner"].create({"name": "Test supplier"})
        # customer
        cls.customer = cls.env["res.partner"].create({"name": "Test customer"})

        cls.picking = cls.picking_model.with_context(
            default_picking_type_id=cls.picking_type_in.id
        ).create(
            {
                "partner_id": cls.supplier.id,
                "picking_type_id": cls.picking_type_in.id,
                "location_id": cls.supplier_location.id,
            }
        )
        cls.picking_out = cls.picking_model.with_context(
            default_picking_type_id=cls.picking_type_out.id
        ).create(
            {
                "partner_id": cls.customer.id,
                "picking_type_id": cls.picking_type_out.id,
                "location_id": cls.picking_type_out.default_location_src_id.id,
                "location_dest_id": cls.customer_location.id,
            }
        )
        cls.dozen = cls.env.ref("uom.product_uom_dozen")

    def test_compute_action_pack_operation_auto_fill_allowed(self):

        self.move_model.create(
            {
                "product_id": self.product_9.id,
                "picking_id": self.picking.id,
                "picking_type_id": self.picking_type_in.id,
                "product_uom_qty": 1.0,
                "location_id": self.supplier_location.id,
                "location_dest_id": self.picking_type_in.default_location_dest_id.id,
                "uom_id": self.product_9.uom_id.id,
            }
        )

        # the auto fill action isn't available when picking is in draft
        # state.
        self.assertEqual(self.picking.state, "draft")
        self.assertFalse(self.picking.action_pack_op_auto_fill_allowed)

        # the auto fill action isn't available if no pack operation is
        # created.
        self.picking.state = "assigned"
        self.assertFalse(self.picking.action_pack_op_auto_fill_allowed)

        # The auto fill action is available when picking is assigned and
        # the picking have already pack operations.
        self.picking.action_confirm()
        self.assertTrue(self.picking.action_pack_op_auto_fill_allowed)

    def test_check_action_pack_operation_auto_fill_allowed(self):

        self.move_model.create(
            {
                "product_id": self.product_9.id,
                "picking_id": self.picking.id,
                "picking_type_id": self.picking_type_in.id,
                "product_uom_qty": 1.0,
                "location_id": self.supplier_location.id,
                "location_dest_id": self.picking_type_in.default_location_dest_id.id,
                "uom_id": self.product_9.uom_id.id,
            }
        )

        # the auto fill action isn't available when picking is in draft
        # state.
        self.assertEqual(self.picking.state, "draft")
        with self.cr.savepoint(), self.assertRaises(UserError):
            self.picking.action_pack_operation_auto_fill()

        # the auto fill action isn't available if no pack operation is
        # created.
        self.picking.state = "assigned"
        with self.cr.savepoint(), self.assertRaises(UserError):
            self.picking.action_pack_operation_auto_fill()

        # The auto fill action is available when picking is assigned and
        # the picking have already pack operations.
        self.picking.action_confirm()
        self.picking.action_pack_operation_auto_fill()

    def test_action_pack_operation_auto_fill(self):

        # set tracking on the products
        self.picking_type_in.use_create_lots = True
        self.product_8.tracking = "lot"
        self.product_9.tracking = False
        self.product_10.tracking = "serial"
        self.product_11.tracking = False

        self.move_model.create(
            {
                "product_id": self.product_8.id,
                "picking_id": self.picking.id,
                "picking_type_id": self.picking_type_in.id,
                "product_uom_qty": 1.0,
                "location_id": self.supplier_location.id,
                "location_dest_id": self.picking_type_in.default_location_dest_id.id,
                "uom_id": self.product_8.uom_id.id,
            }
        )

        self.move_model.create(
            {
                "product_id": self.product_9.id,
                "picking_id": self.picking.id,
                "picking_type_id": self.picking_type_in.id,
                "product_uom_qty": 1.0,
                "location_id": self.supplier_location.id,
                "location_dest_id": self.picking_type_in.default_location_dest_id.id,
                "uom_id": self.product_9.uom_id.id,
            }
        )

        self.move_model.create(
            {
                "product_id": self.product_10.id,
                "picking_id": self.picking.id,
                "picking_type_id": self.picking_type_in.id,
                "product_uom_qty": 1.0,
                "location_id": self.supplier_location.id,
                "location_dest_id": self.picking_type_in.default_location_dest_id.id,
                "uom_id": self.product_10.uom_id.id,
            }
        )

        self.move_model.create(
            {
                "product_id": self.product_11.id,
                "picking_id": self.picking.id,
                "picking_type_id": self.picking_type_in.id,
                "product_uom_qty": 1.0,
                "location_id": self.supplier_location.id,
                "location_dest_id": self.picking_type_in.default_location_dest_id.id,
                "uom_id": self.product_11.uom_id.id,
            }
        )

        self.move_model.create(
            {
                "product_id": self.product_12.id,
                "picking_id": self.picking.id,
                "picking_type_id": self.picking_type_in.id,
                "product_uom_qty": 1.0,
                "location_id": self.supplier_location.id,
                "location_dest_id": self.picking_type_in.default_location_dest_id.id,
                "uom_id": self.dozen.id,
            }
        )

        self.picking.action_confirm()
        self.assertEqual(self.picking.state, "assigned")
        self.assertEqual(len(self.picking.move_line_ids), 5)

        # At this point for each move we have an operation created.
        product_8_op = self.picking.move_line_ids.filtered(
            lambda p: p.product_id == self.product_8
        )
        self.assertTrue(product_8_op)

        product_9_op = self.picking.move_line_ids.filtered(
            lambda p: p.product_id == self.product_9
        )
        self.assertTrue(product_9_op)

        product_11_op = self.picking.move_line_ids.filtered(
            lambda p: p.product_id == self.product_11
        )
        self.assertTrue(product_11_op)

        product_12_op = self.picking.move_line_ids.filtered(
            lambda p: p.product_id == self.product_12
        )

        # replace the product_id with a pack in for the product_11_op
        # operation
        pack = self.env["stock.package"].create({"name": "PACK-AUTO-FILL"})
        self.env["stock.quant"].with_context(inventory_mode=True).create(
            {
                "product_id": self.product_11.id,
                "inventory_quantity": 1,
                "location_id": self.supplier_location.id,
                "package_id": pack.id,
            }
        )

        product_11_op.write({"package_id": pack.id})

        product_10_op = self.picking.move_line_ids.filtered(
            lambda p: p.product_id == self.product_10
        )
        self.assertTrue(product_10_op)

        # Try to fill all the operation automatically.
        # The expected result is only operations with product_id set and
        # the product_id.tracking == none, are picked.
        self.picking.action_pack_operation_auto_fill()
        self.assertFalse(product_8_op.picked)
        self.assertTrue(product_9_op.picked)
        self.assertFalse(product_10_op.picked)
        self.assertTrue(product_11_op.picked)
        self.assertTrue(product_12_op.picked)

    def test_action_auto_transfer(self):
        # set tracking on the products
        self.picking_type_in.auto_fill_operation = True
        self.product_8.tracking = "lot"
        self.product_9.tracking = False

        self.move_model.create(
            {
                "product_id": self.product_8.id,
                "picking_id": self.picking.id,
                "picking_type_id": self.picking_type_in.id,
                "product_uom_qty": 1.0,
                "location_id": self.supplier_location.id,
                "location_dest_id": self.picking_type_in.default_location_dest_id.id,
                "uom_id": self.product_8.uom_id.id,
            }
        )

        self.move_model.create(
            {
                "product_id": self.product_9.id,
                "picking_id": self.picking.id,
                "picking_type_id": self.picking_type_in.id,
                "product_uom_qty": 1.0,
                "location_id": self.supplier_location.id,
                "location_dest_id": self.picking_type_in.default_location_dest_id.id,
                "uom_id": self.product_9.uom_id.id,
            }
        )

        self.picking.action_assign()

        self.assertEqual(self.picking.state, "assigned")
        self.assertEqual(len(self.picking.move_line_ids), 2)

        # At this point for each move we have an operation created.
        product_8_op = self.picking.move_line_ids.filtered(
            lambda p: p.product_id == self.product_8
        )
        self.assertTrue(product_8_op)

        product_9_op = self.picking.move_line_ids.filtered(
            lambda p: p.product_id == self.product_9
        )
        self.assertTrue(product_9_op)

        # Automatically filled operations are picked.
        self.assertTrue(product_8_op.picked)
        self.assertTrue(product_9_op.picked)

    def test_action_auto_transfer_avoid_assign_lots(self):
        # set tracking on the products
        self.picking_type_out.auto_fill_operation = True
        self.picking_type_out.avoid_lot_assignment = True
        self.product_8.tracking = "lot"
        self.product_9.tracking = False
        self.lot8 = self.env["stock.lot"].create(
            {
                "company_id": self.warehouse.company_id.id,
                "product_id": self.product_8.id,
                "name": "Lot 1",
            }
        )
        self.env["stock.quant"].with_context(inventory_mode=True).create(
            [
                {
                    "product_id": self.product_8.id,
                    "location_id": self.picking_out.location_id.id,
                    "inventory_quantity": 6,
                    "lot_id": self.lot8.id,
                },
                {
                    "product_id": self.product_9.id,
                    "location_id": self.picking_out.location_id.id,
                    "inventory_quantity": 10,
                },
            ]
        )._apply_inventory()
        self.move_model.create(
            {
                "product_id": self.product_8.id,
                "picking_id": self.picking_out.id,
                "picking_type_id": self.picking_type_out.id,
                "product_uom_qty": 1.0,
                "location_id": self.picking_type_out.default_location_src_id.id,
                "location_dest_id": self.customer_location.id,
                "uom_id": self.product_8.uom_id.id,
            }
        )

        self.move_model.create(
            {
                "product_id": self.product_9.id,
                "picking_id": self.picking_out.id,
                "picking_type_id": self.picking_type_out.id,
                "product_uom_qty": 10.0,
                "location_id": self.picking_type_out.default_location_src_id.id,
                "location_dest_id": self.customer_location.id,
                "uom_id": self.product_9.uom_id.id,
            }
        )

        self.picking_out.action_confirm()
        self.picking_out.action_assign()
        self.assertEqual(self.picking_out.state, "assigned")
        self.assertEqual(len(self.picking_out.move_line_ids), 2)
        # At this point for each move we have an operation created.
        product_8_op = self.picking_out.move_line_ids.filtered(
            lambda p: p.product_id == self.product_8
        )
        self.assertTrue(product_8_op)
        product_9_op = self.picking_out.move_line_ids.filtered(
            lambda p: p.product_id == self.product_9
        )
        self.assertTrue(product_9_op)

        # Lots are not auto picked when avoiding lot assignment.
        self.assertFalse(product_8_op.picked)
        self.assertTrue(product_9_op.picked)

    def test_action_assign_replenish_stock(self):
        # Covered case:
        # For a product with less stock than initial demand, check after
        # replenish stock that quantity done is written with initial demand
        # after check availability
        self.picking_type_in.auto_fill_operation = True
        product = self.env["product.product"].create(
            {"name": "Test auto fill", "is_storable": True}
        )
        product_quant = (
            self.env["stock.quant"]
            .with_context(inventory_mode=True)
            .create(
                {
                    "product_id": product.id,
                    "location_id": self.picking_type_out.default_location_src_id.id,
                    "inventory_quantity": 1000.00,
                }
            )
        )
        product_quant._apply_inventory()
        self.move_model.create(
            {
                "product_id": product.id,
                "picking_id": self.picking.id,
                "picking_type_id": self.picking_type_out.id,
                "product_uom_qty": 1500.00,
                "location_id": self.picking_type_out.default_location_src_id.id,
                "location_dest_id": self.customer_location.id,
                "uom_id": product.uom_id.id,
            }
        )
        self.picking.action_assign()
        self.assertEqual(self.picking.state, "assigned")
        self.assertEqual(len(self.picking.move_line_ids), 1)
        # Partially reserved moves are not picked, so they can be completed later
        self.assertEqual(self.picking.move_line_ids.quantity, 1000.00)
        self.assertFalse(self.picking.move_line_ids.picked)
        product_quant.with_context(inventory_mode=True).inventory_quantity = 1500.00
        product_quant.action_apply_inventory()
        self.picking.action_assign()
        self.assertEqual(self.picking.move_line_ids.quantity, 1500.00)
        self.assertTrue(self.picking.move_line_ids.picked)

    def _picking_return(self, picking, qty):
        # Make a return from picking
        return_pick = picking._create_return()
        return_pick.action_assign()
        return_pick.move_ids.quantity = qty
        return_pick.move_ids.picked = True
        return_pick._action_done()
        return return_pick

    def test_return_twice(self):
        # Covered case:
        # Return more than one times not duplicate quant units in stock
        self.picking_type_out.auto_fill_operation = True
        self.picking_type_in.auto_fill_operation = True
        product = self.env["product.product"].create(
            {"name": "Test return", "is_storable": True}
        )
        self.env["stock.quant"].with_context(inventory_mode=True).create(
            [
                {
                    "product_id": product.id,
                    "location_id": self.picking_type_out.default_location_src_id.id,
                    "inventory_quantity": 500.00,
                },
            ]
        )._apply_inventory()

        self.move_model.create(
            {
                "product_id": product.id,
                "picking_id": self.picking_out.id,
                "picking_type_id": self.picking_type_out.id,
                "product_uom_qty": 500.00,
                "location_id": self.picking_type_out.default_location_src_id.id,
                "location_dest_id": self.customer_location.id,
                "uom_id": product.uom_id.id,
            }
        )
        self.picking_out.action_confirm()
        self.picking_out.action_assign()
        self.picking_out._action_done()
        self.assertEqual(product.qty_available, 0.0)

        # Make first return from customer location to stock location
        returned_picking = self._picking_return(self.picking_out, 500.00)
        self.assertEqual(product.qty_available, 500)

        # Make second return from stock location to customer location
        returned_picking = self._picking_return(returned_picking, 500.00)
        self.assertEqual(product.qty_available, 0.0)

        # Make third return from customer location to stock location
        returned_picking = self._picking_return(returned_picking, 500.00)
        self.assertEqual(product.qty_available, 500)
