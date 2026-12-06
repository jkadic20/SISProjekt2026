import os
import secrets

from dotenv import load_dotenv
from flask import Flask, jsonify, request, Blueprint, g
from werkzeug.security import check_password_hash

from database.database import init_db, get_db, close_db
from auth import create_token, login_required, admin_required

load_dotenv()
app = Flask(__name__)
app.config["JWT_SECRET"] = os.getenv("JWT_SECRET") or secrets.token_hex(32)
app.config["MAX_CONTENT_LENGTH"] = 64 * 1024  # Najviše 64 KB po zahtjevu.
# Automaski poziv close_db() nakon svakog HTTP zahtjeva.
app.teardown_appcontext(close_db)
api = Blueprint("api", __name__, url_prefix="/api")


@app.route("/", methods=["GET"])
def health_check():
    return jsonify({"message": "SISProjekt pokrenut"}), 200


@api.route("/login", methods=["POST"])
def login():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "Potreban je JSON objekt."}), 400

    username = data.get("username")
    password = data.get("password")
    if not isinstance(username, str) or not isinstance(password, str):
        return jsonify({"error": "Unesi korisničko ime i lozinku."}), 400

    user = get_db().execute(
        "SELECT * FROM users WHERE username = ?", (username,)
    ).fetchone()
    if user is None or not check_password_hash(user["password_hash"], password):
        return jsonify({"error": "Pogrešno korisničko ime ili lozinka."}), 401

    return jsonify({
        "token": create_token(user["id"]),
        "user": {"id": user["id"], "username": user["username"], "role": user["role"]}
    }), 200


# Pomoćne funkcije za bilješke.
def find_note(note_id):
    # Korisnik smije pristupiti samo svojim bilješkama.
    return get_db().execute(
        "SELECT * FROM notes WHERE id = ? AND user_id = ?",
        (note_id, g.user["id"])
    ).fetchone()


def valid_note(data, partial=False):
    if not isinstance(data, dict) or not data:
        return False
    if set(data) - {"title", "content"}:
        return False
    if not partial and ("title" not in data or "content" not in data):
        return False
    if "title" in data:
        if not isinstance(data["title"], str) or not data["title"].strip():
            return False
    if "content" in data and not isinstance(data["content"], str):
        return False
    return True


@api.route("/notes", methods=["GET"])
@login_required
def get_notes():
    notes = get_db().execute(
        "SELECT * FROM notes WHERE user_id = ? ORDER BY id", (g.user["id"],)
    ).fetchall()
    return jsonify([dict(note) for note in notes]), 200


@api.route("/notes/<int:note_id>", methods=["GET"])
@login_required
def get_note(note_id):
    note = find_note(note_id)
    if note is None:
        return jsonify({"error": "Bilješka nije pronađena."}), 404
    return jsonify(dict(note)), 200


@api.route("/notes", methods=["POST"])
@login_required
def create_note():
    data = request.get_json(silent=True)
    if not valid_note(data):
        return jsonify({"error": "Potreban je ispravan naslov i sadržaj."}), 400

    connection = get_db()
    cursor = connection.execute(
        "INSERT INTO notes (user_id, title, content) VALUES (?, ?, ?)",
        (g.user["id"], data["title"], data["content"])
    )
    connection.commit()
    return jsonify(dict(find_note(cursor.lastrowid))), 201


@api.route("/notes/<int:note_id>", methods=["PUT"])
@login_required
def update_note(note_id):
    data = request.get_json(silent=True)
    if not valid_note(data):
        return jsonify({"error": "PUT zahtijeva naslov i sadržaj."}), 400
    if find_note(note_id) is None:
        return jsonify({"error": "Bilješka nije pronađena."}), 404

    connection = get_db()
    connection.execute(
        """UPDATE notes SET title = ?, content = ?, updated_at = CURRENT_TIMESTAMP
           WHERE id = ? AND user_id = ?""",
        (data["title"], data["content"], note_id, g.user["id"])
    )
    connection.commit()
    note = find_note(note_id)
    if note is None:
        return jsonify({"error": "Bilješka nije pronađena."}), 404
    return jsonify(dict(note)), 200


@api.route("/notes/<int:note_id>", methods=["PATCH"])
@login_required
def patch_note(note_id):
    data = request.get_json(silent=True)
    if not valid_note(data, partial=True):
        return jsonify({"error": "PATCH zahtijeva naslov i/ili sadržaj."}), 400
    if find_note(note_id) is None:
        return jsonify({"error": "Bilješka nije pronađena."}), 404

    # NULL znači da polje nije poslano: COALESCE zadržava postojeću vrijednost.
    connection = get_db()
    connection.execute(
        """UPDATE notes SET title = COALESCE(?, title),
           content = COALESCE(?, content), updated_at = CURRENT_TIMESTAMP
           WHERE id = ? AND user_id = ?""",
        (data.get("title"), data.get("content"), note_id, g.user["id"])
    )
    connection.commit()
    note = find_note(note_id)
    if note is None:
        return jsonify({"error": "Bilješka nije pronađena."}), 404
    return jsonify(dict(note)), 200


@api.route("/notes/<int:note_id>", methods=["DELETE"])
@login_required
def delete_note(note_id):
    connection = get_db()
    cursor = connection.execute(
        "DELETE FROM notes WHERE id = ? AND user_id = ?", (note_id, g.user["id"])
    )
    connection.commit()
    if cursor.rowcount == 0:
        return jsonify({"error": "Bilješka nije pronađena."}), 404
    return jsonify({"message": "Bilješka je obrisana."}), 200


@api.route("/admin/users", methods=["GET"])
@admin_required
def get_users():
    # Hash lozinke se ne šalje klijentu.
    users = get_db().execute(
        "SELECT id, username, email, role, created_at FROM users ORDER BY id"
    ).fetchall()
    return jsonify([dict(user) for user in users]), 200


@api.route("/admin/users/<int:user_id>", methods=["GET"])
@admin_required
def get_user(user_id):
    user = get_db().execute(
        "SELECT id, username, email, role, created_at FROM users WHERE id = ?",
        (user_id,)
    ).fetchone()
    if user is None:
        return jsonify({"error": "Korisnik nije pronađen."}), 404
    return jsonify(dict(user)), 200


@api.route("/admin/users/<int:user_id>", methods=["DELETE"])
@admin_required
def delete_user(user_id):
    if user_id == g.user["id"]:
        return jsonify({"error": "Ne možeš obrisati vlastiti račun."}), 400

    connection = get_db()
    cursor = connection.execute("DELETE FROM users WHERE id = ?", (user_id,))
    connection.commit()
    if cursor.rowcount == 0:
        return jsonify({"error": "Korisnik nije pronađen."}), 404
    return jsonify({"message": "Korisnik i njegove bilješke su obrisani."}), 200


app.register_blueprint(api)

if __name__ == "__main__":
    init_db()
    app.run(os.getenv("FLASK_HOST", "127.0.0.1"), port=5000)
