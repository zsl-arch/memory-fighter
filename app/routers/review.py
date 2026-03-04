from datetime import datetime

from fastapi import APIRouter, Request, Depends
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from ..config import TEMPLATES_DIR
from ..database import get_db
from ..models import Card, ReviewLog, Deck
from ..schemas.review import ReviewAnswer
from ..sm2 import sm2
from ..gamification import (
    get_or_create_stats, update_streak, calculate_xp,
    check_achievements, get_level_progress,
)

router = APIRouter(prefix="/review")
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))


@router.get("/")
def review_select(request: Request, db: Session = Depends(get_db)):
    """Redirect to review all due cards, or show deck selection."""
    due = db.query(Card).filter(Card.next_review <= datetime.utcnow()).count()
    if due == 0:
        return RedirectResponse("/", status_code=303)
    return RedirectResponse("/review/session?deck_id=0", status_code=303)


@router.get("/session")
def review_session(request: Request, deck_id: int = 0, mode: str = "", db: Session = Depends(get_db)):
    """Start a review session page."""
    if mode == "difficult":
        query = db.query(Card).filter(Card.easiness < 2.0, Card.repetition > 0)
        if deck_id > 0:
            query = query.filter(Card.deck_id == deck_id)
            deck = db.query(Deck).filter(Deck.id == deck_id).first()
            deck_name = (deck.name if deck else "未知牌组") + " - 困难卡片"
        else:
            deck_name = "困难卡片"
    else:
        query = db.query(Card).filter(Card.next_review <= datetime.utcnow())
        if deck_id > 0:
            query = query.filter(Card.deck_id == deck_id)
            deck = db.query(Deck).filter(Deck.id == deck_id).first()
            deck_name = deck.name if deck else "未知牌组"
        else:
            deck_name = "全部牌组"

    due_count = query.count()
    if due_count == 0:
        return RedirectResponse("/", status_code=303)

    stats = get_or_create_stats(db)
    level_info = get_level_progress(stats.total_xp)

    return templates.TemplateResponse("review.html", {
        "request": request,
        "deck_id": deck_id,
        "deck_name": deck_name,
        "due_count": due_count,
        "stats": stats,
        "level": level_info,
        "mode": mode,
    })


@router.get("/cards")
def get_review_cards(deck_id: int = 0, mode: str = "", db: Session = Depends(get_db)):
    """API: Get due cards for review (max 20)."""
    if mode == "difficult":
        query = db.query(Card).filter(Card.easiness < 2.0, Card.repetition > 0)
    else:
        query = db.query(Card).filter(Card.next_review <= datetime.utcnow())
    if deck_id > 0:
        query = query.filter(Card.deck_id == deck_id)

    # Priority: most overdue first, then lowest easiness
    cards = query.order_by(Card.next_review.asc(), Card.easiness.asc()).limit(20).all()

    return [{
        "id": c.id,
        "front": c.front,
        "back": c.back,
        "deck_id": c.deck_id,
        "easiness": c.easiness,
        "interval": c.interval,
        "repetition": c.repetition,
    } for c in cards]


@router.post("/answer")
def submit_answer(answer: ReviewAnswer, db: Session = Depends(get_db)):
    """API: Submit a review answer, return XP and achievement info."""
    card = db.query(Card).filter(Card.id == answer.card_id).first()
    if not card:
        return JSONResponse({"error": "Card not found"}, status_code=404)

    # Save old values for log
    old_easiness = card.easiness
    old_interval = card.interval

    # Apply SM-2
    result = sm2(answer.quality, card.repetition, card.interval, card.easiness)
    card.interval = result.interval
    card.repetition = result.repetition
    card.easiness = result.easiness
    card.next_review = result.next_review
    card.last_review = datetime.utcnow()

    # Update stats
    stats = get_or_create_stats(db)
    update_streak(stats)
    xp = calculate_xp(answer.quality, stats.streak_days)
    stats.total_xp += xp
    stats.total_reviews += 1

    # Log review
    log = ReviewLog(
        card_id=card.id,
        quality=answer.quality,
        easiness_before=old_easiness,
        easiness_after=card.easiness,
        interval_before=old_interval,
        interval_after=card.interval,
        xp_earned=xp,
    )
    db.add(log)

    # Check achievements
    new_achievements = check_achievements(stats)

    db.commit()

    level_info = get_level_progress(stats.total_xp)

    return {
        "xp_earned": xp,
        "total_xp": stats.total_xp,
        "level": level_info,
        "streak_days": stats.streak_days,
        "new_interval": card.interval,
        "new_easiness": round(card.easiness, 2),
        "new_achievements": [{"name": a["name"], "icon": a["icon"], "desc": a["desc"]} for a in new_achievements],
    }


@router.get("/summary")
def review_summary(
    request: Request,
    reviewed: int = 0,
    xp_earned: int = 0,
    db: Session = Depends(get_db),
):
    """Show review session summary."""
    stats = get_or_create_stats(db)
    level_info = get_level_progress(stats.total_xp)

    return templates.TemplateResponse("review_summary.html", {
        "request": request,
        "reviewed": reviewed,
        "xp_earned": xp_earned,
        "stats": stats,
        "level": level_info,
    })
