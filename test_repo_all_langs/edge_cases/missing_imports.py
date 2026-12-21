# Missing local/external modules edge case
import nonexistent_module_xyz
from python_app.does_not_exist import phantom_helper


def safe_call():
    return phantom_helper(nonexistent_module_xyz)
