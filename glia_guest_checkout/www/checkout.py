"""Store checkout, step 1: shipping address (and shipping method).

Cart -> /checkout (this page) -> payment screen (Stripe) -> thank you.
"""

import frappe
from frappe import _

from glia_guest_checkout.cart import get_cart
from glia_guest_checkout.taxes import is_taxable

PROVINCES = [
	"Ontario", "Nova Scotia", "New Brunswick", "Newfoundland and Labrador",
	"Prince Edward Island", "Alberta", "Yukon", "Northwest Territories",
	"Nunavut", "British Columbia", "Manitoba", "Saskatchewan", "Quebec",
]


def get_context(context):
	try:
		_get_context(context)
	except Exception:
		frappe.log_error(frappe.get_traceback(), "checkout page")
		raise


def _get_context(context):
	context.no_cache = 1
	context.title = "Checkout"

	cart = get_cart()
	if not cart.get("items"):
		frappe.local.flags.redirect_location = "/guest_cart"
		raise frappe.Redirect

	context.cart = cart
	context.provinces = PROVINCES
	context.needs_shipping = any(is_taxable(item.get("item_code")) for item in cart.get("items", []))

	user = frappe.session.user
	if user and user != "Guest":
		context.prefill_email = user
		context.fixed_email = user
		name = (
			frappe.db.get_value("User", user, "full_name")
			or frappe.db.get_value("Contact", {"user": user}, "full_name")
			or ""
		)
		context.prefill_name = name

	shipping = _shipping_options(context.needs_shipping)
	context.shipping_label = shipping[0]["label"] if shipping else _("Not required")


def _shipping_options(needs_shipping):
	"""Shipping choices for the summary.

	Uses Shipping Rules when they are configured; otherwise the shop currently
	ships free, which is what orders have been charged.
	"""
	if not needs_shipping:
		return []

	rules = frappe.get_all(
		"Shipping Rule",
		filters={"disabled": 0},
		fields=["name", "label", "shipping_amount"],
		limit=5,
	)
	if rules:
		return [
			{"name": rule.name, "label": rule.label or rule.name, "amount": rule.shipping_amount}
			for rule in rules
		]
	return [{"name": "", "label": _("Free shipping"), "amount": 0}]
