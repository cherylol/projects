from enum import Enum
from math import sqrt


class StudentState(Enum):
    QUEUE = "Очередь"
    PASS = "Сдал"
    FAIL = "Провалил"


class ExaminerState(Enum):
    BUSY = "Занят"
    FREE = "Свободен"
    COFFE_BREAK = "На перерыве"


class ExaminerMood(Enum):
    GOOD = "Хорошее"
    BAD = "Плохое"
    NEUTRAL = "Нейтральное"


PHI = (1 + sqrt(5)) / 2
