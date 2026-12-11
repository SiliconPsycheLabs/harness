#!/bin/bash
# A second template for the sales skills, beside `acme_tpl` (which stays as it is): `acme_tpl` copied to `acme_sales`,
# `sale_management` installed, customers, products and price lists seeded, renamed `acme_sales_tpl`. Run once on the
# machine that serves Odoo, after template.sh; the runs of `odoo_sales_orders` copy it.
REPO=$(cd "$(dirname "$0")/../../.." && pwd)    # the checkout this script is in
cd ~/work/harness/company
H=$(pwd)
cat > pg.py <<'PY'
import sys, psycopg2
c = psycopg2.connect(host=sys.argv[1] + "/pgdata", user="odoo", password="odoo", dbname="postgres"); c.autocommit = True
cur = c.cursor()
for q in sys.argv[2:]:
    cur.execute(q)
PY
venv/bin/python pg.py "$H" "select pg_terminate_backend(pid) from pg_stat_activity where datname in ('acme_tpl','acme_sales') and pid <> pg_backend_pid()" \
  'DROP DATABASE IF EXISTS "acme_sales"' 'CREATE DATABASE "acme_sales" TEMPLATE "acme_tpl"'
rm -rf data/filestore/acme_sales; cp -r data/filestore/acme_tpl data/filestore/acme_sales 2>/dev/null
A="--db_host=$H/pgdata -r odoo -w odoo --data-dir=$H/data --log-level=warn"
venv/bin/python odoo/odoo-bin -d acme_sales $A -i sale_management --without-demo=all --stop-after-init --no-http
cp "$REPO/harness/companies/acme_odoo_sales.py" sales_data.py
venv/bin/python odoo/odoo-bin shell -d acme_sales $A --no-http < "$REPO/harness/companies/acme_odoo_setup/seed_sales.py" 2>&1 | grep -E "SEEDED|Error" | tail -2
venv/bin/python pg.py "$H" "select pg_terminate_backend(pid) from pg_stat_activity where datname in ('acme_sales','acme_sales_tpl') and pid <> pg_backend_pid()" \
  'DROP DATABASE IF EXISTS "acme_sales_tpl"' 'ALTER DATABASE "acme_sales" RENAME TO "acme_sales_tpl"'
rm -rf data/filestore/acme_sales_tpl; mv data/filestore/acme_sales data/filestore/acme_sales_tpl 2>/dev/null
echo SALES_TEMPLATE_DONE
