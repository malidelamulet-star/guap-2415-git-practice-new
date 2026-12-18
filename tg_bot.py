# tg_bot.py - ФИНАЛЬНАЯ РАБОЧАЯ ВЕРСИЯ ДЛЯ AIOGRAM 3.X
# ВНЕДРЕН МНОГОСТРОЧНЫЙ ВВОД МЕРОПРИЯТИЙ И ФУНКЦИЯ ИЗМЕНЕНИЯ ДАТЫ

import os
import database
from dotenv import load_dotenv

import asyncio
from datetime import datetime

# --- ИМПОРТЫ AIOGRAM 3.X ---
from aiogram import Bot, Dispatcher, types, F
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardMarkup, KeyboardButton
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.client.default import DefaultBotProperties

# --- 1. Настройка окружения и токенов ---
load_dotenv()

# ВАШИ ТОКЕНЫ И ПЕРЕМЕННЫЕ
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")

# Инициализация Бота и Диспетчера
storage = MemoryStorage()
bot = Bot(
    token=TELEGRAM_BOT_TOKEN,
    default=DefaultBotProperties(parse_mode="Markdown")
)
dp = Dispatcher(storage=storage)

# --- 2. Константы и Хранилище ---
DEVELOPER_CODE = "381911"
DEVELOPER_ID = 0

# Кнопки главного меню и разработчика
MAIN_BUTTONS = ["🧭 Прокачка навыков", "🗓️ Мероприятия", "🔑 Коды"]

# НОВЫЕ КНОПКИ ДЛЯ МЕНЮ РАЗРАБОТЧИКА
DEV_MAIN_BUTTONS = [
    "⚙️ Управление рекомендациями",
    "⚙️ Управление мероприятиями",
    "⚙️ Управление кодами",
    "🚪 Выйти"
]

# Кнопки подменю Рекомендаций
REC_SUB_BUTTONS = [
    "➕ Добавить рекомендацию",
    "🗑️ Удалить рекомендацию",
    "⬅️ Назад в меню разработчика"
]

# Кнопки подменю Мероприятий - ОБНОВЛЕНО
EVENT_SUB_BUTTONS = [
    "➕ Добавить мероприятие",
    "🗑️ Удалить мероприятие",
    "🔄 Изменить дату",  # НОВАЯ КНОПКА
    "⬅️ Назад в меню разработчика"
]

# Кнопки подменю Кодов
CODE_SUB_BUTTONS = [
    "➕ Создать новый код",
    "🗑️ Удалить код",
]


# --- ФУНКЦИИ-ФИЛЬТРЫ И ГЕНЕРАТОРЫ КЛАВИАТУР ---

def is_developer(message: types.Message):
    """Проверяет, является ли пользователь разработчиком."""
    return message.from_user.id == DEVELOPER_ID


def get_main_keyboard(is_dev: bool = False) -> ReplyKeyboardMarkup:
    """Генерирует основную клавиатуру, добавляя кнопки разработчика при необходимости."""

    # Кнопки пользователя (первые два ряда)
    user_keyboard = [
        [KeyboardButton(text=MAIN_BUTTONS[0]), KeyboardButton(text=MAIN_BUTTONS[1])],
        [KeyboardButton(text=MAIN_BUTTONS[2])]
    ]

    # Кнопки разработчика (добавляются в конец)
    if is_dev:
        user_keyboard.extend([
            [KeyboardButton(text=DEV_MAIN_BUTTONS[0]), KeyboardButton(text=DEV_MAIN_BUTTONS[1])],
            [KeyboardButton(text=DEV_MAIN_BUTTONS[2]), KeyboardButton(text=DEV_MAIN_BUTTONS[3])]
        ])

    kb = ReplyKeyboardMarkup(
        keyboard=user_keyboard,
        resize_keyboard=True,
        one_time_keyboard=False
    )
    return kb


# --- 3. FSM для Режимов ---

class AddRecommendation(StatesGroup):
    waiting_for_title = State()
    waiting_for_description = State()
    waiting_for_category = State()
    waiting_for_link = State()


class DeleteRecommendation(StatesGroup):
    waiting_for_id = State()


class AddEvent(StatesGroup):
    # Обновлено: Теперь только одно состояние для сбора всех данных
    waiting_for_all_data = State()


class DeleteEvent(StatesGroup):
    waiting_for_id = State()


# НОВОЕ: FSM для изменения даты мероприятия
class EditEventDate(StatesGroup):
    waiting_for_event_id = State()
    waiting_for_new_date = State()


class Codes(StatesGroup):
    waiting_for_code = State()


class AddCode(StatesGroup):
    waiting_for_code_value = State()
    waiting_for_code_description = State()
    waiting_for_code_link = State()


class DeleteCode(StatesGroup):
    waiting_for_code_id = State()


# --- 4. Клавиатуры (Константы) ---

skills_menu_keyboard = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="📚 Рекомендованные разделы", callback_data="show_recommended")]
])

# ИСПРАВЛЕНО: ReplyKeyboardMarkup требует явного аргумента 'keyboard'
cancel_keyboard = ReplyKeyboardMarkup(
    keyboard=[[KeyboardButton(text="Отмена")]],
    resize_keyboard=True,
    one_time_keyboard=True
)

# Клавиатуры подменю разработчика
rec_management_kb = ReplyKeyboardMarkup(resize_keyboard=True, one_time_keyboard=True, keyboard=[
    [KeyboardButton(text=REC_SUB_BUTTONS[0]), KeyboardButton(text=REC_SUB_BUTTONS[1])],
    [KeyboardButton(text=REC_SUB_BUTTONS[2])]
])

# Клавиатура управления мероприятиями - ОБНОВЛЕНО
event_management_kb = ReplyKeyboardMarkup(resize_keyboard=True, one_time_keyboard=True, keyboard=[
    [KeyboardButton(text=EVENT_SUB_BUTTONS[0]), KeyboardButton(text=EVENT_SUB_BUTTONS[1])],
    [KeyboardButton(text=EVENT_SUB_BUTTONS[2])],  # НОВАЯ КНОПКА
    [KeyboardButton(text=EVENT_SUB_BUTTONS[3])]
])

codes_management_kb = ReplyKeyboardMarkup(resize_keyboard=True, one_time_keyboard=True, keyboard=[
    [KeyboardButton(text=CODE_SUB_BUTTONS[0]), KeyboardButton(text=CODE_SUB_BUTTONS[1])],
    [KeyboardButton(text=REC_SUB_BUTTONS[2])]
])


# --- 5. Общие Обработчики Команд и Сообщений ---

@dp.message(F.text == "/start")
@dp.message(F.text == "/menu")
async def send_welcome(message: types.Message, state: FSMContext):
    """Обработка команды /start и выход из любого состояния"""
    await state.clear()

    is_current_dev = message.from_user.id == DEVELOPER_ID

    await message.reply(
        "Привет! Я **КОМПАС** — твой навигатор в мире развития навыков и мероприятий Центра компетенций ГУАП!\n"
        "Выберите действие в меню ниже:",
        reply_markup=get_main_keyboard(is_dev=is_current_dev)
    )


@dp.message(F.text == "Отмена")
async def process_cancel_command(message: types.Message, state: FSMContext):
    """Обработчик кнопки Отмена"""
    await state.clear()
    is_current_dev = message.from_user.id == DEVELOPER_ID
    await message.reply("Действие отменено.", reply_markup=get_main_keyboard(is_dev=is_current_dev))


@dp.message(F.text == MAIN_BUTTONS[0])  # 🧭 Прокачка навыков
async def show_skills_menu(message: types.Message):
    await message.reply(
        "Выберите, как вы хотите найти материалы:",
        reply_markup=skills_menu_keyboard
    )


@dp.message(F.text == MAIN_BUTTONS[1])  # 🗓️ Мероприятия
async def show_events_list(message: types.Message):
    deleted_count = database.delete_past_events()
    if deleted_count > 0:
        print(f"INFO: Удалено {deleted_count} прошедших мероприятий.")

    events = database.get_all_future_events()

    if not events:
        text = "😔 **Ближайших мероприятий пока нет.** Загляните позже!"
    else:
        text = "🗓️ **Ближайшие мероприятия**\n\n"

        events_by_date = {}
        for title, description, date, time, location, link in events:
            if date not in events_by_date:
                events_by_date[date] = []
            events_by_date[date].append((title, description, time, location, link))

        for date, daily_events in events_by_date.items():
            text += f"**📅 {date}**\n"
            for i, (title, description, time, location, link) in enumerate(daily_events, 1):
                text += (
                    f"**{i}. {title} ({time})**\n"
                    f"_Описание:_ {description}\n"
                    f"_Место:_ {location}\n"
                    f"[🔗 Подробнее/Регистрация]({link})\n"
                )
            text += "\n"

    await message.reply(
        text,
        reply_markup=get_main_keyboard(is_dev=message.from_user.id == DEVELOPER_ID),
        disable_web_page_preview=True
    )


# --- 6. Обработка Кодов (Вход/Выход разработчика и активация материалов) ---

@dp.message(F.text == MAIN_BUTTONS[2])  # 🔑 Коды
async def handle_codes_menu(message: types.Message, state: FSMContext):
    """Просит ввести код или предлагает выйти, если уже разработчик."""
    if message.from_user.id == DEVELOPER_ID:
        await message.reply(
            "🔑 Вы сейчас в режиме разработчика.\n"
            "Чтобы выйти из него, введите код разработчика еще раз, или используйте кнопку '🚪 Выйти'.",
            reply_markup=get_main_keyboard(is_dev=True)
        )

    await state.set_state(Codes.waiting_for_code)
    await message.reply(
        "Введите код доступа (например, код мероприятия или код разработчика):",
        reply_markup=cancel_keyboard
    )


@dp.message(Codes.waiting_for_code)
async def process_code_input(message: types.Message, state: FSMContext):
    """Обрабатывает введенный код, проверяя его как код материала или код разработчика."""
    global DEVELOPER_ID
    user_id = message.from_user.id
    code = message.text.strip()

    await state.clear()
    is_developer_now = user_id == DEVELOPER_ID

    # 1. Проверка: Код материала
    material_code_info = database.get_code_info(code)
    if material_code_info:
        reply_text = (
            f"🎉 **Код '{code}' активирован!**\n\n"
            f"**Материал:** {material_code_info['description']}\n"
            f"[🔗 Перейти к материалу]({material_code_info['link']})"
        )
        reply_kb = get_main_keyboard(is_dev=is_developer_now)
        await message.reply(reply_text, reply_markup=reply_kb, disable_web_page_preview=True)
        return

    # 2. Проверка: Код разработчика
    if code == DEVELOPER_CODE:
        if user_id == DEVELOPER_ID:
            # Деактивация режима
            DEVELOPER_ID = 0
            reply_text = "🚪 **Режим разработчика деактивирован!**"
            reply_kb = get_main_keyboard(is_dev=False)
        else:
            # Активация режима
            DEVELOPER_ID = user_id
            reply_text = "🔑 **Доступ разработчика активирован!** Дополнительные кнопки добавлены в меню."
            reply_kb = get_main_keyboard(is_dev=True)
    else:
        # Неправильный код
        reply_text = f"Код '{code}' недействителен или не найден."
        reply_kb = get_main_keyboard(is_dev=is_developer_now)

    await message.reply(reply_text, reply_markup=reply_kb)


@dp.message(F.text == DEV_MAIN_BUTTONS[3], lambda message: is_developer(message))  # 🚪 Выйти
async def exit_developer_mode(message: types.Message, state: FSMContext):
    """Выход из режима разработчика по кнопке."""
    global DEVELOPER_ID
    await state.clear()
    DEVELOPER_ID = 0
    await message.reply(
        "Вы вышли из режима разработчика.",
        reply_markup=get_main_keyboard(is_dev=False)
    )


# --- 6.1. МЕНЮ РАЗРАБОТЧИКА ---

@dp.message(F.text == DEV_MAIN_BUTTONS[0], lambda message: is_developer(message))  # ⚙️ Управление рекомендациями
async def manage_recommendations_menu(message: types.Message):
    await message.reply(
        "**⚙️ Управление рекомендациями**\nВыберите действие:",
        reply_markup=rec_management_kb
    )


@dp.message(F.text == DEV_MAIN_BUTTONS[1], lambda message: is_developer(message))  # ⚙️ Управление мероприятиями
async def manage_events_menu(message: types.Message):
    await message.reply(
        "**⚙️ Управление мероприятиями**\nВыберите действие:",
        reply_markup=event_management_kb
    )


@dp.message(F.text == DEV_MAIN_BUTTONS[2], lambda message: is_developer(message))  # ⚙️ Управление кодами
async def manage_codes_menu(message: types.Message):
    """Выводит меню управления кодами: создать или удалить."""
    await message.reply(
        "**⚙️ Управление кодами материалов**\nВыберите действие:",
        reply_markup=codes_management_kb
    )


@dp.message(F.text == "⬅️ Назад в меню разработчика", lambda message: is_developer(message))
async def back_to_dev_menu(message: types.Message, state: FSMContext):
    """Возврат из любого подменю в основное меню разработчика."""
    await state.clear()
    await message.reply(
        "Возврат в меню разработчика.",
        reply_markup=get_main_keyboard(is_dev=True)
    )


# --- 7. FSM: Добавление рекомендации ---

@dp.message(F.text == REC_SUB_BUTTONS[0], lambda message: is_developer(message))
async def start_add_recommendation(message: types.Message, state: FSMContext):
    await state.set_state(AddRecommendation.waiting_for_title)
    await message.reply(
        "**ШАГ 1/4: Введите название рекомендации.**",
        reply_markup=cancel_keyboard
    )


@dp.message(AddRecommendation.waiting_for_title)
async def process_recommendation_title(message: types.Message, state: FSMContext):
    await state.update_data(title=message.text)
    await state.set_state(AddRecommendation.waiting_for_description)
    await message.reply(
        "**ШАГ 2/4: Введите краткое описание.**"
    )


@dp.message(AddRecommendation.waiting_for_description)
async def process_recommendation_description(message: types.Message, state: FSMContext):
    await state.update_data(description=message.text)
    await state.set_state(AddRecommendation.waiting_for_category)

    categories = database.get_unique_categories()

    category_kb_buttons = [
        [InlineKeyboardButton(text=category, callback_data=f"select_cat_{category}")]
        for category in categories
    ]
    category_kb = InlineKeyboardMarkup(inline_keyboard=category_kb_buttons)

    text = "**ШАГ 3/4: Введите категорию.**\n\n"
    if categories:
        text += "💡 **Выберите одну из существующих категорий кнопкой или введите новую вручную.**"

    await message.reply(
        text,
        reply_markup=category_kb
    )


@dp.callback_query(lambda call: call.data.startswith('select_cat_'), AddRecommendation.waiting_for_category)
async def process_recommendation_category_callback(call: types.CallbackQuery, state: FSMContext):
    category = call.data[11:]

    await state.update_data(category=category)
    await state.set_state(AddRecommendation.waiting_for_link)

    await call.message.edit_text(
        f"✅ Выбрана категория: **{category}**\n\n"
        "**ШАГ 4/4: Введите ссылку (URL) на материал.**",
        reply_markup=None  # Убираем inline-кнопки
    )
    # Отправляем клавиатуру отмены
    await bot.send_message(chat_id=call.from_user.id, text="Продолжение...", reply_markup=cancel_keyboard)
    await call.answer()


@dp.message(AddRecommendation.waiting_for_category)
async def process_recommendation_category(message: types.Message, state: FSMContext):
    await state.update_data(category=message.text)
    await state.set_state(AddRecommendation.waiting_for_link)
    await message.reply(
        "**ШАГ 4/4: Введите ссылку (URL) на материал.**"
    )


@dp.message(AddRecommendation.waiting_for_link)
async def process_recommendation_link(message: types.Message, state: FSMContext):
    data = await state.get_data()

    try:
        database.add_recommendation(
            title=data['title'],
            description=data['description'],
            category=data['category'],
            link=message.text
        )
        success_message = f"✅ **Успешно!** Рекомендация '{data['title']}' сохранена."
    except Exception as e:
        success_message = f"❌ **Ошибка при сохранении в DB:** {e}"

    await state.clear()
    await message.reply(success_message, reply_markup=get_main_keyboard(is_dev=True))


# --- 8. FSM: Добавление мероприятия (Многострочный ввод) ---

@dp.message(F.text == EVENT_SUB_BUTTONS[0], lambda message: is_developer(message))
async def start_add_event(message: types.Message, state: FSMContext):
    # Устанавливаем одно состояние для сбора всех данных
    await state.set_state(AddEvent.waiting_for_all_data)

    prompt_text = (
        "**Введите все данные мероприятия одним сообщением, используя указанный формат.**\n"
        "*(Каждый пункт с новой строки, начиная с цифры и точки):*\n\n"
        "**1. Название:**\n"
        "**2. Дата:** (Формат: ДД.ММ.ГГГГ, например, 25.12.2025)\n"
        "**3. Время:** (Формат: ЧЧ:ММ, например, 19:30)\n"
        "**4. Место:**\n"
        "**5. Описание:**\n"
        "**6. Ссылка:** (Полный URL)\n\n"

        "Пример:\n"
        "```\n"
        "1. Вебинар по Python\n"
        "2. 10.11.2025\n"
        "3. 14:00\n"
        "4. Online (Zoom)\n"
        "5. Базовые принципы языка и первые шаги.\n"
        "6. [https://example.com/register-python](https://example.com/register-python)\n"
        "```"
    )

    await message.reply(
        prompt_text,
        reply_markup=cancel_keyboard
    )


@dp.message(AddEvent.waiting_for_all_data)
async def process_event_all_data(message: types.Message, state: FSMContext):
    raw_text = message.text
    lines = raw_text.split('\n')

    # Словарь для хранения собранных данных
    data = {}
    expected_fields = {
        '1.': 'title',
        '2.': 'date',
        '3.': 'time',
        '4.': 'location',
        '5.': 'description',
        '6.': 'link'
    }

    try:
        # Проходим по всем ожидаемым полям и ищем их в сообщении
        for line in lines:
            line = line.strip()
            for prefix, key in expected_fields.items():
                if line.lower().startswith(prefix.lower()):
                    # Извлекаем значение, убирая префикс и пробелы
                    value = line[len(prefix):].strip()
                    if value:  # Проверяем, что значение не пусто
                        data[key] = value
                    break

        # 1. Проверка наличия всех 6 полей
        if len(data) != 6:
            missing_fields = [f for f in expected_fields.values() if f not in data]
            await message.reply(
                f"❌ **Ошибка ввода!** Не удалось найти все 6 полей.\n"
                f"Пропущенные или пустые поля: {', '.join(missing_fields)}.\n"
                f"Пожалуйста, введите данные еще раз, точно следуя формату 1. Название, 2. Дата, 3. Время и т.д.",
                reply_markup=cancel_keyboard
            )
            return

        # 2. Проверка формата даты и времени
        datetime.strptime(f"{data['date']} {data['time']}", "%d.%m.%Y %H:%M")

        # 3. Сохранение в базу
        database.add_event(
            title=data['title'],
            description=data['description'],
            date=data['date'],
            time=data['time'],
            location=data['location'],
            link=data['link']
        )

        success_message = f"✅ **Успешно!** Мероприятие '{data['title']}' сохранено."

    except ValueError:
        # Ошибка, если формат даты/времени неверен
        success_message = "❌ **Ошибка!** Проверьте формат **Даты** (ДД.ММ.ГГГГ) и **Времени** (ЧЧ:ММ)."
        await state.set_state(AddEvent.waiting_for_all_data)  # Остаемся в этом состоянии
        await message.reply(success_message, reply_markup=cancel_keyboard)
        return

    except Exception as e:
        success_message = f"❌ **Ошибка при сохранении в DB:** {e}"

    await state.clear()
    await message.reply(success_message, reply_markup=get_main_keyboard(is_dev=True))


# --- 8.1. FSM: Добавление кода ---

@dp.message(F.text == CODE_SUB_BUTTONS[0], lambda message: is_developer(message))
async def start_add_code_from_menu(message: types.Message, state: FSMContext):
    await state.set_state(AddCode.waiting_for_code_value)
    await message.reply(
        "**ШАГ 1/3: Введите уникальный код, который будет активировать материал.**\n(Например: PYTHON_BASICS)",
        reply_markup=cancel_keyboard
    )


@dp.message(AddCode.waiting_for_code_value)
async def process_code_value(message: types.Message, state: FSMContext):
    code = message.text.strip()

    if code == DEVELOPER_CODE:
        await message.reply("Этот код зарезервирован для разработчика. Введите другой код.")
        return

    if database.get_code_info(code):
        await message.reply("Код уже существует. Введите уникальный код.")
        return

    await state.update_data(code_value=code)
    await state.set_state(AddCode.waiting_for_code_description)
    await message.reply(
        "**ШАГ 2/3: Введите краткое описание материала, который будет открывать этот код.**"
    )


@dp.message(AddCode.waiting_for_code_description)
async def process_code_description(message: types.Message, state: FSMContext):
    await state.update_data(description=message.text)
    await state.set_state(AddCode.waiting_for_code_link)
    await message.reply(
        "**ШАГ 3/3: Введите ссылку (URL) на материал.**"
    )


@dp.message(AddCode.waiting_for_code_link)
async def process_code_link(message: types.Message, state: FSMContext):
    data = await state.get_data()
    link = message.text

    try:
        database.add_code(
            code_value=data['code_value'],
            description=data['description'],
            link=link
        )
        success_message = f"✅ **Успешно!** Код `{data['code_value']}` сохранен и готов к использованию."
    except Exception as e:
        success_message = f"❌ **Ошибка при сохранении в DB:** {e}"

    await state.clear()
    await message.reply(success_message, reply_markup=get_main_keyboard(is_dev=True))


# --- 9. FSM: Удаление рекомендации ---

@dp.message(F.text == REC_SUB_BUTTONS[1], lambda message: is_developer(message))
async def start_delete_recommendation(message: types.Message, state: FSMContext):
    recommendations = database.get_all_recommendations_for_deletion()

    if not recommendations:
        await message.reply(
            "😔 **В базе нет рекомендаций для удаления.**",
            reply_markup=rec_management_kb
        )
        return

    await state.set_state(DeleteRecommendation.waiting_for_id)

    text = "🗑️ **Выберите ID рекомендации для удаления:**\n"
    text += "`(ID | Категория: Название)`\n\n"

    for rec_id, title, category in recommendations:
        text += f"`{rec_id}` | {category}: {title}\n"

    text += "\n**Введите ID** рекомендации, которую нужно удалить."

    await message.reply(
        text,
        reply_markup=cancel_keyboard
    )


@dp.message(DeleteRecommendation.waiting_for_id)
async def process_delete_recommendation_id(message: types.Message, state: FSMContext):
    rec_id_str = message.text.strip()

    try:
        rec_id = int(rec_id_str)
        is_deleted = database.delete_recommendation(rec_id)

        if is_deleted:
            success_message = f"✅ **Успешно!** Рекомендация с ID `{rec_id}` удалена."
        else:
            success_message = f"⚠️ **Ошибка!** Рекомендация с ID `{rec_id}` не найдена. Возможно, вы ввели неверный ID."

    except ValueError:
        success_message = f"❌ **Ошибка!** Введенное значение `{rec_id_str}` не является числовым ID."
    except Exception as e:
        success_message = f"❌ **Ошибка при удалении:** {e}"

    await state.clear()
    await message.reply(success_message, reply_markup=rec_management_kb)


# --- 10. FSM: Удаление мероприятия ---

@dp.message(F.text == EVENT_SUB_BUTTONS[1], lambda message: is_developer(message))
async def start_delete_event(message: types.Message, state: FSMContext):
    events = database.get_all_events_for_deletion()

    if not events:
        await message.reply(
            "😔 **В базе нет мероприятий для удаления.**",
            reply_markup=event_management_kb
        )
        return

    await state.set_state(DeleteEvent.waiting_for_id)

    text = "🗑️ **Выберите ID мероприятия для удаления:**\n"
    text += "`(ID | Дата | Время | Название)`\n\n"

    for event_id, title, date, time in events:
        text += f"`{event_id}` | {date} | {time} | {title}\n"

    text += "\n**Введите ID** мероприятия, которое нужно удалить."

    await message.reply(
        text,
        reply_markup=cancel_keyboard
    )


@dp.message(DeleteEvent.waiting_for_id)
async def process_delete_event_id(message: types.Message, state: FSMContext):
    event_id_str = message.text.strip()

    try:
        event_id = int(event_id_str)
        is_deleted = database.delete_event(event_id)

        if is_deleted:
            success_message = f"✅ **Успешно!** Мероприятие с ID `{event_id}` удалено."
        else:
            success_message = f"⚠️ **Ошибка!** Мероприятие с ID `{event_id}` не найдено."

    except ValueError:
        success_message = f"❌ **Ошибка!** Введенное значение `{event_id_str}` не является числовым ID."
    except Exception as e:
        success_message = f"❌ **Ошибка при удалении:** {e}"

    await state.clear()
    await message.reply(success_message, reply_markup=event_management_kb)


# --- 10.1. FSM: Изменение даты мероприятия (НОВЫЙ БЛОК) ---

@dp.message(F.text == EVENT_SUB_BUTTONS[2], lambda message: is_developer(message))  # 🔄 Изменить дату
async def start_edit_event_date(message: types.Message, state: FSMContext):
    events = database.get_all_events_for_deletion()  # Используем ту же функцию для получения списка

    if not events:
        await message.reply(
            "😔 **В базе нет мероприятий для изменения.**",
            reply_markup=event_management_kb
        )
        return

    await state.set_state(EditEventDate.waiting_for_event_id)

    text = "🔄 **Выберите ID мероприятия для изменения даты:**\n"
    text += "`(ID | Дата | Время | Название)`\n\n"

    for event_id, title, date, time in events:
        text += f"`{event_id}` | {date} | {time} | {title}\n"

    text += "\n**Введите ID** мероприятия, дату которого нужно изменить."

    await message.reply(
        text,
        reply_markup=cancel_keyboard
    )


@dp.message(EditEventDate.waiting_for_event_id)
async def process_edit_event_id(message: types.Message, state: FSMContext):
    event_id_str = message.text.strip()

    try:
        event_id = int(event_id_str)

        # Проверяем, существует ли мероприятие
        event_data = database.get_event_by_id(event_id)
        if not event_data:
            await message.reply(
                f"⚠️ **Ошибка!** Мероприятие с ID `{event_id}` не найдено. Пожалуйста, введите корректный ID.",
                reply_markup=cancel_keyboard
            )
            return

        await state.update_data(event_id=event_id, old_title=event_data[0])
        await state.set_state(EditEventDate.waiting_for_new_date)

        await message.reply(
            f"✅ Выбрано мероприятие: **{event_data[0]}**\n"
            "**Введите новую дату мероприятия.** (Формат: ДД.ММ.ГГГГ)",
            reply_markup=cancel_keyboard
        )

    except ValueError:
        await message.reply(
            f"❌ **Ошибка!** Введенное значение `{event_id_str}` не является числовым ID.",
            reply_markup=cancel_keyboard
        )


@dp.message(EditEventDate.waiting_for_new_date)
async def process_new_event_date(message: types.Message, state: FSMContext):
    new_date = message.text.strip()

    if not (new_date.count('.') == 2 and len(new_date) == 10):
        await message.reply("Неверный формат даты. Используйте ДД.ММ.ГГГГ (например, 25.12.2025).",
                            reply_markup=cancel_keyboard)
        return

    try:
        # Проверяем, что дата валидна
        datetime.strptime(new_date, "%d.%m.%Y")

        data = await state.get_data()
        event_id = data['event_id']
        old_title = data['old_title']

        # Добавляем метку "Дата изменена"
        new_title = old_title
        if "Дата изменена" not in new_title:
            new_title = f"{old_title} (Дата изменена)"

        # Обновление в базе
        database.update_event_date(event_id, new_date, new_title)

        success_message = (
            f"✅ **Успешно!** Дата мероприятия с ID `{event_id}` изменена на **{new_date}**.\n"
            f"Название мероприятия обновлено на: **{new_title}**"
        )

    except ValueError:
        success_message = "❌ **Ошибка!** Проверьте формат даты. Используйте ДД.ММ.ГГГГ."
    except Exception as e:
        success_message = f"❌ **Ошибка при обновлении в DB:** {e}"

    await state.clear()
    await message.reply(success_message, reply_markup=event_management_kb)


# --- 11. FSM: Удаление кода ---

@dp.message(F.text == CODE_SUB_BUTTONS[1], lambda message: is_developer(message))
async def start_delete_code(message: types.Message, state: FSMContext):
    codes = database.get_all_codes_for_deletion()

    if not codes:
        await message.reply(
            "😔 **В базе нет кодов для удаления.**",
            reply_markup=codes_management_kb
        )
        return

    await state.set_state(DeleteCode.waiting_for_code_id)

    text = "🗑️ **Выберите код для удаления (введите точное значение кода):**\n"
    text += "`(КОД: Описание)`\n\n"

    for code_value, description in codes:
        text += f"`{code_value}`: {description}\n"

    text += "\n**Введите точное значение кода**, который нужно удалить (например, PYTHON_BASICS)."

    await message.reply(
        text,
        reply_markup=cancel_keyboard
    )


@dp.message(DeleteCode.waiting_for_code_id)
async def process_delete_code_value(message: types.Message, state: FSMContext):
    code_value = message.text.strip()

    try:
        is_deleted = database.delete_code(code_value)

        if is_deleted:
            success_message = f"✅ **Успешно!** Код `{code_value}` удален."
        else:
            success_message = f"⚠️ **Ошибка!** Код `{code_value}` не найден."

    except Exception as e:
        success_message = f"❌ **Ошибка при удалении:** {e}"

    await state.clear()
    await message.reply(success_message, reply_markup=codes_management_kb)


# --- 12. Обработчики Рекомендаций ---

@dp.callback_query(F.data == "show_recommended")
async def show_categories(call: types.CallbackQuery):
    categories = database.get_unique_categories()

    if not categories:
        await call.message.edit_text(
            "😢 В базе пока нет ни одной рекомендации. Добавьте их через меню разработчика."
        )
        await call.answer()
        return

    category_keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=category, callback_data=f"cat_{category}")]
        for category in categories
    ])

    await call.message.edit_text(
        "Выберите категорию навыков, чтобы увидеть рекомендации:",
        reply_markup=category_keyboard
    )
    await call.answer()


@dp.callback_query(F.data.startswith('cat_'))
async def show_recommendations_list(call: types.CallbackQuery):
    category = call.data[4:]
    recommendations = database.get_recommendations_by_category(category)

    text = f"📚 **Рекомендации по категории: {category}**\n\n"

    if not recommendations:
        text += "😢 В этой категории пока нет рекомендаций."
    else:
        for i, rec in enumerate(recommendations, 1):
            title, description, link = rec
            text += (
                f"**{i}. {title}**\n"
                f"_Описание:_ {description}\n"
                f"[🔗 Ссылка на материал]({link})\n\n"
            )

    back_to_menu = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="⬅️ Назад к выбору категорий", callback_data="show_recommended")]
    ])

    await call.message.edit_text(
        text,
        reply_markup=back_to_menu,
        disable_web_page_preview=True
    )
    await call.answer()


# --- 13. Запуск Бота (Асинхронный запуск) ---

async def main():
    """Главная функция для асинхронного запуска бота."""
    database.init_db()
    print("Бот КОМПАС V2 (Aiogram 3.x) запущен!")
    await dp.start_polling(bot)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("Бот остановлен вручную.")
    except Exception as e:
        print(f"Произошла ошибка при запуске: {e}")