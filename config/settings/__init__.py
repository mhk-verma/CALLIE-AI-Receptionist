from .base import *  # noqa

try:
    from .celery import *  # noqa
except ImportError:
    pass  # Celery not installed

try:
    from .local import *  # noqa
except ImportError:
    pass  # Local settings not found

# Load production settings if DEBUG is False
import os
if not DEBUG:
    try:
        from .production import *  # noqa
    except ImportError:
        pass  # Production settings not found
