from datetime import datetime, timedelta

from fastapi import APIRouter, Request, Depends
from fastapi.templating import Jinja2Templates
from sqlalchemy import func
from sqlalchemy.orm import Session

from ..config import TEMPLATES_DIR
from ..database import get_db
from ..models import Deck, Card, ReviewLog, UserStats
from ..gamification import get_or_create_stats, get_level_progress, get_unlocked_achievements

router = APIRouter()
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))


@router.get("/")
def dashboard(request: Request, db: Session = Depends(get_db)):
    stats = get_or_create_stats(db)
    level_info = get_level_progress(stats.total_xp)
    achievements = get_unlocked_achievements(stats)

    deck_count = db.query(Deck).count()
    card_count = db.query(Card).count()
    due_count = db.query(Card).filter(Card.next_review <= datetime.utcnow()).count()

    # Feature 7: Per-deck mastery stats
    decks = db.query(Deck).all()
    deck_stats = []
    total_mastered = 0
    total_learning = 0
    total_new = 0
    for d in decks:
        cards = db.query(Card).filter(Card.deck_id == d.id).all()
        mastered = sum(1 for c in cards if c.easiness >= 2.5 and c.repetition >= 3)
        learning = sum(1 for c in cards if c.repetition > 0 and not (c.easiness >= 2.5 and c.repetition >= 3))
        new = sum(1 for c in cards if c.repetition == 0)
        total = len(cards)
        deck_due = sum(1 for c in cards if c.next_review <= datetime.utcnow())
        total_mastered += mastered
        total_learning += learning
        total_new += new
        deck_stats.append({
            "deck": d,
            "total": total,
            "mastered": mastered,
            "learning": learning,
            "new": new,
            "due": deck_due,
        })

    mastery_rate = round(total_mastered / card_count * 100) if card_count > 0 else 0

    # Feature 10: Difficult cards count (easiness < 2.0)
    difficult_count = db.query(Card).filter(Card.easiness < 2.0, Card.repetition > 0).count()

    # Feature 9: Learning heatmap - last 90 days
    today = datetime.utcnow().date()
    start_date = today - timedelta(days=89)
    logs = db.query(
        func.date(ReviewLog.reviewed_at).label("day"),
        func.count().label("cnt"),
    ).filter(
        ReviewLog.reviewed_at >= datetime(start_date.year, start_date.month, start_date.day)
    ).group_by(func.date(ReviewLog.reviewed_at)).all()

    day_counts = {str(row.day): row.cnt for row in logs}

    # Build weeks array (columns), each week has 7 days (rows)
    # Start from the Monday of start_date's week
    from datetime import date as date_type
    start_weekday = start_date.weekday()  # 0=Mon
    grid_start = start_date - timedelta(days=start_weekday)

    weeks = []
    current = grid_start
    while current <= today:
        week = []
        for dow in range(7):
            d = current + timedelta(days=dow)
            ds = d.isoformat()
            cnt = day_counts.get(ds, 0)
            in_range = start_date <= d <= today
            week.append({
                "date": ds,
                "count": cnt if in_range else -1,  # -1 means out of range
            })
        weeks.append(week)
        current += timedelta(days=7)

    return templates.TemplateResponse("dashboard.html", {
        "request": request,
        "stats": stats,
        "level": level_info,
        "achievements": achievements,
        "deck_count": deck_count,
        "card_count": card_count,
        "due_count": due_count,
        "deck_stats": deck_stats,
        "mastery_rate": mastery_rate,
        "total_mastered": total_mastered,
        "total_learning": total_learning,
        "total_new": total_new,
        "difficult_count": difficult_count,
        "weeks": weeks,
    })
