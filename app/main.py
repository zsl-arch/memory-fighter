from fastapi import FastAPI
from fastapi.templating import Jinja2Templates

from .config import TEMPLATES_DIR
from .database import init_db
from .routers import dashboard, decks, cards, review, import_export

app = FastAPI(title="Memory Fighter", redirect_slashes=False)
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))


@app.on_event("startup")
def startup():
    init_db()


app.include_router(dashboard.router)
app.include_router(decks.router)
app.include_router(cards.router)
app.include_router(review.router)
app.include_router(import_export.router)
