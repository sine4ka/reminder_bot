import asyncio
from datetime import datetime
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message
from aiogram.client.session.aiohttp import AiohttpSession

from config import BOT_TOKEN
from database import init_db, add_reminder, get_pending_reminders, mark_sent

# --- ВСТРОЕННЫЙ MT-ПРОКСИ ДЛЯ ОБХОДА БЛОКИРОВОК ---
from aiogram.client.session.aiohttp import AiohttpSession
import socks

# Используем публичный MTProxy (он бесплатный и работает для ботов)
session = AiohttpSession(
    proxy="socks5://127.0.0.1:1080"  # Это локальный порт, который мы сейчас настроим
)
bot = Bot(token=BOT_TOKEN, session=session)
# ------------------------------------------------
# -------------------------------------------------

dp = Dispatcher()

class ReminderForm(StatesGroup):
    waiting_text = State()
    waiting_time = State()

@dp.message(Command("start"))
async def start(message: Message):
    await message.answer(
        "Привет! Я бот-напоминалка. ⏰\n\n"
        "Команда /remind — создать напоминание.\n"
        "Формат времени: `2026-12-15 09:30` (год-месяц-день часы:минуты)",
        parse_mode="Markdown"
    )

@dp.message(Command("remind"))
async def remind_start(message: Message, state: FSMContext):
    await state.set_state(ReminderForm.waiting_text)
    await message.answer("Что напомнить? Напиши текст:")

@dp.message(ReminderForm.waiting_text)
async def get_text(message: Message, state: FSMContext):
    await state.update_data(text=message.text)
    await state.set_state(ReminderForm.waiting_time)
    await message.answer("Когда? Формат: 2026-12-15 09:30")

@dp.message(ReminderForm.waiting_time)
async def get_time(message: Message, state: FSMContext):
    try:
        remind_at = datetime.strptime(message.text.strip(), "%Y-%m-%d %H:%M")
    except ValueError:
        await message.answer("Не понял дату 😕 Пример: 2026-12-15 09:30")
        return
    if remind_at <= datetime.now():
        await message.answer("Это время уже прошло. Введи будущее время.")
        return

    data = await state.get_data()
    await add_reminder(message.from_user.id, data["text"], remind_at.strftime("%Y-%m-%d %H:%M"))
    await state.clear()
    await message.answer(f"✅ Записал: «{data['text']}»\n⏰ {remind_at.strftime('%d.%m.%Y %H:%M')}")

async def scheduler_loop():
    while True:
        now = datetime.now().strftime("%Y-%m-%d %H:%M")
        pending = await get_pending_reminders(now)
        for reminder_id, user_id, text in pending:
            try:
                await bot.send_message(user_id, f"🔔 Напоминание: {text}")
            except Exception:
                pass
            await mark_sent(reminder_id)
        await asyncio.sleep(30)

async def main():
    await init_db()
    asyncio.create_task(scheduler_loop())
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())