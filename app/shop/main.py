"""상점. 상품을 보여 주고 주문을 받으며, 손님의 행동을 이벤트로 보낸다."""
import logging
import re
from contextlib import asynccontextmanager
from pathlib import Path

import psycopg
from fastapi import FastAPI, Header, HTTPException, Response
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

from . import db, events, popular

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
logger = logging.getLogger("shop")
pool = db.pool()


@asynccontextmanager
async def lifespan(_app):
    pool.open()
    with pool.connection(timeout=60) as conn:
        db.prepare(conn)
    yield
    pool.close()


app = FastAPI(title="shop", lifespan=lifespan)


class Order(BaseModel):
    product_id: int
    quantity: int = Field(1, ge=1, le=10)
    name: str = Field(min_length=1, max_length=50)
    email: str = Field(min_length=3, max_length=100, pattern=r"^[^@\s]+@[^@\s]+$")


def find(conn, product_id):
    row = conn.execute("SELECT * FROM products WHERE id = %s", (product_id,)).fetchone()
    if not row:
        raise HTTPException(404, "없는 상품입니다")
    return row


def customer(value):
    if not re.fullmatch(r"[A-Za-z0-9-]{1,40}", value):
        raise HTTPException(400, "손님 번호는 영문, 숫자, 하이픈만 됩니다")
    return value


@app.get("/api/products")
def products():
    with pool.connection() as conn:
        return conn.execute("SELECT * FROM products ORDER BY id").fetchall()


@app.get("/api/products/{product_id}")
def product(product_id: int, x_customer: str = Header("guest")):
    who = customer(x_customer)
    with pool.connection() as conn:
        row = find(conn, product_id)
    events.send(events.make("product_viewed", who, product_id))
    return row


@app.post("/api/orders", status_code=201)
def order(body: Order, x_customer: str = Header("guest")):
    who = customer(x_customer)
    with pool.connection() as conn:
        amount = find(conn, body.product_id)["price"] * body.quantity
        row = conn.execute(
            """INSERT INTO orders (product_id, quantity, amount, customer_id, customer_name, customer_email)
               VALUES (%s, %s, %s, %s, %s, %s) RETURNING id, amount, created_at""",
            (body.product_id, body.quantity, amount, who, body.name, body.email)).fetchone()
    # 주문이 저장된 뒤에 보낸다. 시각도 주문의 것을 써서 두 기록의 날짜가 어긋나지 않게 한다
    sent = events.send(events.make("order_created", who, body.product_id, at=row["created_at"].astimezone(events.timezone.utc),
                                   order_id=row["id"], quantity=body.quantity, amount=amount,
                                   customer_name=body.name, customer_email=body.email))
    logger.info("order id=%s amount=%s event_sent=%s", row["id"], amount, sent)
    return {"order_id": row["id"], "amount": amount}


@app.get("/api/popular")
def popular_products():
    out = {}
    for name, window in (("now", popular.this_hour()), ("daily", "daily")):
        try:
            out[name] = popular.top(window)
        except Exception as e:  # 인기 상품을 못 읽어도 상점은 열려 있어야 한다
            logger.error("popular failed window=%s error=%s", window, e)
            out[name] = []
    return out


@app.get("/healthz")
def healthz():
    return {"ok": True}


@app.get("/readyz")
def readyz(response: Response):
    try:
        with pool.connection(timeout=2) as conn:
            conn.execute("SELECT 1")
        return {"ok": True}
    except (psycopg.Error, OSError) as e:
        logger.warning("not ready: %s", e)
        response.status_code = 503
        return {"ok": False}


@app.get("/", response_class=HTMLResponse)
def index():
    return Path(__file__).with_name("index.html").read_text()
