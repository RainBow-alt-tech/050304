from flask import Blueprint
from flask_login import login_required
from functools import wraps
from flask import abort
from flask_login import current_user

admin = Blueprint('admin', __name__)

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_admin:
            abort(403)
        return f(*args, **kwargs)
    return decorated_function

from . import views
