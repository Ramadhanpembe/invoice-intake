import os
from pathlib import Path

from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from . import db, labels, forms
from ..checks import check_invoice
from .post_bill import PostBillError, post_bill

HERE = Path(__file__).parent
STORAGE = Path(os.environ["STORAGE_DIR"]).resolve()

app = FastAPI(title="Invoice review")
app.mount("/static", StaticFiles(directory=HERE / "static"), name="static")
templates = Jinja2Templates(directory=HERE / "templates")
templates.env.globals["explain"] = labels.explain


def load_item(item_id: int) -> dict:
    item = db.get_item(item_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Review item not found")
    return item


@app.get("/", response_class=HTMLResponse)
def queue(request: Request):
    return templates.TemplateResponse(request, "queue.html", {"items": db.open_items()})


def panel(request: Request, item_id: int, data: dict, reasons: list[str], 
          error: str | None = None, note: str = ""):
    return templates.TemplateResponse(request, "_panel.html", {
        "item_id": item_id,
        "data": data,
        "reasons": reasons,
        "flagged": labels.problem_fields(reasons),
        "error": error,
        "note": note,
    })


def done(request: Request, message: str, kind: str = "ok"):
    return templates.TemplateResponse(request, "_done.html", {"message": message, "kind": kind})


def closed_message(item: dict) -> str:
    when = item["resolved_at"].strftime("%d %b %Y %H:%M")
    return f"{item['state'].capitalize()} on {when}: {item['note']}"


@app.get("/items/{item_id}", response_class=HTMLResponse)
def detail(request: Request, item_id: int):
    item = load_item(item_id)
    context = {
        "item": item, 
        "item_id": item["id"],
        "is_pdf": item["file_name"].lower().endswith(".pdf"),
        "data": item["data"],
        "reasons": item["reasons"],
        "flagged": labels.problem_fields(item["reasons"]),   
    }
    if item["state"] != "open":
        context["message"] = closed_message(item)
    return templates.TemplateResponse(request, "detail.html", context)


@app.get("/files/{item_id}")
def document_file(item_id: int):
    item = load_item(item_id)
    path = STORAGE / Path(item["file_path"]).name
    if path.parent != STORAGE or not path.is_file():
        raise HTTPException(status_code=404, detail="File not found")
    return FileResponse(path)


@app.post("/items/{item_id}/check", response_class=HTMLResponse)
async def check(request: Request, item_id: int):
    item = load_item(item_id)
    form = await request.form()
    data = forms.form_to_data(form, item["data"])
    return panel(request, item_id, data, check_invoice(data), note=form.get("note", ""))


@app.post("/items/{item_id}/approve", response_class=HTMLResponse)
async def approve(request: Request, item_id: int):
    item = load_item(item_id)
    if item["state"] != "open":
        return done(request, "This item was already closed.", "muted")

    form = await request.form()
    data = forms.form_to_data(form, item["data"])
    reasons = check_invoice(data)
    note = form.get("note", "")
    if reasons:
        return panel(request, item_id, data, reasons, "Fix the problems above before approving.", note)

    try:
        result = post_bill(item["document_id"], data)
    except PostBillError as e:
        return panel(request, item_id, data, reasons, f"Nothing was posted. {e}", note)

    status = result.get("status")
    bill_id = result.get("bill_id")
    if status == "posted":
        db.close_item(item_id, "approved", note=f"Posted as QuickBooks bill {bill_id}", data=data)
        return done(request, f"Posted to QuickBooks as bill {bill_id}.")
    if status == "duplicate":
        db.close_item(item_id, "rejected", note=f"QuickBooks already has bill {bill_id}")
        return done(request, f"QuickBooks already has this bill ({bill_id}), so nothing new was posted. "
                    "The item is closed as rejected.", "muted")

    errors = [r for r in result.get("reasons") or [] if r.startswith("quickbooks:")]
    message = errors[-1] if errors else f"unexpected answer: {result}"
    return panel(request, item_id, data, reasons, f"QuickBooks didn't take the bill. {message}", note)


@app.post("/items/{item_id}/reject", response_class=HTMLResponse)
async def reject(request: Request, item_id: int):
    item = load_item(item_id)
    form = await request.form()
    note = forms.text(form.get("note"))
    if not note:
        data = forms.form_to_data(form, item["data"])
        return panel(request, item_id, data, check_invoice(data), "Write a short note on why, then reject.")
    if not db.close_item(item_id, "rejected", note=note):
        return done(request, "This item was already closed.", "muted")
    return done(request, f"Rejected: {note}", "muted")
