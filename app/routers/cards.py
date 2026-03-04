from fastapi import APIRouter, Request, Depends, Form
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from ..config import TEMPLATES_DIR
from ..database import get_db
from ..models import Card, Deck
from ..gamification import get_or_create_stats

router = APIRouter(prefix="/cards")
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))


@router.get("/add/{deck_id}")
def card_form(deck_id: int, request: Request, db: Session = Depends(get_db)):
    deck = db.query(Deck).filter(Deck.id == deck_id).first()
    if not deck:
        return RedirectResponse("/decks", status_code=303)
    return templates.TemplateResponse("card_form.html", {
        "request": request,
        "deck": deck,
        "card": None,
    })


@router.post("/add/{deck_id}")
def add_card(
    deck_id: int,
    front: str = Form(...),
    back: str = Form(...),
    db: Session = Depends(get_db),
):
    card = Card(deck_id=deck_id, front=front, back=back)
    db.add(card)

    stats = get_or_create_stats(db)
    stats.total_cards_created += 1
    db.commit()

    return RedirectResponse(f"/decks/{deck_id}", status_code=303)


@router.get("/edit/{card_id}")
def edit_card_form(card_id: int, request: Request, db: Session = Depends(get_db)):
    card = db.query(Card).filter(Card.id == card_id).first()
    if not card:
        return RedirectResponse("/decks", status_code=303)
    deck = card.deck
    return templates.TemplateResponse("card_form.html", {
        "request": request,
        "deck": deck,
        "card": card,
    })


@router.post("/edit/{card_id}")
def edit_card(
    card_id: int,
    front: str = Form(...),
    back: str = Form(...),
    db: Session = Depends(get_db),
):
    card = db.query(Card).filter(Card.id == card_id).first()
    if card:
        card.front = front
        card.back = back
        db.commit()
        return RedirectResponse(f"/decks/{card.deck_id}", status_code=303)
    return RedirectResponse("/decks", status_code=303)


@router.post("/delete/{card_id}")
def delete_card(card_id: int, db: Session = Depends(get_db)):
    card = db.query(Card).filter(Card.id == card_id).first()
    if card:
        deck_id = card.deck_id
        db.delete(card)
        db.commit()
        return RedirectResponse(f"/decks/{deck_id}", status_code=303)
    return RedirectResponse("/decks", status_code=303)
