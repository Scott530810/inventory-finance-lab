"""
Inventory Finance API
進銷存 + 財會系統 API
"""

from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import os

from psycopg_pool import ConnectionPool

DB_DSN = os.getenv("DB_DSN", "postgresql://postgres:postgres@localhost:5432/inventory_finance")

# Connection pool
pool: ConnectionPool | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global pool
    pool = ConnectionPool(DB_DSN, min_size=2, max_size=10)
    pool.open()
    yield
    pool.close()


app = FastAPI(title="Inventory Finance API", version="2.0.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ==================== Models ====================

class PurchaseOrderIn(BaseModel):
    po_number: str
    supplier_name: str
    currency: str
    po_date: str
    note: str | None = None

class PurchaseOrderLineIn(BaseModel):
    po_number: str
    item_id: str
    qty: int
    unit_price_foreign: float

class GoodsReceiptIn(BaseModel):
    receipt_number: str
    po_number: str | None = None
    batch_code: str | None = None
    location_name: str
    shelf_code: str | None = None
    receipt_date: str
    note: str | None = None

class GoodsReceiptLineIn(BaseModel):
    receipt_number: str
    item_id: str
    qty: int
    unit_cost_twd: float | None = None

class SalesOrderIn(BaseModel):
    so_number: str
    customer_name: str
    so_date: str
    note: str | None = None

class SalesOrderLineIn(BaseModel):
    so_number: str
    item_id: str
    qty: int
    unit_price_twd: float
    line_note: str | None = None

class ShipmentIn(BaseModel):
    so_number: str
    ship_date: str
    note: str | None = None

class ShipmentLineIn(BaseModel):
    ship_id: int
    item_id: str
    qty: int

class InventoryAdjustIn(BaseModel):
    item_id: str
    location_name: str
    shelf_code: str | None = None
    qty: int
    note: str | None = None

class ImportBatchIn(BaseModel):
    batch_code: str
    po_number: str | None = None
    arrival_date: str | None = None
    note: str | None = None

class ImportCostIn(BaseModel):
    batch_code: str
    cost_type: str  # freight, import_duty, excise_tax, other
    amount_twd: float
    note: str | None = None

class SupplierIn(BaseModel):
    name: str
    supplier_type: str  # 原廠 / 網購
    country: str | None = None
    contact: str | None = None
    phone: str | None = None
    email: str | None = None

class CustomerIn(BaseModel):
    name: str
    contact: str | None = None
    phone: str | None = None
    email: str | None = None
    tax_id: str | None = None
    address: str | None = None

class BrandIn(BaseModel):
    name: str

class ItemIn(BaseModel):
    item_id: str
    name: str
    brand_name: str | None = None
    description: str | None = None
    package_weight_kg: float | None = None

class LocationIn(BaseModel):
    name: str
    type: str  # warehouse / store
    address: str | None = None

class ShelfIn(BaseModel):
    location_name: str
    code: str
    note: str | None = None

class FxRateIn(BaseModel):
    currency: str
    rate_to_twd: float
    rate_date: str

class ArapIn(BaseModel):
    arap_type: str  # AR or AP
    ref_type: str   # customer or supplier
    ref_name: str   # customer/supplier name
    po_number: str | None = None
    so_number: str | None = None
    currency: str
    amount: float
    due_date: str | None = None

class GlEntryIn(BaseModel):
    entry_date: str
    description: str | None = None

class GlEntryLineIn(BaseModel):
    entry_id: int
    account_code: str
    debit: float = 0
    credit: float = 0


# ==================== Helpers ====================

def _get_one(cur, query, params):
    cur.execute(query, params)
    row = cur.fetchone()
    return row[0] if row else None


def _require(val, msg):
    if val is None:
        raise HTTPException(status_code=400, detail=msg)
    return val


# ==================== Health ====================

@app.get("/health")
def health():
    try:
        with pool.connection() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT 1")
        return {"ok": True, "version": "2.0.0"}
    except Exception as e:
        return {"ok": False, "error": str(e)}


# ==================== Master Data CRUD ====================

@app.post("/suppliers")
def create_supplier(payload: SupplierIn):
    with pool.connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO supplier (name, supplier_type, country, contact, phone, email) VALUES (%s, %s, %s, %s, %s, %s) RETURNING supplier_id",
                (payload.name, payload.supplier_type, payload.country, payload.contact, payload.phone, payload.email),
            )
            return {"supplier_id": cur.fetchone()[0]}

@app.post("/customers")
def create_customer(payload: CustomerIn):
    with pool.connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO customer (name, contact, phone, email, tax_id, address) VALUES (%s, %s, %s, %s, %s, %s) RETURNING customer_id",
                (payload.name, payload.contact, payload.phone, payload.email, payload.tax_id, payload.address),
            )
            return {"customer_id": cur.fetchone()[0]}

@app.post("/brands")
def create_brand(payload: BrandIn):
    with pool.connection() as conn:
        with conn.cursor() as cur:
            cur.execute("INSERT INTO brand (name) VALUES (%s) ON CONFLICT DO NOTHING RETURNING brand_id", (payload.name,))
            row = cur.fetchone()
            if row:
                return {"brand_id": row[0]}
            brand_id = _get_one(cur, "SELECT brand_id FROM brand WHERE name = %s", (payload.name,))
            return {"brand_id": brand_id, "message": "already exists"}

@app.get("/brands")
def list_brands():
    with pool.connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT brand_id, name FROM brand ORDER BY name")
            return {"rows": [{"brand_id": r[0], "name": r[1]} for r in cur.fetchall()]}

@app.post("/items")
def create_item(payload: ItemIn):
    with pool.connection() as conn:
        with conn.cursor() as cur:
            brand_id = None
            if payload.brand_name:
                brand_id = _get_one(cur, "SELECT brand_id FROM brand WHERE name = %s", (payload.brand_name,))
            cur.execute(
                "INSERT INTO item (item_id, name, brand_id, description, package_weight_kg) VALUES (%s, %s, %s, %s, %s) RETURNING item_id",
                (payload.item_id, payload.name, brand_id, payload.description, payload.package_weight_kg),
            )
            return {"item_id": cur.fetchone()[0]}

@app.post("/locations")
def create_location(payload: LocationIn):
    with pool.connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO location (name, type, address) VALUES (%s, %s, %s) RETURNING location_id",
                (payload.name, payload.type, payload.address),
            )
            return {"location_id": cur.fetchone()[0]}

@app.post("/shelves")
def create_shelf(payload: ShelfIn):
    with pool.connection() as conn:
        with conn.cursor() as cur:
            location_id = _require(
                _get_one(cur, "SELECT location_id FROM location WHERE name = %s", (payload.location_name,)),
                "Location not found"
            )
            cur.execute(
                "INSERT INTO shelf (location_id, code, note) VALUES (%s, %s, %s) RETURNING shelf_id",
                (location_id, payload.code, payload.note),
            )
            return {"shelf_id": cur.fetchone()[0]}


# ==================== List endpoints (GET, with pagination) ====================

@app.get("/suppliers")
def list_suppliers(limit: int = Query(100, ge=1, le=1000), offset: int = Query(0, ge=0)):
    with pool.connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT supplier_id, name, supplier_type, country FROM supplier ORDER BY name LIMIT %s OFFSET %s", (limit, offset))
            rows = cur.fetchall()
            return {"rows": [{"supplier_id": r[0], "name": r[1], "type": r[2], "country": r[3]} for r in rows]}

@app.get("/customers")
def list_customers(limit: int = Query(100, ge=1, le=1000), offset: int = Query(0, ge=0)):
    with pool.connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT customer_id, name, phone, email FROM customer ORDER BY name LIMIT %s OFFSET %s", (limit, offset))
            rows = cur.fetchall()
            return {"rows": [{"customer_id": r[0], "name": r[1], "phone": r[2], "email": r[3]} for r in rows]}

@app.get("/items")
def list_items(limit: int = Query(100, ge=1, le=1000), offset: int = Query(0, ge=0)):
    with pool.connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT item_id, name FROM item WHERE is_active = TRUE ORDER BY item_id LIMIT %s OFFSET %s", (limit, offset))
            return {"rows": [{"item_id": r[0], "name": r[1]} for r in cur.fetchall()]}

@app.get("/locations")
def list_locations():
    with pool.connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT location_id, name, type::text FROM location ORDER BY name")
            return {"rows": [{"location_id": r[0], "name": r[1], "type": r[2]} for r in cur.fetchall()]}

@app.get("/shelves")
def list_shelves():
    with pool.connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT shelf_id, code, location_id FROM shelf ORDER BY code")
            return {"rows": [{"shelf_id": r[0], "code": r[1], "location_id": r[2]} for r in cur.fetchall()]}

@app.get("/purchase-orders")
def list_purchase_orders(limit: int = Query(50, ge=1, le=500), offset: int = Query(0, ge=0)):
    with pool.connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT po.po_number, s.name AS supplier, po.currency::text, po.po_date, po.note
                FROM purchase_order po
                JOIN supplier s ON s.supplier_id = po.supplier_id
                ORDER BY po.po_date DESC, po.po_number DESC
                LIMIT %s OFFSET %s
            """, (limit, offset))
            rows = cur.fetchall()
            return {"rows": [{"po_number": r[0], "supplier": r[1], "currency": r[2], "po_date": str(r[3]), "note": r[4]} for r in rows]}

@app.get("/purchase-orders/{po_number}/lines")
def get_po_lines(po_number: str):
    with pool.connection() as conn:
        with conn.cursor() as cur:
            po_id = _require(_get_one(cur, "SELECT po_id FROM purchase_order WHERE po_number = %s", (po_number,)), "PO not found")
            cur.execute("""
                SELECT pol.item_id, i.name, pol.qty, pol.unit_price_foreign
                FROM purchase_order_line pol
                JOIN item i ON i.item_id = pol.item_id
                WHERE pol.po_id = %s ORDER BY pol.po_line_id
            """, (po_id,))
            rows = cur.fetchall()
            return {"rows": [{"item_id": r[0], "name": r[1], "qty": r[2], "unit_price_foreign": float(r[3])} for r in rows]}

@app.get("/batches")
def list_batches():
    with pool.connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT batch_code FROM import_batch ORDER BY batch_code DESC")
            return {"rows": [r[0] for r in cur.fetchall()]}

@app.get("/receipts")
def list_receipts():
    with pool.connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT receipt_number FROM goods_receipt ORDER BY receipt_number DESC")
            return {"rows": [r[0] for r in cur.fetchall()]}

@app.get("/sales-orders")
def list_sales_orders(limit: int = Query(50, ge=1, le=500), offset: int = Query(0, ge=0)):
    with pool.connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT so.so_number, c.name AS customer, so.so_date, so.note
                FROM sales_order so
                JOIN customer c ON c.customer_id = so.customer_id
                ORDER BY so.so_date DESC, so.so_number DESC
                LIMIT %s OFFSET %s
            """, (limit, offset))
            rows = cur.fetchall()
            return {"rows": [{"so_number": r[0], "customer": r[1], "so_date": str(r[2]), "note": r[3]} for r in rows]}

@app.get("/sales-orders/{so_number}/lines")
def get_so_lines(so_number: str):
    with pool.connection() as conn:
        with conn.cursor() as cur:
            so_id = _require(_get_one(cur, "SELECT so_id FROM sales_order WHERE so_number = %s", (so_number,)), "SO not found")
            cur.execute("""
                SELECT sol.item_id, i.name, sol.qty, sol.unit_price_twd
                FROM sales_order_line sol
                JOIN item i ON i.item_id = sol.item_id
                WHERE sol.so_id = %s ORDER BY sol.so_line_id
            """, (so_id,))
            rows = cur.fetchall()
            return {"rows": [{"item_id": r[0], "name": r[1], "qty": r[2], "unit_price_twd": float(r[3])} for r in rows]}

@app.get("/shipments")
def list_shipments(limit: int = Query(50, ge=1, le=500), offset: int = Query(0, ge=0)):
    with pool.connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT s.ship_id, so.so_number, s.ship_date, s.note
                FROM shipment s
                JOIN sales_order so ON so.so_id = s.so_id
                ORDER BY s.ship_date DESC
                LIMIT %s OFFSET %s
            """, (limit, offset))
            rows = cur.fetchall()
            return {"rows": [{"ship_id": r[0], "so_number": r[1], "ship_date": str(r[2]), "note": r[3]} for r in rows]}


# ==================== Stock (GET) ====================

@app.get("/stock")
def stock_query(item_id: str | None = Query(None), location: str | None = Query(None)):
    with pool.connection() as conn:
        with conn.cursor() as cur:
            sql = """
                SELECT s.item_id, i.name, l.name AS location,
                       COALESCE(sh.code, '') AS shelf, s.qty_on_hand
                FROM stock_on_hand s
                JOIN item i ON i.item_id = s.item_id
                JOIN location l ON l.location_id = s.location_id
                LEFT JOIN shelf sh ON sh.shelf_id = s.shelf_id
                WHERE 1=1
            """
            params = []
            if item_id:
                sql += " AND s.item_id = %s"
                params.append(item_id)
            if location:
                sql += " AND l.name = %s"
                params.append(location)
            sql += " ORDER BY s.item_id, l.name"
            cur.execute(sql, params)
            rows = cur.fetchall()
            return {"rows": [
                {"item_id": r[0], "name": r[1], "location": r[2], "shelf": r[3], "qty_on_hand": r[4]}
                for r in rows
            ]}

# Keep POST /stock for backward compatibility
@app.post("/stock")
def stock_query_post(item_id: str | None = None):
    return stock_query(item_id=item_id)


# ==================== Inventory transactions ====================

@app.get("/inventory-txns")
def list_inventory_txns(item_id: str | None = Query(None), limit: int = Query(50, ge=1, le=500), offset: int = Query(0, ge=0)):
    with pool.connection() as conn:
        with conn.cursor() as cur:
            sql = """
                SELECT t.txn_id, t.item_id, i.name, l.name AS location,
                       t.txn_type::text, t.qty, t.unit_cost_twd,
                       t.ref_type, t.ref_id, t.txn_time, t.note
                FROM inventory_txn t
                JOIN item i ON i.item_id = t.item_id
                JOIN location l ON l.location_id = t.location_id
                WHERE 1=1
            """
            params = []
            if item_id:
                sql += " AND t.item_id = %s"
                params.append(item_id)
            sql += " ORDER BY t.txn_time DESC LIMIT %s OFFSET %s"
            params.extend([limit, offset])
            cur.execute(sql, params)
            rows = cur.fetchall()
            return {"rows": [
                {"txn_id": r[0], "item_id": r[1], "name": r[2], "location": r[3],
                 "txn_type": r[4], "qty": r[5], "unit_cost_twd": float(r[6]) if r[6] else None,
                 "ref_type": r[7], "ref_id": r[8], "txn_time": str(r[9]), "note": r[10]}
                for r in rows
            ]}


# ==================== Create endpoints ====================

@app.post("/purchase-orders")
def create_po(payload: PurchaseOrderIn):
    with pool.connection() as conn:
        with conn.cursor() as cur:
            supplier_id = _require(
                _get_one(cur, "SELECT supplier_id FROM supplier WHERE name = %s", (payload.supplier_name,)),
                "Supplier not found"
            )
            cur.execute(
                "INSERT INTO purchase_order (po_number, supplier_id, currency, po_date, note) VALUES (%s, %s, %s, %s, %s) RETURNING po_id",
                (payload.po_number, supplier_id, payload.currency, payload.po_date, payload.note),
            )
            return {"po_id": cur.fetchone()[0]}


@app.post("/purchase-order-lines")
def create_po_line(payload: PurchaseOrderLineIn):
    with pool.connection() as conn:
        with conn.cursor() as cur:
            po_id = _require(
                _get_one(cur, "SELECT po_id FROM purchase_order WHERE po_number = %s", (payload.po_number,)),
                "PO not found"
            )
            cur.execute(
                "INSERT INTO purchase_order_line (po_id, item_id, qty, unit_price_foreign) VALUES (%s, %s, %s, %s) RETURNING po_line_id",
                (po_id, payload.item_id, payload.qty, payload.unit_price_foreign),
            )
            return {"po_line_id": cur.fetchone()[0]}


@app.post("/import-batches")
def create_import_batch(payload: ImportBatchIn):
    with pool.connection() as conn:
        with conn.cursor() as cur:
            po_id = None
            if payload.po_number:
                po_id = _require(
                    _get_one(cur, "SELECT po_id FROM purchase_order WHERE po_number = %s", (payload.po_number,)),
                    "PO not found"
                )
            cur.execute(
                "INSERT INTO import_batch (batch_code, po_id, arrival_date, note) VALUES (%s, %s, %s, %s) RETURNING batch_id",
                (payload.batch_code, po_id, payload.arrival_date, payload.note),
            )
            return {"batch_id": cur.fetchone()[0]}


@app.post("/import-costs")
def create_import_cost(payload: ImportCostIn):
    with pool.connection() as conn:
        with conn.cursor() as cur:
            batch_id = _require(
                _get_one(cur, "SELECT batch_id FROM import_batch WHERE batch_code = %s", (payload.batch_code,)),
                "Batch not found"
            )
            cur.execute(
                "INSERT INTO import_cost (batch_id, cost_type, amount_twd, note) VALUES (%s, %s, %s, %s) RETURNING cost_id",
                (batch_id, payload.cost_type, payload.amount_twd, payload.note),
            )
            return {"cost_id": cur.fetchone()[0]}


@app.post("/fx-rates")
def create_fx_rate(payload: FxRateIn):
    with pool.connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO fx_rate (currency, rate_to_twd, rate_date) VALUES (%s, %s, %s) ON CONFLICT (currency, rate_date) DO UPDATE SET rate_to_twd = EXCLUDED.rate_to_twd RETURNING fx_id",
                (payload.currency, payload.rate_to_twd, payload.rate_date),
            )
            return {"fx_id": cur.fetchone()[0]}


@app.post("/goods-receipts")
def create_receipt(payload: GoodsReceiptIn):
    with pool.connection() as conn:
        with conn.cursor() as cur:
            location_id = _require(
                _get_one(cur, "SELECT location_id FROM location WHERE name = %s", (payload.location_name,)),
                "Location not found"
            )
            shelf_id = None
            if payload.shelf_code:
                shelf_id = _require(
                    _get_one(cur, "SELECT shelf_id FROM shelf WHERE code = %s", (payload.shelf_code,)),
                    "Shelf not found"
                )
            po_id = None
            if payload.po_number:
                po_id = _require(
                    _get_one(cur, "SELECT po_id FROM purchase_order WHERE po_number = %s", (payload.po_number,)),
                    "PO not found"
                )
            batch_id = None
            if payload.batch_code:
                batch_id = _require(
                    _get_one(cur, "SELECT batch_id FROM import_batch WHERE batch_code = %s", (payload.batch_code,)),
                    "Batch not found"
                )
            cur.execute(
                """INSERT INTO goods_receipt (receipt_number, po_id, batch_id, location_id, shelf_id, receipt_date, note)
                   VALUES (%s, %s, %s, %s, %s, %s, %s) RETURNING receipt_id""",
                (payload.receipt_number, po_id, batch_id, location_id, shelf_id, payload.receipt_date, payload.note),
            )
            return {"receipt_id": cur.fetchone()[0]}


@app.post("/goods-receipt-lines")
def create_receipt_line(payload: GoodsReceiptLineIn):
    with pool.connection() as conn:
        with conn.cursor() as cur:
            receipt_id = _require(
                _get_one(cur, "SELECT receipt_id FROM goods_receipt WHERE receipt_number = %s", (payload.receipt_number,)),
                "Receipt not found"
            )
            cur.execute(
                "INSERT INTO goods_receipt_line (receipt_id, item_id, qty, unit_cost_twd) VALUES (%s, %s, %s, %s) RETURNING receipt_line_id",
                (receipt_id, payload.item_id, payload.qty, payload.unit_cost_twd),
            )
            return {"receipt_line_id": cur.fetchone()[0]}


# ==================== Sales ====================

@app.post("/sales-orders")
def create_so(payload: SalesOrderIn):
    with pool.connection() as conn:
        with conn.cursor() as cur:
            customer_id = _require(
                _get_one(cur, "SELECT customer_id FROM customer WHERE name = %s", (payload.customer_name,)),
                "Customer not found"
            )
            cur.execute(
                "INSERT INTO sales_order (so_number, customer_id, so_date, note) VALUES (%s, %s, %s, %s) RETURNING so_id",
                (payload.so_number, customer_id, payload.so_date, payload.note),
            )
            return {"so_id": cur.fetchone()[0]}


@app.post("/sales-order-lines")
def create_so_line(payload: SalesOrderLineIn):
    with pool.connection() as conn:
        with conn.cursor() as cur:
            so_id = _require(
                _get_one(cur, "SELECT so_id FROM sales_order WHERE so_number = %s", (payload.so_number,)),
                "SO not found"
            )
            cur.execute(
                "INSERT INTO sales_order_line (so_id, item_id, qty, unit_price_twd, line_note) VALUES (%s, %s, %s, %s, %s) RETURNING so_line_id",
                (so_id, payload.item_id, payload.qty, payload.unit_price_twd, payload.line_note),
            )
            return {"so_line_id": cur.fetchone()[0]}


@app.post("/shipments")
def create_shipment(payload: ShipmentIn):
    with pool.connection() as conn:
        with conn.cursor() as cur:
            so_id = _require(
                _get_one(cur, "SELECT so_id FROM sales_order WHERE so_number = %s", (payload.so_number,)),
                "SO not found"
            )
            cur.execute(
                "INSERT INTO shipment (so_id, ship_date, note) VALUES (%s, %s, %s) RETURNING ship_id",
                (so_id, payload.ship_date, payload.note),
            )
            return {"ship_id": cur.fetchone()[0]}


@app.post("/shipment-lines")
def create_shipment_line(payload: ShipmentLineIn):
    with pool.connection() as conn:
        with conn.cursor() as cur:
            # Verify shipment exists
            _require(
                _get_one(cur, "SELECT ship_id FROM shipment WHERE ship_id = %s", (payload.ship_id,)),
                "Shipment not found"
            )
            cur.execute(
                "INSERT INTO shipment_line (ship_id, item_id, qty) VALUES (%s, %s, %s) RETURNING ship_line_id",
                (payload.ship_id, payload.item_id, payload.qty),
            )
            return {"ship_line_id": cur.fetchone()[0]}


# ==================== Inventory Adjustment ====================

@app.post("/inventory-adjust")
def inventory_adjust(payload: InventoryAdjustIn):
    """手動庫存調整（盤盈/盤虧）"""
    with pool.connection() as conn:
        with conn.cursor() as cur:
            # Verify item
            _require(
                _get_one(cur, "SELECT item_id FROM item WHERE item_id = %s", (payload.item_id,)),
                "Item not found"
            )
            location_id = _require(
                _get_one(cur, "SELECT location_id FROM location WHERE name = %s", (payload.location_name,)),
                "Location not found"
            )
            shelf_id = None
            if payload.shelf_code:
                shelf_id = _require(
                    _get_one(cur, "SELECT shelf_id FROM shelf WHERE code = %s", (payload.shelf_code,)),
                    "Shelf not found"
                )
            cur.execute(
                """INSERT INTO inventory_txn (item_id, location_id, shelf_id, txn_type, qty, ref_type, ref_id, note)
                   VALUES (%s, %s, %s, 'adjust', %s, 'manual', 'ADJUST', %s) RETURNING txn_id""",
                (payload.item_id, location_id, shelf_id, abs(payload.qty), payload.note),
            )
            return {"txn_id": cur.fetchone()[0], "message": f"庫存調整 {payload.qty} 件"}


# ==================== Finance ====================

@app.post("/arap")
def create_arap(payload: ArapIn):
    with pool.connection() as conn:
        with conn.cursor() as cur:
            if payload.ref_type == 'supplier':
                ref_id = _require(
                    _get_one(cur, "SELECT supplier_id FROM supplier WHERE name = %s", (payload.ref_name,)),
                    "Supplier not found"
                )
            elif payload.ref_type == 'customer':
                ref_id = _require(
                    _get_one(cur, "SELECT customer_id FROM customer WHERE name = %s", (payload.ref_name,)),
                    "Customer not found"
                )
            else:
                raise HTTPException(status_code=400, detail="ref_type must be 'customer' or 'supplier'")

            po_id = None
            if payload.po_number:
                po_id = _get_one(cur, "SELECT po_id FROM purchase_order WHERE po_number = %s", (payload.po_number,))
            so_id = None
            if payload.so_number:
                so_id = _get_one(cur, "SELECT so_id FROM sales_order WHERE so_number = %s", (payload.so_number,))

            cur.execute(
                """INSERT INTO arap_account (arap_type, ref_type, ref_id, po_id, so_id, currency, amount, due_date)
                   VALUES (%s, %s, %s, %s, %s, %s, %s, %s) RETURNING arap_id""",
                (payload.arap_type, payload.ref_type, ref_id, po_id, so_id, payload.currency, payload.amount, payload.due_date),
            )
            return {"arap_id": cur.fetchone()[0]}


@app.get("/arap")
def list_arap(status: str = Query("open"), arap_type: str | None = Query(None)):
    with pool.connection() as conn:
        with conn.cursor() as cur:
            sql = """
                SELECT a.arap_id, a.arap_type::text, a.ref_type, a.currency::text,
                       a.amount, a.paid_amount, a.due_date, a.status,
                       CASE WHEN a.ref_type = 'supplier' THEN s.name ELSE c.name END AS ref_name
                FROM arap_account a
                LEFT JOIN supplier s ON a.ref_type = 'supplier' AND a.ref_id = s.supplier_id
                LEFT JOIN customer c ON a.ref_type = 'customer' AND a.ref_id = c.customer_id
                WHERE a.status = %s
            """
            params = [status]
            if arap_type:
                sql += " AND a.arap_type = %s"
                params.append(arap_type)
            sql += " ORDER BY a.due_date"
            cur.execute(sql, params)
            rows = cur.fetchall()
            return {"rows": [
                {"arap_id": r[0], "arap_type": r[1], "ref_type": r[2], "currency": r[3],
                 "amount": float(r[4]), "paid_amount": float(r[5]),
                 "due_date": str(r[6]) if r[6] else None, "status": r[7], "ref_name": r[8]}
                for r in rows
            ]}


@app.get("/gl-accounts")
def list_gl_accounts():
    with pool.connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT account_id, code, name FROM gl_account ORDER BY code")
            return {"rows": [{"account_id": r[0], "code": r[1], "name": r[2]} for r in cur.fetchall()]}


@app.post("/gl-entries")
def create_gl_entry(payload: GlEntryIn):
    with pool.connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO gl_entry (entry_date, description) VALUES (%s, %s) RETURNING entry_id",
                (payload.entry_date, payload.description),
            )
            return {"entry_id": cur.fetchone()[0]}


@app.post("/gl-entry-lines")
def create_gl_entry_line(payload: GlEntryLineIn):
    with pool.connection() as conn:
        with conn.cursor() as cur:
            account_id = _require(
                _get_one(cur, "SELECT account_id FROM gl_account WHERE code = %s", (payload.account_code,)),
                "GL account not found"
            )
            cur.execute(
                "INSERT INTO gl_entry_line (entry_id, account_id, debit, credit) VALUES (%s, %s, %s, %s) RETURNING line_id",
                (payload.entry_id, account_id, payload.debit, payload.credit),
            )
            return {"line_id": cur.fetchone()[0]}


# ==================== Reports ====================

@app.get("/reports/import-costs")
def report_import_costs():
    with pool.connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT b.batch_code, b.arrival_date,
                       COALESCE(SUM(c.amount_twd), 0) AS total_cost
                FROM import_batch b
                LEFT JOIN import_cost c ON c.batch_id = b.batch_id
                GROUP BY b.batch_code, b.arrival_date
                ORDER BY b.batch_code
            """)
            rows = cur.fetchall()
            return {"rows": [
                {"batch_code": r[0], "arrival_date": str(r[1]) if r[1] else None, "total_cost": float(r[2])}
                for r in rows
            ]}


@app.get("/reports/stock-value")
def report_stock_value():
    """庫存總值報表"""
    with pool.connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT s.item_id, i.name, l.name AS location,
                       s.qty_on_hand,
                       COALESCE(
                           (SELECT t.unit_cost_twd FROM inventory_txn t
                            WHERE t.item_id = s.item_id AND t.unit_cost_twd IS NOT NULL
                            ORDER BY t.txn_time DESC LIMIT 1),
                           0
                       ) AS last_cost,
                       s.qty_on_hand * COALESCE(
                           (SELECT t.unit_cost_twd FROM inventory_txn t
                            WHERE t.item_id = s.item_id AND t.unit_cost_twd IS NOT NULL
                            ORDER BY t.txn_time DESC LIMIT 1),
                           0
                       ) AS stock_value
                FROM stock_on_hand s
                JOIN item i ON i.item_id = s.item_id
                JOIN location l ON l.location_id = s.location_id
                WHERE s.qty_on_hand > 0
                ORDER BY stock_value DESC
            """)
            rows = cur.fetchall()
            return {"rows": [
                {"item_id": r[0], "name": r[1], "location": r[2], "qty": r[3],
                 "unit_cost": float(r[4]), "stock_value": float(r[5])}
                for r in rows
            ]}
