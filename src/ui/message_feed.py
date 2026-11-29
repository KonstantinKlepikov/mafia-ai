import flet as ft

from core import Shared
from schemas import Audience, Message, MessageType


class MessageFeed:
    """Real-time message feed component.

    Displays messages, votes, and answers in a scrollable list.

    """

    def __init__(self, shared: Shared) -> None:
        self._feed_items: list[ft.Control] = []
        self._list_view = ft.ListView(
            spacing=8,
            padding=10,
            auto_scroll=True,
            expand=True,
        )
        self._container = ft.Container(
            content=self._list_view,
            border=ft.Border.all(1, ft.Colors.OUTLINE),
            border_radius=8,
            expand=True,
        )
        self._shared = shared

    def build(self) -> ft.Control:
        """Return Flet control for this component."""
        return ft.Column(
            controls=[
                ft.Text('💬 Message Feed', size=20, weight=ft.FontWeight.BOLD),
                self._container,
            ],
            expand=True,
        )

    def _add_message(self, msg: Message) -> None:
        """Add message to feed."""
        icon = '🌙' if msg.audience is Audience.MAFIA_ONLY else '☀️'
        if msg.type is MessageType.MESSAGE:
            content = (
                f'{icon}: message from {msg.source.name} to '
                f'{msg.target.name}: {msg.content}'
            )
        elif msg.type is MessageType.VOTE:
            content = f'{icon}: voting {msg.source.name} → {msg.target.name}'
        else:
            content = 'Empty message'

        item = ft.Container(
            content=ft.Column(
                controls=[
                    ft.Text(
                        content,
                        size=14,
                        selectable=True,
                    ),
                ],
                spacing=2,
            ),
            padding=8,
            border=ft.Border.all(1, ft.Colors.SURFACE_CONTAINER),
            border_radius=4,
            bgcolor=ft.Colors.SURFACE_CONTAINER,
        )
        self._feed_items.append(item)
        self._list_view.controls = self._feed_items
        self._list_view.update()

    def update_feed(self) -> None:
        """Update message feed"""
        count = 0
        for feed in self._shared.messages[self._shared.published_num :]:  # noqa: E203
            self._add_message(feed)
            count += 1
        self._shared.published_num += count

    def clear(self) -> None:
        """Clear all feed items."""
        self._feed_items.clear()
        self._list_view.controls = []
        self._list_view.update()
