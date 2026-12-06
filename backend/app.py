from flask import Flask, jsonify, request, Blueprint
from database.database import init_db

app = Flask(__name__)
api = Blueprint('api', __name__, url_prefix='/api')

@app.route('/', methods=['GET'])
def health_check():
    return jsonify({"message": "SISProjekt pokrenut"}), 200

@api.route('/login', methods=['POST'])
def login():
    data = request.get_json()
    # Definirati logiku za autentifikaciju korisnika ovdje
    pass

@api.route('/notes', methods=['GET'])
def get_notes():
    # Definirati logiku za dohvaćanje bilješki ovdje
    pass

@api.route('/notes/<int:note_id>', methods=['GET'])
def get_note(note_id):
    # Definirati logiku za dohvaćanje jedne bilješke ovdje
    pass

@api.route('/notes', methods=['POST'])
def create_note():
    data = request.get_json()
    # Definirati logiku za kreiranje nove bilješke ovdje
    pass

@api.route('/notes/<int:note_id>', methods=['PUT'])
def update_note(note_id):
    data = request.get_json()
    # Definirati logiku za ažuriranje bilješke ovdje
    pass

@api.route('/notes/<int:note_id>', methods=['PATCH'])
def patch_note(note_id):
    data = request.get_json()
    # Definirati logiku za dijelno ažuriranje bilješke ovdje
    pass

@api.route('/notes/<int:note_id>', methods=['DELETE'])
def delete_note(note_id):
    # Definirati logiku za brisanje bilješke ovdje
    pass

@api.route('/admin/users', methods=['GET'])
def get_users():
    # Definirati logiku za dohvaćanje korisnika ovdje
    pass

@api.route('/admin/users/<int:user_id>', methods=['GET'])
def get_user(user_id):
    # Definirati logiku za dohvaćanje jednog korisnika ovdje
    pass

@api.route('/admin/users/<int:user_id>', methods=['DELETE'])
def delete_user(user_id):
    # Definirati logiku za brisanje korisnika ovdje
    pass

app.register_blueprint(api)

if __name__ == '__main__':
    init_db()
    app.run("0.0.0.0", port=5000)