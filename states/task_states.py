from aiogram.fsm.state import State, StatesGroup

class AdminTaskForm(StatesGroup):
    title = State()
    description = State()
    assigned_to = State()
    deadline = State()

class WorkerTaskForm(StatesGroup):
    title = State()
    description = State()
    deadline = State()

class ReviewForm(StatesGroup):
    new_deadline = State()
    new_comment = State()

class RegisterForm(StatesGroup):
    full_name = State()