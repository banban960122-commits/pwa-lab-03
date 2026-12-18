"""启思 · 实验三后端：/app/ 静态托管 + /api/* 业务接口（含 client_id 幂等去重）。"""
import os

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from typing import Optional

from orchestrator import Orchestrator

APP_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "frontend"))
o = Orchestrator()
app = FastAPI(title="启思 · 实验三 PWA 后端")


class AnswerReq(BaseModel):
    learner_id: str
    node_id: str
    index: int
    answer: int
    client_id: Optional[str] = None


@app.get("/api/health")
def health():
    return {"ok": True, "cache": "qisi-app-v7", "app_dir": APP_DIR}


@app.get("/api/path")
def path(learner_id: str = "u_1001"):
    return o.path(learner_id)


@app.get("/api/quiz")
def quiz(learner_id: str = "u_1001", node_id: str = "convergence_test"):
    q = o.quiz(learner_id, node_id)
    if q is None:
        return JSONResponse({"detail": "未知知识点"}, status_code=404)
    return q


@app.post("/api/answer")
def answer(req: AnswerReq):
    r = o.submit_answer(req.model_dump())
    return JSONResponse(r["body"], status_code=r["status"])


@app.get("/api/report/{learner_id}")
def report(learner_id: str):
    return o.report(learner_id)


@app.get("/api/dedup/{client_id}")
def dedup(client_id: str):
    return {"client_id": client_id, "cached": o.store.get_dedup(client_id)}


@app.post("/api/reset")
def reset():
    o.store.clear()
    return {"ok": True, "msg": "state cleared"}


# /app 静态托管（构建产物）；放最后注册，避免遮蔽 /api/*
if os.path.isdir(APP_DIR):
    app.mount("/app", StaticFiles(directory=APP_DIR, html=True), name="app")


@app.get("/")
def root():
    return {"msg": "启思后端已启动，请访问 http://127.0.0.1:8000/app/"}
