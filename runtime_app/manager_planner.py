"""Opt-in local intelligence service. No CAD or persistence dependencies."""
from __future__ import annotations

import os
import re
import secrets
import unicodedata
from typing import Annotated

from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, ConfigDict, Field, StrictStr

app = FastAPI(title="STELL.AI Manager Planning (local prototype)", docs_url=None, redoc_url=None, openapi_url=None)

# Matching is intentionally conservative: explicit labels are also accepted.
DEPARTMENTS = {
    "security": r"guvenlik|siber guvenlik|yetkilendirme",
    "operations": r"operasyon|kuyruk|worker|isci|altyapi",
    "web": r"web|website|web sitesi|site|frontend",
    "procurement": r"satinalma|satin alma|tedarik|maliyet",
    "cad3d": r"3b|3d|cad|step|xt|solidworks|montaj",
    "drawing2d": r"2b|2d|teknik resim|teknik cizim",
    "render": r"render|gorsellestirme",
    "project": r"proje|takvim|is akisi",
    "qa": r"qa|kalite|regresyon|test",
    "secretariat": r"sekreterlik|sekreter|toplanti",
    "management": r"yonetim|yonetici|mudur|genel durum",
}
SAFE_INTENT = re.compile(r"\b(?:rapor\w*|plan\w*|incele\w*|analiz\w*|kontrol\w*|liste\w*|taslak\w*|degerlendir\w*|ozet\w*)\b")
# These operations are not implemented, even after approval.
UNSUPPORTED = re.compile(r"\b(?:sil\w*|deploy\w*|yayimla\w*|yayinla\w*|gonder\w*|calistir\w*|kur(?:un|ulum|mak|ulsun)?|yukle(?:yin|mek|nsin)?|degistir\w*|birlestir\w*|push\w*|satin\s+al(?:in)?|odeme\w*|parola\w*|sifre\w*|durdur\w*)\b")


def normalize(value: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", value.casefold().replace("ı", "i"))
                   if not unicodedata.combining(c))


def interpret(prompt: str) -> dict:
    """Return proposals, never dispatch tasks or interpret prompt as code."""
    clauses = [p.strip() for p in re.split(r"[;\n]+", prompt) if p.strip()]
    if not clauses or len(clauses) > 8:
        return {"status": "clarification", "reason": "1–8 ayrı talimat yazın; noktalı virgül kullanın.", "tasks": []}
    tasks = []
    for clause in clauses:
        normalized = normalize(clause)
        if len(clause) > 500 or UNSUPPORTED.search(normalized):
            return {"status": "clarification", "reason": "Dış işlem veya uzun talimat desteklenmiyor. Yalnızca rapor, inceleme ve plan taslağı isteyin.", "tasks": []}
        explicit, sep, body = normalized.partition(":")
        candidates = []
        if sep:
            candidates = [dept for dept, aliases in DEPARTMENTS.items()
                          if explicit.strip() == dept or re.fullmatch(aliases, explicit.strip())]
            intent = body
        else:
            candidates = [dept for dept, aliases in DEPARTMENTS.items()
                          if re.search(rf"\b(?:{aliases})(?:lar|ler|i|in|ini|nin|da|de|si|sini)?\b", normalized)]
            intent = normalized
        if len(candidates) != 1 or not SAFE_INTENT.search(intent):
            return {"status": "clarification", "reason": "Departmanı ve rapor/plan/inceleme isteğini açık yazın. Örnek: 3B: STEP kontrol planı hazırla; QA: regresyon planı hazırla.", "tasks": []}
        tasks.append({"department": candidates[0], "action": "prepare_brief", "instruction": clause})
    return {"status": "proposed", "tasks": tasks}


class PlanIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    prompt: StrictStr = Field(min_length=2, max_length=2000)


@app.post("/manager/v1/plan")
def plan(data: PlanIn, authorization: Annotated[str | None, Header()] = None):
    token = os.getenv("STELL_MANAGER_PLANNER_TOKEN", "")
    if len(token) < 32 or not token.isascii():
        raise HTTPException(503, "planner_not_configured")
    presented = authorization or ""
    if not presented.isascii() or not secrets.compare_digest(presented, f"Bearer {token}"):
        raise HTTPException(401, "unauthorized")
    return interpret(data.prompt)
