import logging
from google import genai
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, MessageHandler,
    CallbackQueryHandler, ContextTypes, filters
)

# ─── Настройки ───────────────────────────────────────────────────────────────
BOT_TOKEN = "8350794738:AAEAUpiqFq5tlpGMlCSbroR3ovQrSUZK85A"
GEMINI_API_KEY = "AIzaSyB_hnzJ4yY9y0XfE8V99ZcAalpoyF7xy1A"

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

client = genai.Client(api_key=GEMINI_API_KEY)

SYSTEM_PROMPT = """Ты — профессиональный Instagram-эксперт и SMM-специалист с 10-летним опытом.
Ты помогаешь пользователям:
1. Анализировать и улучшать их Instagram-аккаунт
2. Оценивать качество контента (Reels, Stories, посты)
3. Генерировать идеи для контента
4. Давать советы по продвижению и набору подписчиков
5. Указывать что стоит удалить или изменить

Отвечай ВСЕГДА на русском языке. Будь конкретным, давай реальные цифры и примеры.
Используй эмодзи для наглядности. Структурируй ответы с заголовками и списками.
Давай честную, иногда жёсткую, но полезную обратную связь."""

# ─── Хранилище сессий ────────────────────────────────────────────────────────
user_sessions = {}

def get_session(user_id: int) -> dict:
    if user_id not in user_sessions:
        user_sessions[user_id] = {"history": [], "mode": None}
    return user_sessions[user_id]

async def ask_gemini(user_id: int, message: str) -> str:
    session = get_session(user_id)

    # Строим историю
    history = []
    for msg in session["history"][-20:]:
        role = "user" if msg["role"] == "user" else "model"
        history.append({"role": role, "parts": [{"text": msg["content"]}]})

    # Добавляем новое сообщение
    history.append({"role": "user", "parts": [{"text": message}]})

    response = client.models.generate_content(
        model="gemini-2.0-flash",
        contents=history,
        config={"system_instruction": SYSTEM_PROMPT}
    )

    reply = response.text
    session["history"].append({"role": "user", "content": message})
    session["history"].append({"role": "assistant", "content": reply})
    return reply

# ─── Клавиатура ──────────────────────────────────────────────────────────────
def main_menu_keyboard():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("📊 Анализ аккаунта", callback_data="analyze_account")],
        [InlineKeyboardButton("🎬 Оценить Reels/Stories", callback_data="evaluate_content")],
        [InlineKeyboardButton("💡 Идеи для контента", callback_data="content_ideas")],
        [InlineKeyboardButton("🚀 Продвижение и подписчики", callback_data="growth")],
        [InlineKeyboardButton("🗑️ Что удалить?", callback_data="what_to_delete")],
        [InlineKeyboardButton("📈 Стратегия аккаунта", callback_data="strategy")],
        [InlineKeyboardButton("💬 Свободный чат с экспертом", callback_data="free_chat")],
    ])

# ─── /start ──────────────────────────────────────────────────────────────────
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    session = get_session(user.id)
    session["history"] = []
    session["mode"] = None
    text = (
        f"👋 Привет, {user.first_name}!\n\n"
        "Я твой личный Instagram-эксперт 🎯\n\n"
        "Помогу тебе:\n"
        "• Разобрать аккаунт по косточкам\n"
        "• Оценить контент честно\n"
        "• Придумать идеи для роста\n"
        "• Набрать подписчиков быстрее\n"
        "• Построить стратегию продвижения\n\n"
        "Выбери с чего начнём 👇"
    )
    await update.message.reply_text(text, reply_markup=main_menu_keyboard())

async def menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("📋 Главное меню:", reply_markup=main_menu_keyboard())

async def reset(update: Update, context: ContextTypes.DEFAULT_TYPE):
    session = get_session(update.effective_user.id)
    session["history"] = []
    session["mode"] = None
    await update.message.reply_text("🔄 История очищена!", reply_markup=main_menu_keyboard())

async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = (
        "🤖 Команды бота:\n\n"
        "/start — Начать заново\n"
        "/menu — Открыть меню\n"
        "/reset — Очистить историю\n"
        "/help — Помощь"
    )
    await update.message.reply_text(text, reply_markup=main_menu_keyboard())

# ─── Режимы ──────────────────────────────────────────────────────────────────
MODE_PROMPTS = {
    "analyze_account": {
        "intro": "📊 Анализ аккаунта\n\nОпиши свой аккаунт:\n• Ниша / тема\n• Сколько подписчиков\n• Как давно ведёшь\n• @username или ссылка\n• Какой контент публикуешь\n\nЧем больше расскажешь — тем точнее анализ!",
        "context": "Пользователь хочет полный анализ Instagram аккаунта. Дай детальный разбор с оценками 1-10 и конкретными рекомендациями."
    },
    "evaluate_content": {
        "intro": "🎬 Оценка Reels/Stories\n\nОпиши контент:\n• Тема и идея\n• Хук (первые 3 секунды)\n• Длительность\n• О чём говоришь/показываешь\n• Музыка, текст, переходы",
        "context": "Пользователь хочет оценить контент для Instagram. Оцени: хук, ценность, вирусный потенциал, CTA. Дай оценку 1-10 и конкретные улучшения."
    },
    "content_ideas": {
        "intro": "💡 Идеи для контента\n\nРасскажи:\n• Твоя ниша\n• Целевая аудитория\n• Какой контент уже делаешь\n• Что хочешь показывать\n\nПридумаю 10+ идей специально для тебя!",
        "context": "Пользователь просит идеи для Instagram. Предложи минимум 10 конкретных идей для Reels, Stories и постов с хуками и форматами."
    },
    "growth": {
        "intro": "🚀 Продвижение и подписчики\n\nРасскажи:\n• Сколько сейчас подписчиков?\n• Цель — сколько хочешь набрать?\n• Есть бюджет на рекламу?\n• Что уже пробовал?\n• Ниша аккаунта\n\nДам пошаговый план роста!",
        "context": "Пользователь хочет набрать подписчиков. Дай конкретный план: бесплатные методы (хэштеги, коллабы, reels стратегия, время постинга), платные методы, реальные ожидания."
    },
    "what_to_delete": {
        "intro": "🗑️ Что удалить?\n\nОпиши ситуацию:\n• Какие посты набирают мало просмотров?\n• Какие темы не заходят?\n• Что выбивается из стиля?\n• Общая статистика аккаунта\n\nПомогу понять что тянет вниз!",
        "context": "Пользователь хочет очистить аккаунт. Объясни какие посты вредят, дай чёткие критерии что удалять и что оставить."
    },
    "strategy": {
        "intro": "📈 Стратегия аккаунта\n\nРасскажи о целях:\n• Цель (личный бренд, продажи, популярность?)\n• Ниша и целевая аудитория\n• Текущее состояние\n• Горизонт (1 месяц / 3 месяца / год)\n\nПострою стратегию под тебя!",
        "context": "Пользователь хочет стратегию Instagram. Дай структурированный план: позиционирование, контент-план, расписание, KPI, точки роста."
    },
    "free_chat": {
        "intro": "💬 Свободный чат с экспертом\n\nСпрашивай что угодно про Instagram!\n\nНапример:\n• Почему упали охваты?\n• Как писать цепляющие подписи?\n• Какое время лучше для постинга?\n• Как работать с брендами?\n\nСпрашивай! 👇",
        "context": "Свободный чат про Instagram. Отвечай как опытный SMM-эксперт."
    }
}

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data
    user_id = query.from_user.id
    session = get_session(user_id)

    if data in MODE_PROMPTS:
        mode_info = MODE_PROMPTS[data]
        session["mode"] = data
        session["history"] = [
            {"role": "user", "content": f"[Контекст: {mode_info['context']}]"},
            {"role": "assistant", "content": "Понял, готов помочь!"}
        ]
        keyboard = InlineKeyboardMarkup([
            [InlineKeyboardButton("◀️ Главное меню", callback_data="back_to_menu")]
        ])
        await query.edit_message_text(mode_info["intro"], reply_markup=keyboard)

    elif data == "back_to_menu":
        session["history"] = []
        session["mode"] = None
        await query.edit_message_text("📋 Главное меню:", reply_markup=main_menu_keyboard())

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    session = get_session(user_id)
    text = update.message.text

    if not session.get("mode"):
        await update.message.reply_text("Выбери раздел 👇", reply_markup=main_menu_keyboard())
        return

    await context.bot.send_chat_action(chat_id=update.effective_chat.id, action="typing")

    try:
        reply = await ask_gemini(user_id, text)
        keyboard = InlineKeyboardMarkup([
            [InlineKeyboardButton("◀️ Главное меню", callback_data="back_to_menu")]
        ])
        if len(reply) > 4000:
            parts = [reply[i:i+4000] for i in range(0, len(reply), 4000)]
            for i, part in enumerate(parts):
                if i == len(parts) - 1:
                    await update.message.reply_text(part, reply_markup=keyboard)
                else:
                    await update.message.reply_text(part)
        else:
            await update.message.reply_text(reply, reply_markup=keyboard)
    except Exception as e:
        logger.error(f"Error: {e}")
        await update.message.reply_text("⚠️ Ошибка. Попробуй ещё раз или нажми /start")

def main():
    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("menu", menu))
    app.add_handler(CommandHandler("reset", reset))
    app.add_handler(CommandHandler("help", help_cmd))
    app.add_handler(CallbackQueryHandler(button_handler))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    print("✅ Бот запущен!")
    app.run_polling()

if __name__ == "__main__":
    main()
