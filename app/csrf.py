
from .helpers import inject_csrf_token, set_csrf_cookie, validate_csrf
def init_csrf(app):
    app.context_processor(inject_csrf_token)
    app.after_request(set_csrf_cookie)
    app.before_request(validate_csrf)
