import os
from flask import Flask
from dotenv import load_dotenv
from .database import init_db

load_dotenv()


def create_app():
    app = Flask(__name__)
    app.secret_key = os.getenv('SECRET_KEY', 'dev-mude-em-producao')
    app.config['DATABASE_PATH'] = os.getenv('DATABASE_PATH', 'agromind.db')
    app.config['OLLAMA_URL'] = os.getenv('OLLAMA_URL', 'http://localhost:11434')
    app.config['OLLAMA_MODEL'] = os.getenv('OLLAMA_MODEL', 'llama3.2')
    app.config['PYTHON_EXEC_TIMEOUT'] = int(os.getenv('PYTHON_EXEC_TIMEOUT', '15'))

    with app.app_context():
        init_db()

    from .routes.main import bp as main_bp
    from .routes.animais import bp as animais_bp
    from .routes.estoque import bp as estoque_bp
    from .routes.financeiro import bp as financeiro_bp
    from .routes.relatorios import bp as relatorios_bp
    from .routes.chat import bp as chat_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(animais_bp, url_prefix='/api/animais')
    app.register_blueprint(estoque_bp, url_prefix='/api/estoque')
    app.register_blueprint(financeiro_bp, url_prefix='/api/financeiro')
    app.register_blueprint(relatorios_bp, url_prefix='/api/relatorios')
    app.register_blueprint(chat_bp, url_prefix='/chat')

    return app
