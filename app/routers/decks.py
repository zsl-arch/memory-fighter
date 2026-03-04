from datetime import datetime

from fastapi import APIRouter, Request, Depends, Form
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from ..config import TEMPLATES_DIR
from ..database import get_db
from ..models import Deck, Card

router = APIRouter(prefix="/decks")
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))


@router.get("")
def list_decks(request: Request, db: Session = Depends(get_db)):
    decks = db.query(Deck).order_by(Deck.created_at.desc()).all()
    deck_infos = []
    for d in decks:
        total = db.query(Card).filter(Card.deck_id == d.id).count()
        due = db.query(Card).filter(
            Card.deck_id == d.id, Card.next_review <= datetime.utcnow()
        ).count()
        deck_infos.append({"deck": d, "total": total, "due": due})
    return templates.TemplateResponse("decks.html", {
        "request": request,
        "deck_infos": deck_infos,
    })


@router.post("")
def create_deck(
    name: str = Form(...),
    description: str = Form(""),
    color: str = Form("#f59e0b"),
    db: Session = Depends(get_db),
):
    deck = Deck(name=name, description=description, color=color)
    db.add(deck)
    db.commit()
    return RedirectResponse(f"/decks/{deck.id}", status_code=303)


@router.get("/{deck_id}")
def deck_detail(deck_id: int, request: Request, db: Session = Depends(get_db)):
    deck = db.query(Deck).filter(Deck.id == deck_id).first()
    if not deck:
        return RedirectResponse("/decks", status_code=303)
    cards = db.query(Card).filter(Card.deck_id == deck_id).order_by(Card.created_at.desc()).all()
    due_count = db.query(Card).filter(
        Card.deck_id == deck_id, Card.next_review <= datetime.utcnow()
    ).count()

    # Feature 7: Card stats
    mastered = sum(1 for c in cards if c.easiness >= 2.5 and c.repetition >= 3)
    learning = sum(1 for c in cards if c.repetition > 0 and not (c.easiness >= 2.5 and c.repetition >= 3))
    new_count = sum(1 for c in cards if c.repetition == 0)
    avg_ef = round(sum(c.easiness for c in cards) / len(cards), 2) if cards else 0
    difficult_count = sum(1 for c in cards if c.easiness < 2.0 and c.repetition > 0)

    # Serialize cards for Alpine.js x-for (Feature 6)
    cards_json = [{
        "id": c.id,
        "front": c.front,
        "back": c.back,
        "interval": c.interval,
        "repetition": c.repetition,
        "easiness": c.easiness,
        "next_review": c.next_review.isoformat() if c.next_review else "",
    } for c in cards]

    return templates.TemplateResponse("deck_detail.html", {
        "request": request,
        "deck": deck,
        "cards": cards_json,
        "due_count": due_count,
        "mastered": mastered,
        "learning": learning,
        "new_count": new_count,
        "avg_ef": avg_ef,
        "difficult_count": difficult_count,
    })


@router.post("/{deck_id}/edit")
def edit_deck(
    deck_id: int,
    name: str = Form(...),
    description: str = Form(""),
    color: str = Form("#f59e0b"),
    db: Session = Depends(get_db),
):
    deck = db.query(Deck).filter(Deck.id == deck_id).first()
    if deck:
        deck.name = name
        deck.description = description
        deck.color = color
        db.commit()
    return RedirectResponse(f"/decks/{deck_id}", status_code=303)


@router.post("/{deck_id}/delete")
def delete_deck(deck_id: int, db: Session = Depends(get_db)):
    deck = db.query(Deck).filter(Deck.id == deck_id).first()
    if deck:
        db.delete(deck)
        db.commit()
    return RedirectResponse("/decks", status_code=303)
