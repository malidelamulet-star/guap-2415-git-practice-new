import sqlite3
from datetime import datetime

# Константа для имени базы данных
DB_NAME = 'bot_database.db'


def init_db():
    """Инициализирует базу данных и создает все необходимые таблицы."""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    # 1. Таблица для рекомендаций
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS recommendations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT,
            category TEXT NOT NULL,
            link TEXT
        )
    ''')

    # 2. Таблица для мероприятий
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT,
            date TEXT NOT NULL,
            time TEXT,
            location TEXT,
            link TEXT
        )
    ''')

    # 3. Таблица для кодов
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS codes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            code_value TEXT UNIQUE NOT NULL,
            description TEXT,
            link TEXT
        )
    ''')

    conn.commit()
    conn.close()


# --- ФУНКЦИИ УПРАВЛЕНИЯ РЕКОМЕНДАЦИЯМИ ---

def add_recommendation(title, description, category, link):
    """Добавляет новую рекомендацию."""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO recommendations (title, description, category, link) VALUES (?, ?, ?, ?)",
        (title, description, category, link)
    )
    conn.commit()
    conn.close()


def get_unique_categories():
    """Возвращает список уникальных категорий."""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT DISTINCT category FROM recommendations ORDER BY category")
    categories = [row[0] for row in cursor.fetchall()]
    conn.close()
    return categories


def get_recommendations_by_category(category):
    """Возвращает рекомендации по выбранной категории."""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute(
        "SELECT title, description, link FROM recommendations WHERE category = ?",
        (category,)
    )
    recommendations = cursor.fetchall()
    conn.close()
    return recommendations


def get_all_recommendations_for_deletion():
    """Возвращает ID, название и категорию для меню удаления."""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT id, title, category FROM recommendations ORDER BY category, id")
    recommendations = cursor.fetchall()
    conn.close()
    return recommendations


def delete_recommendation(rec_id):
    """Удаляет рекомендацию по ID."""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM recommendations WHERE id=?", (rec_id,))
    deleted_rows = cursor.rowcount
    conn.commit()
    conn.close()
    return deleted_rows > 0


# --- ФУНКЦИИ УПРАВЛЕНИЯ МЕРОПРИЯТИЯМИ ---

def add_event(title, description, date, time, location, link):
    """Добавляет новое мероприятие."""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO events (title, description, date, time, location, link) VALUES (?, ?, ?, ?, ?, ?)",
        (title, description, date, time, location, link)
    )
    conn.commit()
    conn.close()


def get_all_future_events():
    """Возвращает все будущие мероприятия, отсортированные по дате и времени."""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    # Сортировка по дате (в формате ДД.ММ.ГГГГ) и времени
    cursor.execute("""
        SELECT title, description, date, time, location, link 
        FROM events 
        ORDER BY 
            SUBSTR(date, 7, 4) || SUBSTR(date, 4, 2) || SUBSTR(date, 1, 2), 
            time
    """)
    events = cursor.fetchall()
    conn.close()
    return events


def delete_past_events():
    """Удаляет мероприятия, дата которых уже прошла."""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    # Получаем текущую дату в формате ГГГГММДД для сравнения
    today_str = datetime.now().strftime("%Y%m%d")

    # Удаляем записи, где дата (ГГГГММДД) меньше сегодняшней
    cursor.execute("""
        DELETE FROM events 
        WHERE 
            SUBSTR(date, 7, 4) || SUBSTR(date, 4, 2) || SUBSTR(date, 1, 2) < ?
    """, (today_str,))

    deleted_rows = cursor.rowcount
    conn.commit()
    conn.close()
    return deleted_rows


def get_all_events_for_deletion():
    """Возвращает ID, название, дату и время для меню удаления/изменения."""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id, title, date, time 
        FROM events 
        ORDER BY 
            SUBSTR(date, 7, 4) || SUBSTR(date, 4, 2) || SUBSTR(date, 1, 2), 
            time
    """)
    events = cursor.fetchall()
    conn.close()
    return events


def delete_event(event_id):
    """Удаляет мероприятие по ID."""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM events WHERE id=?", (event_id,))
    deleted_rows = cursor.rowcount
    conn.commit()
    conn.close()
    return deleted_rows > 0


# НОВЫЕ ФУНКЦИИ ДЛЯ ИЗМЕНЕНИЯ ДАТЫ МЕРОПРИЯТИЙ
def get_event_by_id(event_id):
    """Получает название мероприятия по ID для проверки и обновления."""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    # Выбираем только название (title)
    cursor.execute("SELECT title FROM events WHERE id=?", (event_id,))
    result = cursor.fetchone()
    conn.close()
    return result


def update_event_date(event_id, new_date, new_title):
    """Обновляет дату и название мероприятия, добавляя метку об изменении даты."""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    # Обновляем поля date и title
    cursor.execute(
        "UPDATE events SET date = ?, title = ? WHERE id = ?",
        (new_date, new_title, event_id)
    )

    conn.commit()
    conn.close()


# --- ФУНКЦИИ УПРАВЛЕНИЯ КОДАМИ ---

def add_code(code_value, description, link):
    """Добавляет новый код для доступа к материалу."""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO codes (code_value, description, link) VALUES (?, ?, ?)",
        (code_value, description, link)
    )
    conn.commit()
    conn.close()


def get_code_info(code_value):
    """Получает описание и ссылку по коду."""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT description, link FROM codes WHERE code_value=?", (code_value,))
    result = cursor.fetchone()
    conn.close()
    if result:
        return {'description': result[0], 'link': result[1]}
    return None


def get_all_codes_for_deletion():
    """Возвращает все коды и их описания для меню удаления."""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT code_value, description FROM codes ORDER BY code_value")
    codes = cursor.fetchall()
    conn.close()
    return codes


def delete_code(code_value):
    """Удаляет код по его значению."""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM codes WHERE code_value=?", (code_value,))
    deleted_rows = cursor.rowcount
    conn.commit()
    conn.close()
    return deleted_rows > 0