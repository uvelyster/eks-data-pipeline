"""가짜 손님. 상점에 접속해 상품을 보고 가끔 주문한다. 손님마다 좋아하는 분류가 있어 인기 상품이 갈린다."""
import json
import logging
import os
import random
import time
import urllib.request

URL, RATE = os.getenv("SHOP_URL", "http://shop"), float(os.getenv("RATE", "5"))
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
logger = logging.getLogger("generator")


def call(path, who, body=None):
    request = urllib.request.Request(URL + path, headers={"X-Customer": who, "Content-Type": "application/json"},
                                     data=json.dumps(body).encode() if body else None)
    with urllib.request.urlopen(request, timeout=5) as r:
        return json.load(r)


def main():
    products = None
    seen = bought = failed = 0
    reported = time.time()
    while True:
        try:
            products = products or call("/api/products", "generator")
            n = random.randint(1, 200)
            likes = sorted({p["category"] for p in products})[n % 4]
            p = random.choices(products, [4 if p["category"] == likes else 1 for p in products])[0]
            call(f"/api/products/{p['id']}", f"c-{n}")
            seen += 1
            if random.random() < 0.15:
                call("/api/orders", f"c-{n}", {"product_id": p["id"], "quantity": random.randint(1, 3),
                                               "name": f"손님{n}", "email": f"c{n}@example.com"})
                bought += 1
        except OSError as e:
            failed += 1
            logger.warning("failed error=%s", e)
            time.sleep(1)
        if time.time() - reported > 30:
            logger.info("seen=%s bought=%s failed=%s", seen, bought, failed)
            reported = time.time()
        time.sleep(random.expovariate(RATE))


if __name__ == "__main__":
    main()
