import json
from datetime import datetime
from urllib.parse import quote

from fastapi import APIRouter, Depends, UploadFile, File
from fastapi.responses import JSONResponse, RedirectResponse
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Deck, Card
from ..gamification import get_or_create_stats

router = APIRouter()


@router.get("/decks/{deck_id}/export")
def export_deck(deck_id: int, db: Session = Depends(get_db)):
    """Export a deck and its cards as JSON download."""
    deck = db.query(Deck).filter(Deck.id == deck_id).first()
    if not deck:
        return JSONResponse({"error": "Deck not found"}, status_code=404)

    cards = db.query(Card).filter(Card.deck_id == deck_id).all()
    data = {
        "name": deck.name,
        "description": deck.description,
        "color": deck.color,
        "exported_at": datetime.utcnow().isoformat(),
        "cards": [{"front": c.front, "back": c.back} for c in cards],
    }

    filename = quote(deck.name) + ".json"
    return JSONResponse(
        content=data,
        headers={
            "Content-Disposition": f"attachment; filename*=UTF-8''{filename}",
        },
    )


@router.post("/decks/import")
async def import_deck(file: UploadFile = File(...), db: Session = Depends(get_db)):
    """Import a deck from a JSON file."""
    try:
        content = await file.read()
        data = json.loads(content.decode("utf-8"))
    except Exception:
        return RedirectResponse("/decks?error=invalid_file", status_code=303)

    name = data.get("name", "导入的牌组")
    description = data.get("description", "")
    color = data.get("color", "#f59e0b")
    cards_data = data.get("cards", [])

    deck = Deck(name=name, description=description, color=color)
    db.add(deck)
    db.flush()

    stats = get_or_create_stats(db)
    for card_data in cards_data:
        front = card_data.get("front", "")
        back = card_data.get("back", "")
        if front and back:
            card = Card(deck_id=deck.id, front=front, back=back)
            db.add(card)
            stats.total_cards_created += 1

    db.commit()
    return RedirectResponse(f"/decks/{deck.id}", status_code=303)
