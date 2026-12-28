import flet as ft
from loguru import logger
from ollama import AsyncClient

from config import AdminFletSettings, MafiaSettings
from core import Game, Shared, setup_logging
from ui.main_app import MafiaAdminApp


def main() -> None:
    """Start the Flet UI application with unified service."""
    settings = MafiaSettings()
    ui_settings = AdminFletSettings()
    ollama = AsyncClient()
    shared = Shared()
    game = Game(settings=settings, ollama=ollama, shared=shared)
    app = MafiaAdminApp(ui_settings=ui_settings, shared=shared)
    setup_logging(
        level=settings.log_level,
        log_to_file=settings.log_to_file,
    )

    async def flet_main(page: ft.Page) -> None:
        """Flet application entry point.

        TODO: we need shotdown for loop (context)

        """
        try:
            game.start_game_loop()
            await app.start(page)
            # Keep the page alive
            page.on_disconnect = lambda _: None
        except Exception as exc:
            logger.error(f'Failed to start MafiaAdminApp: {exc.__str__()}')
            raise

        logger.info(f'Game starts with parameters: {settings}')

    ft.run(
        main=flet_main,
        view=ft.AppView.WEB_BROWSER,
        port=8550,
    )


if __name__ == '__main__':
    main()
