"""Minimal Flask fixture app with a KNOWN route list, for the adapter 100%-recall acceptance test.

Expected routes (method, path_template) — kept in sync with EXPECTED below:
  GET  /items
  POST /items
  GET  /items/{item_id}
  PUT  /items/{item_id}
  DELETE /items/{item_id}
  GET  /users/{user_id}/items
"""
from flask import Flask

app = Flask(__name__)

EXPECTED = {
    ("GET", "/items"), ("POST", "/items"),
    ("GET", "/items/{item_id}"), ("PUT", "/items/{item_id}"), ("DELETE", "/items/{item_id}"),
    ("GET", "/users/{user_id}/items"),
}


@app.get("/items")
def list_items():
    return {"items": []}


@app.post("/items")
def create_item():
    return {"ok": True}, 201


@app.get("/items/<int:item_id>")
def get_item(item_id: int):
    return {"id": item_id}


@app.put("/items/<int:item_id>")
def update_item(item_id: int):
    return {"id": item_id}


@app.delete("/items/<int:item_id>")
def delete_item(item_id: int):
    return {"deleted": item_id}


@app.get("/users/<int:user_id>/items")
def user_items(user_id: int):
    return {"user": user_id, "items": []}
