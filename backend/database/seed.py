from database import get_connection, init_db
from werkzeug.security import generate_password_hash


def seed_db():
    connection = get_connection()

    try:
        # Seed users
        users = [
            ("user1", "user1@example.com", "User1Test123!", "user"),
            ("user2", "user2@example.com", "User2Test123!", "vip_user"),
            ("admin", "admin@example.com", "AdminTest123!", "admin")
        ]

        for username, email, password, role in users:
            connection.execute("""
                INSERT INTO users
                    (username, email, password_hash, role)
                VALUES (?, ?, ?, ?)
            """, (
                username,
                email,
                generate_password_hash(password),
                role
            ))

        # Seed notes
        notes = [
            ("user1", "Personal note", "My personal information"),
            ("user1", "Shopping list", "Milk, bread, eggs"),
            ("user2", "Private note", "Confidential information"),
            ("admin", "Admin note", "Administration tasks")
        ]

        for username, title, content in notes:
            user = connection.execute(
                "SELECT id FROM users WHERE username = ?",
                (username,)
            ).fetchone()

            connection.execute("""
                INSERT INTO notes (user_id, title, content)
                SELECT ?, ?, ?
                WHERE NOT EXISTS (
                    SELECT 1 FROM notes
                    WHERE user_id = ? AND title = ?
                )
            """, (user["id"], title, content, user["id"], title))

        connection.commit()
        print("Database successfully seeded!")

    finally:
        connection.close()


if __name__ == "__main__":
    init_db()
    seed_db()