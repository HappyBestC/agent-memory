import os
import pymysql
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

class MemoryV2:
    def __init__(self):
        self.host = os.getenv("MYSQL_HOST")
        self.port = int(os.getenv("MYSQL_PORT"))
        self.user = os.getenv("MYSQL_USER")
        self.password = os.getenv("MYSQL_PASSWORD")
        self.database = os.getenv("MYSQL_DATABASE")

        self.init_db()

    def _now(self) -> str:
        """
        生成当前时间字符串，给数据库里的 created_at、updated_at 字段用
        """
        return datetime.now().isoformat(timespec="seconds")

    def _connect(self):
        """
        连接数据库
        :return:
        """
        return pymysql.connect(
            host=self.host,
            port=self.port,
            user=self.user,
            password=self.password,
            database=self.database,
            charset="utf8mb4",
            autocommit=False
        )

    def init_db(self):
        conn = self._connect()
        cursor = conn.cursor()

        """
        创建三张表：
        session
        message
        long_term_memories
        """
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS sessions (
            id BIGINT PRIMARY KEY AUTO_INCREMENT,
            title VARCHAR(255),
            created_at DATETIME NOT NULL,
            updated_at DATETIME NOT NULL
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """)

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS messages (
            id BIGINT PRIMARY KEY AUTO_INCREMENT,
            session_id BIGINT NOT NULL,
            role VARCHAR(50) NOT NULL,
            content TEXT NOT NULL,
            created_at DATETIME NOT NULL,
            CONSTRAINT fk_messages_session
                FOREIGN KEY (session_id) REFERENCES sessions(id)
                ON DELETE CASCADE
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """)

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS long_term_memories (
            id BIGINT PRIMARY KEY AUTO_INCREMENT,
            memory_type VARCHAR(100) NOT NULL,
            memory_key VARCHAR(255) NOT NULL,
            memory_value TEXT NOT NULL,
            source_message_id BIGINT NULL,
            created_at DATETIME NOT NULL,
            updated_at DATETIME NOT NULL,
            UNIQUE KEY uk_memory_type_key (memory_type, memory_key),
            CONSTRAINT fk_long_memory_source_message
                FOREIGN KEY (source_message_id) REFERENCES messages(id)
                ON DELETE SET NULL
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """)

        conn.commit()
        cursor.close()
        conn.close()

    def create_session(self,title:str = "新会话") -> int:
        """
        创建新会话，标题默认为新会话

        :param title:
        :return:
        """
        conn = self._connect()
        cursor = conn.cursor()

        now = self._now()

        cursor.execute(
            """
            INSERT INTO sessions (title, created_at, updated_at)
            VALUES (%s, %s, %s)
            """,
            (title, now, now)
        )
        session_id = cursor.lastrowid

        conn.commit()
        cursor.close()
        conn.close()

        return session_id

    def add_message(self, session_id: int, role: str, content: str) -> int:
        allowed_roles = {"user", "assistant", "system", "tool"}

        if role not in allowed_roles:
            raise ValueError(f"Invalid role: {role}")

        conn = self._connect()
        cursor = conn.cursor()

        now = self._now()

        cursor.execute(
            """
            INSERT INTO messages (session_id, role, content, created_at)
            VALUES (%s, %s, %s, %s)
            """,
            (session_id, role, content, now)
        )

        message_id = cursor.lastrowid

        cursor.execute(
            """
            UPDATE sessions
            SET updated_at = %s
            WHERE id = %s
            """,
            (now, session_id)
        )

        conn.commit()
        cursor.close()
        conn.close()

        return message_id

    def get_recent_messages(self, session_id: int, limit: int = 6):
        conn = self._connect()
        cursor = conn.cursor()

        cursor.execute(
            """
            SELECT id, role, content, created_at
            FROM messages
            WHERE session_id = %s
            ORDER BY id DESC
            LIMIT %s
            """,
            (session_id, limit)
        )

        rows = cursor.fetchall()

        cursor.close()
        conn.close()

        return list(reversed(rows))

    def upsert_long_term_memory(
        self,
        memory_type: str,
        memory_key: str,
        memory_value: str,
        source_message_id: int | None = None
    ):
        conn = self._connect()
        cursor = conn.cursor()

        now = self._now()

        cursor.execute(
            """
            INSERT INTO long_term_memories (
                memory_type,
                memory_key,
                memory_value,
                source_message_id,
                created_at,
                updated_at
            )
            VALUES (%s, %s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
                memory_value = VALUES(memory_value),
                source_message_id = VALUES(source_message_id),
                updated_at = VALUES(updated_at)
            """,
            (
                memory_type,
                memory_key,
                memory_value,
                source_message_id,
                now,
                now
            )
        )

        conn.commit()
        cursor.close()
        conn.close()

    def get_long_term_memories(self):
        conn = self._connect()
        cursor = conn.cursor()

        cursor.execute(
            """
            SELECT memory_type, memory_key, memory_value, updated_at
            FROM long_term_memories
            ORDER BY updated_at DESC
            """
        )

        rows = cursor.fetchall()

        cursor.close()
        conn.close()

        return rows

    def get_recent_messages_context(self, session_id: int, limit: int = 10) -> str:
        rows = self.get_recent_messages(session_id, limit)

        if not rows:
            return "暂无最近对话。"

        lines = []

        for message_id, role, content, created_at in rows:
            lines.append(f"{role}: {content}")

        return "\n".join(lines)

    def get_long_term_memory_context(self) -> str:
        rows = self.get_long_term_memories()

        if not rows:
            return "暂无长期记忆。"

        lines = []

        for memory_type, memory_key, memory_value, updated_at in rows:
            lines.append(f"- [{memory_type}] {memory_key}: {memory_value}")

        return "\n".join(lines)

    def get_context_for_llm(self, session_id: int, limit: int = 10) -> str:
        long_term_memory = self.get_long_term_memory_context()
        recent_messages = self.get_recent_messages_context(session_id, limit)

        return f"""
【长期记忆】
{long_term_memory}

【最近对话】
{recent_messages}
""".strip()