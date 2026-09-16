import logging
import os


def main() -> None:
    import uvicorn

    logging.basicConfig(level=os.environ.get("GOV3SDI_LOG_LEVEL", "INFO"), format="%(asctime)s %(name)s %(levelname)s %(message)s")
    from .config import SETTINGS
    from .server import build_app

    if not SETTINGS.bearer_tokens:
        logging.getLogger("gov3sdi").warning("GOV3SDI_BEARER_TOKENS kosong — semua request MCP akan ditolak 401")
    uvicorn.run(build_app(), host=SETTINGS.host, port=SETTINGS.port, log_config=None)


if __name__ == "__main__":
    main()
