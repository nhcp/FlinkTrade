from flask import Flask, session

def create_app():
    app = Flask(__name__, template_folder="../templates", static_folder="../static")

    from app.auth import init_db, get_secret_key
    app.secret_key = get_secret_key()
    init_db()

    from app.routes import bp
    app.register_blueprint(bp)

    @app.context_processor
    def inject_user():
        user_id = session.get('user_id')
        if user_id:
            return {'current_user': {
                'id':       user_id,
                'username': session.get('username', 'User'),
                'email':    session.get('email', ''),
            }}
        return {'current_user': None}

    return app
