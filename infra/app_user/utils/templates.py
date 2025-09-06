import os
from fastapi.templating import Jinja2Templates

BASE_DIR = os.path.dirname(os.path.abspath(__file__))  # /app/utils
PROJECT_DIR = os.path.dirname(BASE_DIR)                # /app
TEMPLATES_DIR = os.path.join(PROJECT_DIR, "templates")

templates = Jinja2Templates(directory=TEMPLATES_DIR)

