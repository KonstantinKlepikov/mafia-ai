import flet as ft

from core import Shared


class GameControls:
    """Game control panel component.

    Provides start game button and event log display.

    """

    def __init__(
        self,
        on_game_started,  # type: ignore[no-untyped-def]
        shared: Shared,
    ) -> None:
        self._on_game_started = on_game_started
        self._start_button = ft.Button(
            '▶︎ Start New Game',
            on_click=self._handle_start_game,  # type: ignore[arg-type]
            width=300,
        )
        self._pause_button = ft.Button(
            '⏸ Pause',
            on_click=self._handle_pause_game,  # type: ignore[arg-type]
            width=300,
        )
        self._shared = shared

    def build(self) -> ft.Control:
        """Return Flet control for this component."""
        return ft.Column(
            controls=[
                self._start_button,
                self._pause_button,
            ],
            expand=True,
        )

    async def _handle_start_game(self, e: ft.ControlEvent) -> None:
        """Handle start game button click to begin a game."""
        try:
            self._shared.game_need_restart = True
            await self._on_game_started()
            if e.page:
                e.page.show_dialog(
                    ft.SnackBar(
                        content=ft.Text('New game started!'),
                        bgcolor=ft.Colors.GREEN,
                    )
                )
        except Exception as exc:
            if e.page:
                e.page.show_dialog(
                    ft.SnackBar(
                        content=ft.Text(f'Error: {exc.__str__()}'),
                        bgcolor=ft.Colors.RED,
                    )
                )

    async def _handle_pause_game(self, e: ft.ControlEvent) -> None:
        """Handle pause or resume game."""
        try:
            msg = self._shared.pause()
            if e.page:
                e.page.show_dialog(
                    ft.SnackBar(
                        content=ft.Text(msg),
                        bgcolor=ft.Colors.GREEN,
                    )
                )
        except Exception as exc:
            if e.page:
                e.page.show_dialog(
                    ft.SnackBar(
                        content=ft.Text(f'Error: {exc.__str__()}'),
                        bgcolor=ft.Colors.RED,
                    )
                )
