# database.py
import sqlite3
from datetime import datetime, timedelta
from typing import Optional


class Database:
    def __init__(self, db_path: str = "chinese_bot.db"):
        self.db_path = db_path
        self.init_db()

    def get_connection(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def init_db(self):
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                first_name TEXT,
                hsk_level INTEGER DEFAULT 1,
                daily_goal INTEGER DEFAULT 5,
                reminder_hour INTEGER DEFAULT 9,
                reminder_minute INTEGER DEFAULT 0,
                reminder_enabled INTEGER DEFAULT 0,
                timezone_offset INTEGER DEFAULT 3,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_active TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS word_progress (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                word TEXT,
                pinyin TEXT,
                translation TEXT,
                hsk_level INTEGER,
                times_shown INTEGER DEFAULT 0,
                times_correct INTEGER DEFAULT 0,
                times_wrong INTEGER DEFAULT 0,
                mastery_level INTEGER DEFAULT 0,
                last_reviewed TIMESTAMP,
                next_review TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(user_id),
                UNIQUE(user_id, word)
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS daily_stats (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                date TEXT,
                words_learned INTEGER DEFAULT 0,
                cards_reviewed INTEGER DEFAULT 0,
                quiz_correct INTEGER DEFAULT 0,
                quiz_total INTEGER DEFAULT 0,
                study_time_minutes INTEGER DEFAULT 0,
                streak_days INTEGER DEFAULT 0,
                FOREIGN KEY (user_id) REFERENCES users(user_id),
                UNIQUE(user_id, date)
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS daily_words (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                word TEXT,
                date TEXT,
                FOREIGN KEY (user_id) REFERENCES users(user_id)
            )
        """)

        conn.commit()
        conn.close()

    # ==================== ПОЛЬЗОВАТЕЛИ ====================

    def add_user(self, user_id: int, username: str = None, first_name: str = None):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT OR IGNORE INTO users (user_id, username, first_name)
            VALUES (?, ?, ?)
        """, (user_id, username, first_name))
        conn.commit()
        conn.close()

    def get_user(self, user_id: int) -> Optional[dict]:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
        row = cursor.fetchone()
        conn.close()
        if row:
            return dict(row)
        return None

    def update_user_level(self, user_id: int, level: int):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE users SET hsk_level = ? WHERE user_id = ?",
            (level, user_id)
        )
        conn.commit()
        conn.close()

    def update_reminder(self, user_id: int, hour: int, minute: int, enabled: bool):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE users 
            SET reminder_hour = ?, reminder_minute = ?, reminder_enabled = ?
            WHERE user_id = ?
        """, (hour, minute, int(enabled), user_id))
        conn.commit()
        conn.close()

    def get_users_with_reminders(self) -> list:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE reminder_enabled = 1")
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]

    def update_last_active(self, user_id: int):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE users SET last_active = ? WHERE user_id = ?",
            (datetime.now().isoformat(), user_id)
        )
        conn.commit()
        conn.close()

    # ==================== ПРОГРЕСС ПО СЛОВАМ ====================

    def add_word_progress(self, user_id: int, word: str, pinyin: str,
                          translation: str, hsk_level: int):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT OR IGNORE INTO word_progress 
            (user_id, word, pinyin, translation, hsk_level, next_review)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (user_id, word, pinyin, translation, hsk_level,
              datetime.now().isoformat()))
        conn.commit()
        conn.close()

    def update_word_result(self, user_id: int, word: str, correct: bool):
        conn = self.get_connection()
        cursor = conn.cursor()

        if correct:
            cursor.execute("""
                UPDATE word_progress 
                SET times_shown = times_shown + 1,
                    times_correct = times_correct + 1,
                    mastery_level = MIN(mastery_level + 1, 5),
                    last_reviewed = ?,
                    next_review = ?
                WHERE user_id = ? AND word = ?
            """, (
                datetime.now().isoformat(),
                self._calculate_next_review(user_id, word),
                user_id, word
            ))
        else:
            cursor.execute("""
                UPDATE word_progress 
                SET times_shown = times_shown + 1,
                    times_wrong = times_wrong + 1,
                    mastery_level = MAX(mastery_level - 1, 0),
                    last_reviewed = ?,
                    next_review = ?
                WHERE user_id = ? AND word = ?
            """, (
                datetime.now().isoformat(),
                datetime.now().isoformat(),
                user_id, word
            ))

        conn.commit()
        conn.close()

    def _calculate_next_review(self, user_id: int, word: str) -> str:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT mastery_level FROM word_progress WHERE user_id = ? AND word = ?",
            (user_id, word)
        )
        row = cursor.fetchone()
        conn.close()

        if not row:
            return datetime.now().isoformat()

        mastery = row['mastery_level']
        intervals = {0: 4, 1: 24, 2: 72, 3: 168, 4: 336, 5: 720}
        hours = intervals.get(mastery, 720)

        next_time = datetime.now() + timedelta(hours=hours)
        return next_time.isoformat()

    def get_words_for_review(self, user_id: int, limit: int = 10) -> list:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT * FROM word_progress 
            WHERE user_id = ? AND next_review <= ?
            ORDER BY mastery_level ASC, next_review ASC
            LIMIT ?
        """, (user_id, datetime.now().isoformat(), limit))
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]

    def get_learned_words(self, user_id: int) -> list:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT * FROM word_progress 
            WHERE user_id = ?
            ORDER BY mastery_level DESC
        """, (user_id,))
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]

    def get_learned_words_count(self, user_id: int) -> int:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT COUNT(*) as cnt FROM word_progress WHERE user_id = ?",
            (user_id,)
        )
        row = cursor.fetchone()
        conn.close()
        return row['cnt'] if row else 0

    def get_mastered_words_count(self, user_id: int) -> int:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT COUNT(*) as cnt FROM word_progress 
            WHERE user_id = ? AND mastery_level >= 3
        """, (user_id,))
        row = cursor.fetchone()
        conn.close()
        return row['cnt'] if row else 0

    def is_word_learned(self, user_id: int, word: str) -> bool:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT 1 FROM word_progress WHERE user_id = ? AND word = ?",
            (user_id, word)
        )
        row = cursor.fetchone()
        conn.close()
        return row is not None

    # ==================== ЕЖЕДНЕВНАЯ СТАТИСТИКА ====================

    def get_today_stats(self, user_id: int) -> dict:
        today = datetime.now().strftime("%Y-%m-%d")
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT * FROM daily_stats 
            WHERE user_id = ? AND date = ?
        """, (user_id, today))
        row = cursor.fetchone()
        conn.close()

        if row:
            return dict(row)
        return {
            'words_learned': 0,
            'cards_reviewed': 0,
            'quiz_correct': 0,
            'quiz_total': 0,
            'streak_days': 0
        }

    def update_daily_stats(self, user_id: int, words_learned: int = 0,
                           cards_reviewed: int = 0, quiz_correct: int = 0,
                           quiz_total: int = 0):
        today = datetime.now().strftime("%Y-%m-%d")
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT * FROM daily_stats WHERE user_id = ? AND date = ?
        """, (user_id, today))
        existing = cursor.fetchone()

        streak = self._calculate_streak(user_id)

        if existing:
            cursor.execute("""
                UPDATE daily_stats SET
                    words_learned = words_learned + ?,
                    cards_reviewed = cards_reviewed + ?,
                    quiz_correct = quiz_correct + ?,
                    quiz_total = quiz_total + ?,
                    streak_days = ?
                WHERE user_id = ? AND date = ?
            """, (words_learned, cards_reviewed, quiz_correct,
                  quiz_total, streak, user_id, today))
        else:
            cursor.execute("""
                INSERT INTO daily_stats 
                (user_id, date, words_learned, cards_reviewed, 
                 quiz_correct, quiz_total, streak_days)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (user_id, today, words_learned, cards_reviewed,
                  quiz_correct, quiz_total, streak))

        conn.commit()
        conn.close()

    def _calculate_streak(self, user_id: int) -> int:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT date FROM daily_stats 
            WHERE user_id = ? 
            ORDER BY date DESC
        """, (user_id,))
        rows = cursor.fetchall()
        conn.close()

        if not rows:
            return 1

        streak = 1
        dates = [datetime.strptime(row['date'], "%Y-%m-%d") for row in rows]

        for i in range(len(dates) - 1):
            diff = (dates[i] - dates[i + 1]).days
            if diff == 1:
                streak += 1
            else:
                break

        return streak

    def get_weekly_stats(self, user_id: int) -> list:
        week_ago = (datetime.now() - timedelta(days=7)).strftime("%Y-%m-%d")
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT * FROM daily_stats 
            WHERE user_id = ? AND date >= ?
            ORDER BY date ASC
        """, (user_id, week_ago))
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]

    def get_total_stats(self, user_id: int) -> dict:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT 
                COALESCE(SUM(words_learned), 0) as total_words,
                COALESCE(SUM(cards_reviewed), 0) as total_cards,
                COALESCE(SUM(quiz_correct), 0) as total_correct,
                COALESCE(SUM(quiz_total), 0) as total_quizzes,
                COUNT(DISTINCT date) as total_days
            FROM daily_stats WHERE user_id = ?
        """, (user_id,))
        row = cursor.fetchone()
        conn.close()
        return dict(row) if row else {}

    # ==================== ЕЖЕДНЕВНЫЕ СЛОВА ====================

    def add_daily_word(self, user_id: int, word: str):
        today = datetime.now().strftime("%Y-%m-%d")
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO daily_words (user_id, word, date)
            VALUES (?, ?, ?)
        """, (user_id, word, today))
        conn.commit()
        conn.close()

    def get_today_daily_words(self, user_id: int) -> list:
        today = datetime.now().strftime("%Y-%m-%d")
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT word FROM daily_words 
            WHERE user_id = ? AND date = ?
        """, (user_id, today))
        rows = cursor.fetchall()
        conn.close()
        return [row['word'] for row in rows]