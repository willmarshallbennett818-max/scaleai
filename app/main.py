from fastapi import FastAPI, File, UploadFile, Form, Request, Depends
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
from typing import Optional, List
import os
import uuid
import datetime as dt

from .models import init_db, get_session, WeightLog
from .weight_estimator import estimate_weight_from_image

app = FastAPI(title="AI Scale")

app.mount("/static", StaticFiles(directory="static"), name="static")
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")

templates = Jinja2Templates(directory="templates")

@app.on_event("startup")
async def startup_event():
    init_db()

class WeightLogCreate(BaseModel):
    user_id: str
    image_path: str
    estimated_weight_kg: float
    timestamp: Optional[dt.datetime] = None

@app.get("/", response_class=HTMLResponse)
async def home(request: Request, db=Depends(get_session)):
    logs = db.query(WeightLog).order_by(WeightLog.timestamp.desc()).limit(20).all()
    return templates.TemplateResponse("index.html", {"request": request, "logs": logs})

@app.get("/logs", response_class=HTMLResponse)
async def list_logs(request: Request, db=Depends(get_session)):
    logs = db.query(WeightLog).order_by(WeightLog.timestamp.desc()).all()
    return templates.TemplateResponse("logs.html", {"request": request, "logs": logs})

@app.post("/estimate")
async def estimate(user_id: str = Form("default"), file: UploadFile = File(...), db=Depends(get_session)):
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in [".jpg", ".jpeg", ".png", ".bmp"]:
        return RedirectResponse("/", status_code=303)
    fname = f"{uuid.uuid4().hex}{ext}"
    save_path = os.path.join("uploads", fname)
    with open(save_path, "wb") as out:
        out.write(await file.read())

    estimated = estimate_weight_from_image(save_path)

    log = WeightLog(
        user_id=user_id,
        image_path=f"/uploads/{fname}",
        estimated_weight_kg=float(estimated),
        timestamp=dt.datetime.utcnow(),
    )
    db.add(log)
    db.commit()

    return RedirectResponse("/", status_code=303)
