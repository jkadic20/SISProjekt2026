from datetime import datetime, timedelta, timezone
from functools import wraps
from uuid import uuid4

import jwt
from flask import current_app, g, jsonify, request
from database.database import get_db


def create_token(user_id):
    payload = {
        "sub": str(user_id),
        "jti": uuid4().hex,
        "exp": datetime.now(timezone.utc) + timedelta(hours=1)
    }
    return jwt.encode(payload, current_app.config["JWT_SECRET"], algorithm="HS256")


def login_required(function):
    """Provjeri JWT i spremi prijavljenog korisnika u g.user."""
    @wraps(function)
    def wrapper(*args, **kwargs):
        parts = request.headers.get("Authorization", "").split()
        if len(parts) != 2 or parts[0].lower() != "bearer":
            return jsonify({"error": "Potrebna je prijava."}), 401

        try:
            payload = jwt.decode(
                parts[1], current_app.config["JWT_SECRET"],
                algorithms=["HS256"], options={"require": ["sub", "exp", "jti"]}
            )
            user_id = int(payload["sub"])
            expires_at = int(payload["exp"])
        except (jwt.InvalidTokenError, ValueError, TypeError):
            return jsonify({"error": "Neispravan ili istekao token."}), 401

        if get_db().execute(
            "SELECT 1 FROM revoked_tokens WHERE jti = ?", (payload["jti"],)
        ).fetchone() is not None:
            return jsonify({"error": "Neispravan ili istekao token."}), 401

        g.token_jti = payload["jti"]
        g.token_exp = expires_at
        g.user = get_db().execute(
            "SELECT id, username, role FROM users WHERE id = ?", (user_id,)
        ).fetchone()
        if g.user is None:
            return jsonify({"error": "Korisnik više ne postoji."}), 401

        return function(*args, **kwargs)

    return wrapper


def admin_required(function):
    @wraps(function)
    @login_required
    def wrapper(*args, **kwargs):
        if g.user["role"] != "admin":
            return jsonify({"error": "Potrebne su administratorske ovlasti."}), 403
        return function(*args, **kwargs)

    return wrapper
