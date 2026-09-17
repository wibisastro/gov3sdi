import logging
import os


def main() -> None:
    import uvicorn

    logging.basicConfig(level=os.environ.get("GOV3SDI_LOG_LEVEL", "INFO"), format="%(asctime)s %(name)s %(levelname)s %(message)s")
    from .server import HOST, PORT, _tokens, build_app

    if not _tokens():
        logging.getLogger("gov3sdi.help").warning("tanpa bearer (GOV3SDI_HELP_BEARER_TOKENS/GOV3SDI_BEARER_TOKENS kosong) — /mcp terbuka untuk jaringan yang menjangkaunya")
    uvicorn.run(build_app(), host=HOST, port=PORT, log_config=None)


if __name__ == "__main__":
    main()
