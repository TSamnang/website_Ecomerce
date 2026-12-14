from flask import Blueprint

admin_bp = Blueprint('admin_bp', __name__, template_folder='templates')

from . import auth
from . import dashboard
from . import user
from . import product
from . import category
from . import order
from . import error_log
from . import settings
