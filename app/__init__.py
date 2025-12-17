from flask import Flask
from config import Config

def create_app():
    app = Flask(__name__, template_folder='../templates', static_folder='../static')
    app.config.from_object(Config)
    from . import auth, admin, hr, employee
    app.register_blueprint(auth.bp)
    app.register_blueprint(admin.bp, url_prefix='/admin')
    app.register_blueprint(hr.bp, url_prefix='/hr')
    app.register_blueprint(employee.bp, url_prefix='/employee')
    from . import csrf
    csrf.init_csrf(app)
    return app
