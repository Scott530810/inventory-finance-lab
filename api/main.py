from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import os
import psycopg

DB_DSN = os.getenv("DB_DSN", "postgresql://postgres:postgres@localhost:5432/inventory_finance")

app = FastAPI(title="Inventory Finance API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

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

class StockQueryIn(BaseModel):
    item_id: str | None = None


def db():
    return psycopg.connect(DB_DSN)

def _get_one(cur, query, params):
    cur.execute(query, params)
    row = cur.fetchone()
    return row[0] if row else None


@app.get("/health")
def health():
    return {"ok": True}

@app.get("/suppliers")
def list_suppliers():
    with db() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT name FROM supplier ORDER BY name")
            return {"rows": [r[0] for r in cur.fetchall()]}

@app.get("/items")
def list_items():
    with db() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT item_id, name FROM item ORDER BY item_id")
            return {"rows": [{"item_id": r[0], "name": r[1]} for r in cur.fetchall()]}

@app.get("/locations")
def list_locations():
    with db() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT name FROM location ORDER BY name")
            return {"rows": [r[0] for r in cur.fetchall()]}

@app.get("/shelves")
def list_shelves():
    with db() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT code FROM shelf ORDER BY code")
            return {"rows": [r[0] for r in cur.fetchall()]}

@app.get("/purchase-orders")
def list_purchase_orders():
    with db() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT po_number FROM purchase_order ORDER BY po_number DESC")
            return {"rows": [r[0] for r in cur.fetchall()]}

@app.get("/batches")
def list_batches():
    with db() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT batch_code FROM import_batch ORDER BY batch_code DESC")
            return {"rows": [r[0] for r in cur.fetchall()]}

@app.get("/receipts")
def list_receipts():
    with db() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT receipt_number FROM goods_receipt ORDER BY receipt_number DESC")
            return {"rows": [r[0] for r in cur.fetchall()]}


@app.post("/purchase-orders")
def create_po(payload: PurchaseOrderIn):
    with db() as conn:
        with conn.cursor() as cur:
            supplier_id = _get_one(cur, "SELECT supplier_id FROM supplier WHERE name = %s", (payload.supplier_name,))
            if not supplier_id:
                raise HTTPException(status_code=400, detail="Supplier not found")
            cur.execute(
                """
                INSERT INTO purchase_order (po_number, supplier_id, currency, po_date, note)
                VALUES (%s, %s, %s, %s, %s)
                RETURNING po_id
                """,
                (payload.po_number, supplier_id, payload.currency, payload.po_date, payload.note),
            )
            row = cur.fetchone()
            if not row:
                raise HTTPException(status_code=400, detail="Create PO failed")
            return {"po_id": row[0]}


@app.post("/purchase-order-lines")
def create_po_line(payload: PurchaseOrderLineIn):
    with db() as conn:
        with conn.cursor() as cur:
            po_id = _get_one(cur, "SELECT po_id FROM purchase_order WHERE po_number = %s", (payload.po_number,))
            if not po_id:
                raise HTTPException(status_code=400, detail="PO not found")
            cur.execute(
                """
                INSERT INTO purchase_order_line (po_id, item_id, qty, unit_price_foreign)
                VALUES (%s, %s, %s, %s)
                RETURNING po_line_id
                """,
                (po_id, payload.item_id, payload.qty, payload.unit_price_foreign),
            )
            row = cur.fetchone()
            if not row:
                raise HTTPException(status_code=400, detail="Create PO line failed")
            return {"po_line_id": row[0]}


@app.post("/goods-receipts")
def create_receipt(payload: GoodsReceiptIn):
    with db() as conn:
        with conn.cursor() as cur:
            location_id = _get_one(cur, "SELECT location_id FROM location WHERE name = %s", (payload.location_name,))
            if not location_id:
                raise HTTPException(status_code=400, detail="Location not found")
            shelf_id = None
            if payload.shelf_code:
                shelf_id = _get_one(cur, "SELECT shelf_id FROM shelf WHERE code = %s", (payload.shelf_code,))
                if not shelf_id:
                    raise HTTPException(status_code=400, detail="Shelf not found")
            po_id = None
            if payload.po_number:
                po_id = _get_one(cur, "SELECT po_id FROM purchase_order WHERE po_number = %s", (payload.po_number,))
                if not po_id:
                    raise HTTPException(status_code=400, detail="PO not found")
            batch_id = None
            if payload.batch_code:
                batch_id = _get_one(cur, "SELECT batch_id FROM import_batch WHERE batch_code = %s", (payload.batch_code,))
                if not batch_id:
                    raise HTTPException(status_code=400, detail="Batch not found")
            cur.execute(
                """
                INSERT INTO goods_receipt (receipt_number, po_id, batch_id, location_id, shelf_id, receipt_date, note)
                VALUES (
                    %s,
                    %s,
                    %s,
                    %s,
                    %s,
                    %s,
                    %s
                )
                RETURNING receipt_id
                """,
                (
                    payload.receipt_number,
                    po_id,
                    batch_id,
                    location_id,
                    shelf_id,
                    payload.receipt_date,
                    payload.note,
                ),
            )
            row = cur.fetchone()
            if not row:
                raise HTTPException(status_code=400, detail="Create receipt failed")
            return {"receipt_id": row[0]}


@app.post("/goods-receipt-lines")
def create_receipt_line(payload: GoodsReceiptLineIn):
    with db() as conn:
        with conn.cursor() as cur:
            receipt_id = _get_one(cur, "SELECT receipt_id FROM goods_receipt WHERE receipt_number = %s", (payload.receipt_number,))
            if not receipt_id:
                raise HTTPException(status_code=400, detail="Receipt not found")
            cur.execute(
                """
                INSERT INTO goods_receipt_line (receipt_id, item_id, qty, unit_cost_twd)
                VALUES (
                    %s,
                    %s,
                    %s,
                    %s
                )
                RETURNING receipt_line_id
                """,
                (receipt_id, payload.item_id, payload.qty, payload.unit_cost_twd),
            )
            row = cur.fetchone()
            if not row:
                raise HTTPException(status_code=400, detail="Create receipt line failed")
            return {"receipt_line_id": row[0]}


@app.post("/stock")
def stock_query(payload: StockQueryIn):
    with db() as conn:
        with conn.cursor() as cur:
            if payload.item_id:
                cur.execute(
                    """
                    SELECT s.item_id, i.name, l.name AS location, s.qty_on_hand
                    FROM stock_on_hand s
                    JOIN item i ON i.item_id = s.item_id
                    JOIN location l ON l.location_id = s.location_id
                    WHERE s.item_id = %s
                    ORDER BY s.item_id
                    """,
                    (payload.item_id,),
                )
            else:
                cur.execute(
                    """
                    SELECT s.item_id, i.name, l.name AS location, s.qty_on_hand
                    FROM stock_on_hand s
                    JOIN item i ON i.item_id = s.item_id
                    JOIN location l ON l.location_id = s.location_id
                    ORDER BY s.item_id
                    """
                )
            rows = cur.fetchall()
            return {"rows": rows}
