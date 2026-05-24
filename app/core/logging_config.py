import logging


def configure_logging(level: str = "INFO"):
    level_no = getattr(logging, level.upper(), logging.INFO)
    handler = logging.StreamHandler()
    fmt = "%(asctime)s %(levelname)s %(name)s: %(message)s"
    handler.setFormatter(logging.Formatter(fmt))
    root = logging.getLogger()
    root.setLevel(level_no)
    if not root.handlers:
        root.addHandler(handler)
    # reduce noise from uvicorn if present
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
    logging.getLogger("uvicorn.error").setLevel(logging.WARNING)
