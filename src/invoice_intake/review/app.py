import os
from pathlib import Path

from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from . import db, labels, forms
from ..checks import check_invoice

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


@app.get("/items/{item_id}", response_class=HTMLResponse)
def detail(request: Request, item_id: int):
    item = load_item(item_id)
    is_pdf = item["file_name"].lower().endswith(".pdf")
    return templates.TemplateResponse(
        request, 
        "detail.html", 
        {
            "item_id": item["id"],
            "item": item, 
            "is_pdf": is_pdf,
            "data": item["data"],
            "reasons": item["reasons"],
            "flagged": labels.problem_fields(item["reasons"]),
        }
    )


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
    reasons = check_invoice(data)
    return templates.TemplateResponse(request, "_panel.html", {
        "item_id": item_id,
        "data": data,
        "reasons": reasons,
        "flagged": labels.problem_fields(reasons),
    })
