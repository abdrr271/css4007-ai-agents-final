"""Synthetic, read-only Bookstore fixture. Never use these demo tokens in production."""

from typing import Annotated, Literal

from fastapi import Depends, FastAPI, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from fastapi.responses import JSONResponse

from .models import Record

Mode = Literal["corrected", "vulnerable"]
TOKENS = {"user_a": "demo-user-a", "user_b": "demo-user-b", "admin": "demo-admin"}
BOOKS = [{"id": 15, "title": "API Design", "price": 20},
         {"id": 16, "title": "Agent Engineering", "price": 25}]
ORDERS = {101: {"id": 101, "owner_id": "user_a", "book_id": 15, "quantity": 1},
          202: {"id": 202, "owner_id": "user_b", "book_id": 16, "quantity": 2}}


class Book(Record):
    id: int
    title: str
    price: int


class Order(Record):
    id: int
    owner_id: str
    book_id: int
    quantity: int


class Profile(Record):
    id: str
    display_name: str


class AdminStats(Record):
    order_count: int
    book_count: int


def create_app(mode: Mode = "corrected") -> FastAPI:
    if mode not in {"corrected", "vulnerable"}:
        raise ValueError("Unknown fixture mode")
    app = FastAPI(title="API Sentinel Bookstore (synthetic)", version="0.1.0")
    bearer = HTTPBearer(auto_error=False)

    def identity(auth: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]):
        if auth is None:
            return None
        for name, token in TOKENS.items():
            if auth.credentials == token:
                return name
        raise HTTPException(401, "Invalid demo identity")

    def require_user(user):
        if user is None:
            raise HTTPException(401, "Demo identity required")

    @app.get("/api/books", operation_id="list_books", response_model=list[Book])
    def list_books():
        return BOOKS

    @app.get("/api/books/{book_id}", operation_id="get_book", response_model=Book)
    def get_book(book_id: int):
        for book in BOOKS:
            if book["id"] == book_id:
                return book
        raise HTTPException(404, "Book not found")

    @app.get("/api/orders/{order_id}", operation_id="get_order", response_model=Order)
    def get_order(order_id: int, user=Depends(identity)):
        if mode == "corrected":
            require_user(user)
        order = ORDERS.get(order_id)
        if order is None:
            raise HTTPException(404, "Order not found")
        if mode == "corrected" and user not in {order["owner_id"], "admin"}:
            raise HTTPException(403, "Order belongs to another user")
        return order

    @app.get("/api/profile", operation_id="get_profile", response_model=Profile)
    def get_profile(user=Depends(identity)):
        require_user(user)
        profile = {"id": user, "display_name": f"Synthetic {user}"}
        if mode == "vulnerable":
            profile["internal_note"] = "Synthetic internal-only field"
            # Deliberate fixture flaw: bypass response filtering to expose an extra field.
            return JSONResponse(profile)
        return profile

    @app.get("/api/admin/stats", operation_id="admin_stats", response_model=AdminStats)
    def admin_stats(user=Depends(identity)):
        require_user(user)
        if mode == "corrected" and user != "admin":
            raise HTTPException(403, "Administrator required")
        return {"order_count": len(ORDERS), "book_count": len(BOOKS)}

    return app
