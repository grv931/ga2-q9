from fastapi import FastAPI, Header, HTTPException, Response
from fastapi.middleware.cors import CORSMiddleware
from uuid import uuid4
import time

app = FastAPI()

# Allow browser-based grader
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ===== CONFIG =====
TOTAL_ORDERS = 50      # Replace with your assigned T (40-60)
RATE_LIMIT = 15        # Replace with your assigned R (15-20)
WINDOW = 10            # seconds

# ===== Idempotency =====
idempotency_store = {}

@app.post("/orders", status_code=201)
def create_order(
    response: Response,
    idempotency_key: str = Header(..., alias="Idempotency-Key")
):
    if idempotency_key in idempotency_store:
        return idempotency_store[idempotency_key]

    order = {
        "id": str(uuid4()),
        "status": "created"
    }

    idempotency_store[idempotency_key] = order
    return order


# ===== Pagination =====
catalog = [{"id": i} for i in range(1, TOTAL_ORDERS + 1)]

@app.get("/orders")
def list_orders(limit: int = 10, cursor: str = None):
    start = int(cursor) if cursor else 0

    items = catalog[start:start + limit]

    next_cursor = None
    if start + limit < len(catalog):
        next_cursor = str(start + limit)

    return {
        "items": items,
        "next_cursor": next_cursor
    }


# ===== Rate Limiting =====
client_requests = {}

@app.middleware("http")
async def rate_limit(request, call_next):
    client_id = request.headers.get("X-Client-Id")

    if client_id:
        now = time.time()

        if client_id not in client_requests:
            client_requests[client_id] = []

        # Keep only requests in last 10 sec
        client_requests[client_id] = [
            t for t in client_requests[client_id]
            if now - t < WINDOW
        ]

        if len(client_requests[client_id]) >= RATE_LIMIT:
            retry_after = int(
                WINDOW - (now - client_requests[client_id][0])
            ) + 1

            raise HTTPException(
                status_code=429,
                detail="Rate limit exceeded",
                headers={"Retry-After": str(retry_after)}
            )

        client_requests[client_id].append(now)

    return await call_next(request)