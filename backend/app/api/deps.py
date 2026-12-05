"""FastAPI dependencies backed by application state."""

from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from app.config import Settings
from app.evaluation.llm.base import LLMProvider


def get_db(request: Request) -> Iterator[Session]:
    with request.app.state.db.session() as session:
        yield session


def get_settings(request: Request) -> Settings:
    return request.app.state.settings


def get_llm_provider(request: Request) -> LLMProvider:
    return request.app.state.llm


DbSession = Annotated[Session, Depends(get_db)]
AppSettings = Annotated[Settings, Depends(get_settings)]
LLM = Annotated[LLMProvider, Depends(get_llm_provider)]
