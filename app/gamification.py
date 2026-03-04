"""Gamification system: XP, levels, streaks, achievements."""

import math
from datetime import date, timedelta
from sqlalchemy.orm import Session

from .models.user_stats import UserStats


# --- Achievement definitions ---

ACHIEVEMENTS = {
    "first_review": {"name": "初次复习", "desc": "完成第一次复习", "icon": "🎯", "condition": lambda s: s.total_reviews >= 1},
    "streak_3": {"name": "三日坚持", "desc": "连续复习3天", "icon": "🔥", "condition": lambda s: s.streak_days >= 3},
    "streak_7": {"name": "一周战士", "desc": "连续复习7天", "icon": "⚔️", "condition": lambda s: s.streak_days >= 7},
    "streak_30": {"name": "月度大师", "desc": "连续复习30天", "icon": "👑", "condition": lambda s: s.streak_days >= 30},
    "cards_10": {"name": "初建牌库", "desc": "创建10张卡片", "icon": "📝", "condition": lambda s: s.total_cards_created >= 10},
    "cards_50": {"name": "知识储备", "desc": "创建50张卡片", "icon": "📚", "condition": lambda s: s.total_cards_created >= 50},
    "cards_200": {"name": "卡片大师", "desc": "创建200张卡片", "icon": "🏆", "condition": lambda s: s.total_cards_created >= 200},
    "reviews_100": {"name": "百次复习", "desc": "完成100次复习", "icon": "💪", "condition": lambda s: s.total_reviews >= 100},
    "reviews_500": {"name": "复习达人", "desc": "完成500次复习", "icon": "🌟", "condition": lambda s: s.total_reviews >= 500},
    "reviews_1000": {"name": "记忆冠军", "desc": "完成1000次复习", "icon": "🏅", "condition": lambda s: s.total_reviews >= 1000},
    "xp_1000": {"name": "千分学者", "desc": "累计获得1000经验", "icon": "✨", "condition": lambda s: s.total_xp >= 1000},
    "xp_10000": {"name": "万分宗师", "desc": "累计获得10000经验", "icon": "💎", "condition": lambda s: s.total_xp >= 10000},
}


def get_level(xp: int) -> int:
    """Calculate level from XP. Level = floor(sqrt(XP / 50))."""
    if xp <= 0:
        return 0
    return int(math.sqrt(xp / 50))


def get_level_progress(xp: int) -> dict:
    """Get current level and progress toward next level."""
    level = get_level(xp)
    current_threshold = level * level * 50
    next_threshold = (level + 1) * (level + 1) * 50
    progress = xp - current_threshold
    needed = next_threshold - current_threshold
    return {
        "level": level,
        "xp": xp,
        "progress": progress,
        "needed": needed,
        "percent": round(progress / needed * 100) if needed > 0 else 100,
    }


def calculate_xp(quality: int, streak_days: int) -> int:
    """Calculate XP earned for a single review.

    Base: 10 XP
    Quality bonus: quality * 3
    Streak bonus: min(streak_days, 30) (capped at 30)
    Perfect bonus: +15 if quality == 5
    """
    base = 10
    quality_bonus = quality * 3
    streak_bonus = min(streak_days, 30)
    perfect_bonus = 15 if quality == 5 else 0
    return base + quality_bonus + streak_bonus + perfect_bonus


def get_or_create_stats(db: Session) -> UserStats:
    """Get the singleton user stats row, creating it if needed."""
    stats = db.query(UserStats).filter(UserStats.id == 1).first()
    if not stats:
        stats = UserStats(id=1)
        db.add(stats)
        db.commit()
        db.refresh(stats)
    return stats


def update_streak(stats: UserStats) -> None:
    """Update the review streak based on today's date."""
    today = date.today().isoformat()
    if stats.last_review_date == today:
        return  # Already reviewed today, streak unchanged

    yesterday = (date.today() - timedelta(days=1)).isoformat()
    if stats.last_review_date == yesterday:
        stats.streak_days += 1
    elif stats.last_review_date is None:
        stats.streak_days = 1
    else:
        stats.streak_days = 1  # Streak broken

    stats.last_review_date = today


def check_achievements(stats: UserStats) -> list[dict]:
    """Check and unlock any new achievements. Returns list of newly unlocked."""
    current = set(stats.achievements.split(",")) if stats.achievements else set()
    newly_unlocked = []

    for aid, ach in ACHIEVEMENTS.items():
        if aid not in current and ach["condition"](stats):
            current.add(aid)
            newly_unlocked.append({"id": aid, **ach})

    if newly_unlocked:
        current.discard("")
        stats.achievements = ",".join(sorted(current))

    return newly_unlocked


def get_unlocked_achievements(stats: UserStats) -> list[dict]:
    """Get all unlocked achievements with details."""
    current = set(stats.achievements.split(",")) if stats.achievements else set()
    current.discard("")
    result = []
    for aid in current:
        if aid in ACHIEVEMENTS:
            result.append({"id": aid, **ACHIEVEMENTS[aid]})
    return result
