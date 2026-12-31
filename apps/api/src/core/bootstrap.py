"""What is opened when the API starts and closed when it stops."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from shared.database.engine import create_engine
from shared.database.session import create_session_factory
from shared.whatsapp.client import create_whatsapp_client


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    engine = create_engine(app.state.settings.sqlalchemy_url)
    app.state.engine = engine
    app.state.session_factory = create_session_factory(engine)
    app.state.whatsapp = create_whatsapp_client(app.state.settings)
    yield
    if app.state.whatsapp:
        await app.state.whatsapp.close()
    await engine.dispose()
