from decouple import config

ENVIRONMENT = config("ENVIRONMENT", default="development").lower()

if ENVIRONMENT == "production":
    from .production import *  # noqa: F403
else:
    from .development import *  # noqa: F403
