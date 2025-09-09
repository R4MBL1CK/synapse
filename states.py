# states.py
from aiogram.fsm.state import State, StatesGroup

class UserMode(StatesGroup):
    """Определяет состояния, в которых может находиться пользователь."""
    QnA = State() # Состояние "Вопросы и Ответы"