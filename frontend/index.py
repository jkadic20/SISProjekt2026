import os

import requests
import streamlit as st
from dotenv import load_dotenv

load_dotenv()
API_URL = os.getenv("API_BASE_URL", "http://127.0.0.1:5000/api").rstrip("/")

st.set_page_config(page_title="SISNotes")
st.title("SISNotes")

if "token" not in st.session_state:
    st.session_state.token = None
    st.session_state.user = None

if "message" in st.session_state:
    st.info(st.session_state.pop("message"))


def api_request(method, path, data=None):
    """Pošalji HTTP zahtjev Flask API-ju i vrati JSON odgovor."""
    headers = {}
    if st.session_state.token:
        headers["Authorization"] = f"Bearer {st.session_state.token}"

    try:
        response = requests.request(
            method, API_URL + path, json=data, headers=headers, timeout=10
        )
    except requests.RequestException:
        st.error("Flask server nije dostupan. Provjeri je li pokrenut.")
        return None

    if response.status_code == 401 and path != "/login":
        st.session_state.clear()
        st.session_state.message = "Sesija je istekla. Prijavi se ponovno."
        st.rerun()

    try:
        result = response.json()
    except ValueError:
        st.error(f"API nije vratio JSON (HTTP {response.status_code}).")
        return None

    if not response.ok:
        message = result.get("error", "Zahtjev nije uspio.")
        st.error(f"{response.status_code}: {message}")
        return None
    return result


def refresh(message):
    st.session_state.message = message
    st.rerun()


def login_page():
    st.subheader("Prijava")
    with st.form("login"):
        username = st.text_input("Korisničko ime")
        password = st.text_input("Lozinka", type="password")
        submitted = st.form_submit_button("Prijavi se")

    if submitted:
        result = api_request("POST", "/login", {
            "username": username, "password": password
        })
        if result is not None:
            st.session_state.token = result["token"]
            st.session_state.user = result["user"]
            st.rerun()


def notes_page():
    st.subheader("Moje bilješke")

    with st.expander("Nova bilješka"):
        with st.form("create_note", clear_on_submit=True):
            title = st.text_input("Naslov")
            content = st.text_area("Sadržaj")
            create = st.form_submit_button("Kreiraj")
        if create:
            result = api_request("POST", "/notes", {"title": title, "content": content})
            if result is not None:
                refresh("Bilješka je kreirana.")

    notes = api_request("GET", "/notes")
    if notes is None:
        return
    if not notes:
        st.info("Još nemaš bilješki.")
        return

    # ID je uključen u prikaz kako bi i bilješke istog naslova bile razlikovane.
    labels = {note["id"]: f'{note["title"]} (#{note["id"]})' for note in notes}
    note_id = st.selectbox("Odaberi bilješku", list(labels), format_func=labels.get)
    note = api_request("GET", f"/notes/{note_id}")
    if note is None:
        return

    st.text(note["title"])
    st.text(note["content"])
    st.caption(f'Zadnje ažuriranje: {note["updated_at"]}')

    method = st.radio("Način uređivanja", ["PUT", "PATCH"], horizontal=True)
    if method == "PUT":
        with st.form(f"put_{note_id}"):
            title = st.text_input("Naslov", value=note["title"])
            content = st.text_area("Sadržaj", value=note["content"])
            save = st.form_submit_button("Spremi sve")
        data = {"title": title, "content": content}
    else:
        field = st.selectbox("Polje za izmjenu", ["title", "content"],
                             format_func=lambda value: "Naslov" if value == "title" else "Sadržaj")
        with st.form(f"patch_{note_id}_{field}"):
            value = st.text_area("Nova vrijednost", value=note[field])
            save = st.form_submit_button("Spremi izmjenu")
        data = {field: value}

    if save:
        result = api_request(method, f"/notes/{note_id}", data)
        if result is not None:
            refresh("Bilješka je ažurirana.")

    with st.form(f"delete_note_{note_id}"):
        confirm = st.checkbox("Potvrđujem brisanje bilješke.")
        delete = st.form_submit_button("Obriši bilješku")
    if delete and confirm:
        if api_request("DELETE", f"/notes/{note_id}") is not None:
            refresh("Bilješka je obrisana.")
    elif delete:
        st.warning("Prvo potvrdi brisanje.")


def admin_page():
    st.subheader("Administracija korisnika")
    users = api_request("GET", "/admin/users")
    if users is None:
        return
    if not users:
        st.info("Nema korisnika.")
        return

    st.dataframe(users, hide_index=True)
    labels = {user["id"]: user["username"] for user in users}
    user_id = st.selectbox("Odaberi korisnika", list(labels), format_func=labels.get)
    user = api_request("GET", f"/admin/users/{user_id}")
    if user is None:
        return
    st.json(user)

    if user_id != st.session_state.user["id"]:
        with st.form(f"delete_user_{user_id}"):
            confirm = st.checkbox("Potvrđujem brisanje korisnika i svih njegovih bilješki.")
            delete = st.form_submit_button("Obriši korisnika")
        if delete and confirm:
            if api_request("DELETE", f"/admin/users/{user_id}") is not None:
                refresh("Korisnik je obrisan.")
        elif delete:
            st.warning("Prvo potvrdi brisanje.")


if st.session_state.token is None:
    login_page()
else:
    user = st.session_state.user
    st.sidebar.write(f'Prijavljen: **{user["username"]}** ({user["role"]})')
    if st.sidebar.button("Odjava"):
        result = api_request("POST", "/logout")
        st.session_state.clear()
        if result is None:
            st.session_state.message = (
                "Lokalno si odjavljen, ali opoziv tokena na serveru nije potvrđen."
            )
        st.rerun()

    pages = ["Moje bilješke"]
    if user["role"] == "admin":
        pages.append("Administracija")

    page = st.sidebar.radio("Izbornik", pages)
    if page == "Moje bilješke":
        notes_page()
    else:
        admin_page()
