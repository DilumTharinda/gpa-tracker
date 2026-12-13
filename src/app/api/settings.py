"""Settings endpoints: GET / PUT /api/settings."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from app.auth import get_current_user_email
from app.repo import Database, get_db
from app.repo.settings_repo import SettingsRepo
from app.schemas import SettingsOut, SettingsUpdate

router = APIRouter(
    prefix="/api/settings",
    tags=["settings"],
    dependencies=[Depends(get_current_user_email)],
)


@router.get("", response_model=SettingsOut)
async def get_settings(db: Database = Depends(get_db)) -> SettingsOut:
    repo = SettingsRepo(db)
    data = await repo.get()
    return SettingsOut(**data)


@router.put("", response_model=SettingsOut)
async def update_settings(
    payload: SettingsUpdate,
    db: Database = Depends(get_db),
) -> SettingsOut:
    repo = SettingsRepo(db)
    current = await repo.get()
    fields = payload.model_fields_set
    updated = await repo.update(
        degree_track=payload.degree_track if "degree_track" in fields and payload.degree_track is not None else current["degree_track"],
        entry_academic_year=payload.entry_academic_year if "entry_academic_year" in fields else current["entry_academic_year"],
        count_nongpa_credits=(
            payload.count_nongpa_credits
            if "count_nongpa_credits" in fields and payload.count_nongpa_credits is not None
            else current["count_nongpa_credits"]
        ),
    )
    return SettingsOut(**updated)
