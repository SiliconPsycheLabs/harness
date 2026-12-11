# The sales side of the invented company: customers with their address and credit limit, products with list prices,
# one price list per customer with a fixed price per product. Run inside `odoo-bin shell -d acme_sales` after
# `sale_management` is installed (sales_template.sh). The figures are those of harness/companies/acme_odoo_sales.py.
import importlib.util
import sys

spec = importlib.util.spec_from_file_location("sales_data", sys.argv[-1] if sys.argv[-1].endswith(".py") else "sales_data.py")
D = importlib.util.module_from_spec(spec); spec.loader.exec_module(D)
eur = env.ref("base.EUR")
products = {}
for code, (name, price) in D.PRODUCTS.items():
    p = env["product.product"].search([("default_code", "=", code)], limit=1) or env["product.product"].create(
        {"name": name, "default_code": code, "list_price": price, "type": "consu", "taxes_id": [(6, 0, [])]})
    products[code] = p
for name, (active, limit, mail, discount) in D.CUSTOMERS.items():
    if env["res.partner"].search([("name", "=", name)]):
        continue
    pl = env["product.pricelist"].create({"name": f"Prices {name}", "currency_id": eur.id, "item_ids": [
        (0, 0, {"applied_on": "0_product_variant", "product_id": products[c].id, "compute_price": "fixed", "fixed_price": D.price(name, c)})
        for c in D.PRODUCTS]})
    env["res.partner"].create({"name": name, "is_company": True, "customer_rank": 1, "email": mail, "active": active,
                               "credit_limit": limit, "property_product_pricelist": pl.id})
env.company.account_use_credit_limit = True
env.cr.commit()
print("SALES SEEDED", env["res.partner"].search_count([("customer_rank", ">", 0)]), len(products))
