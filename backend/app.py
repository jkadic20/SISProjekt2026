import os
import secrets
from time import time

from dotenv import load_dotenv
from flask import Flask, jsonify, request, Blueprint, g
from werkzeug.security import check_password_hash

from database.database import init_db, get_db, close_db, insert_note_with_quota
from auth import create_token, login_required, admin_required
from rate_limit import LoginRateLimiter

load_dotenv()
app = Flask(__name__)
app.config["JWT_SECRET"] = os.getenv("JWT_SECRET") or secrets.token_hex(32)
app.config["MAX_CONTENT_LENGTH"] = 64 * 1024  # Najviše 64 KiB po zahtjevu.
app.config["MAX_NOTES_PER_USER"] = 100
# Automaski poziv close_db() nakon svakog HTTP zahtjeva.
app.teardown_appcontext(close_db)
api = Blueprint("api", __name__, url_prefix="/api")
login_limiter = LoginRateLimiter()


@app.before_request
def check_request_size():
    if (request.content_length is not None
            and request.content_length > app.config["MAX_CONTENT_LENGTH"]):
        return request_too_large(None)


@app.errorhandler(413)
def request_too_large(error):
    return jsonify({"error": "Zahtjev prelazi dopuštenu veličinu od 64 KiB."}), 413


@app.after_request
def add_security_headers(response):
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Cache-Control"] = "no-store"
    return response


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

    reservation, retry_after = login_limiter.reserve(username, request.remote_addr or "unknown")
    if reservation is None:
        return jsonify({"error": "Previše pokušaja prijave. Pokušaj kasnije."}), 429, {
            "Retry-After": str(retry_after)
        }

    success = None
    try:
        user = get_db().execute(
            "SELECT * FROM users WHERE username = ?", (username,)
        ).fetchone()
        success = user is not None and check_password_hash(user["password_hash"], password)
    finally:
        login_limiter.finish(reservation, success)

    if not success:
        return jsonify({"error": "Pogrešno korisničko ime ili lozinka."}), 401

    return jsonify({
        "token": create_token(user["id"]),
        "user": {"id": user["id"], "username": user["username"], "role": user["role"]}
    }), 200


@api.route("/logout", methods=["POST"])
@login_required
def logout():
    connection = get_db()
    connection.execute("DELETE FROM revoked_tokens WHERE expires_at <= ?", (int(time()),))
    connection.execute(
        "INSERT OR IGNORE INTO revoked_tokens (jti, expires_at) VALUES (?, ?)",
        (g.token_jti, g.token_exp)
    )
    connection.commit()
    return jsonify({"message": "Odjava je uspješna."}), 200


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
    # Provjera i upis su jedna SQLite naredba: konkurentni zahtjevi
    # ne mogu oba zauzeti posljednje slobodno mjesto.
    cursor = insert_note_with_quota(
        connection, g.user["id"], data["title"], data["content"],
        app.config["MAX_NOTES_PER_USER"]
    )
    connection.commit()
    if cursor.rowcount == 0:
        return jsonify({"error": "Dosegnut je maksimalan broj bilješki."}), 409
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

def waitress_options():
    return {
        "host": os.getenv("FLASK_HOST", "127.0.0.1"),
        "port": 5000,
        "ident": "SISNotes",
        # Waitress 3.0.2 odbija i veličinu jednaku svom pragu (>=).
        "max_request_body_size": app.config["MAX_CONTENT_LENGTH"] + 1,
        "threads": 4,
    }


if __name__ == "__main__":
    from waitress import serve

    init_db()
    serve(app, **waitress_options())
