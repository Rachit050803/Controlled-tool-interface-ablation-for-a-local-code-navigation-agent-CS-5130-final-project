from calc import settings


def connect(host, timeout=None):
    timeout = settings.DEFAULT_TIMEOUT if timeout is None else timeout
    return {"host": host, "timeout": timeout}
