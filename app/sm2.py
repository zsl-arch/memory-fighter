"""SM-2 Spaced Repetition Algorithm.

Quality ratings:
  0 - Complete blackout
  1 - Incorrect, but remembered upon seeing answer
  2 - Incorrect, but answer seemed easy to recall
  3 - Correct with serious difficulty
  4 - Correct with some hesitation
  5 - Perfect recall
"""

from dataclasses import dataclass
from datetime import datetime, timedelta


@dataclass
class SM2Result:
    interval: int
    repetition: int
    easiness: float
    next_review: datetime


def sm2(quality: int, repetition: int, interval: int, easiness: float) -> SM2Result:
    """Calculate new SM-2 scheduling parameters.

    Args:
        quality: Response quality 0-5
        repetition: Current consecutive correct count
        interval: Current interval in days
        easiness: Current easiness factor (EF)

    Returns:
        SM2Result with updated scheduling parameters
    """
    quality = max(0, min(5, quality))

    # Update easiness factor
    new_easiness = easiness + (0.1 - (5 - quality) * (0.08 + (5 - quality) * 0.02))
    new_easiness = max(1.3, new_easiness)

    if quality >= 3:
        # Correct response
        if repetition == 0:
            new_interval = 1
        elif repetition == 1:
            new_interval = 6
        else:
            new_interval = round(interval * new_easiness)
        new_repetition = repetition + 1
    else:
        # Incorrect response - reset
        new_interval = 1
        new_repetition = 0

    next_review = datetime.utcnow() + timedelta(days=new_interval)

    return SM2Result(
        interval=new_interval,
        repetition=new_repetition,
        easiness=new_easiness,
        next_review=next_review,
    )
