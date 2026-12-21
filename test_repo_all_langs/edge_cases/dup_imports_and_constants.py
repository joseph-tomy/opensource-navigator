import os
import os as operating_system
from os import path
from os import getenv

DEFAULT_ENV = getenv("APP_ENV", "local")
CONFIG_ROOT = path.dirname(__file__)
API_VERSION = "v1"
MAX_RETRIES = 3
