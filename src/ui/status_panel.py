import flet as ft

from core import Shared
from schemas import AgentStatus


class StatusPanel:
    """Game status panel component.

    Displays current phase, round, and agent table.

    """

    def __init__(self, shared: Shared) -> None:
        self._phase_text = ft.Text('—', size=18, weight=ft.FontWeight.BOLD)
        self._round_text = ft.Text('—', size=18, weight=ft.FontWeight.BOLD)
        self._alive_text = ft.Text('Alive: 0 | Eliminated: 0', size=12)
        self._agents_table = ft.DataTable(
            columns=[
                ft.DataColumn(label=ft.Text('Agent')),
                ft.DataColumn(label=ft.Text('Role')),
                ft.DataColumn(label=ft.Text('Status')),
            ],
            rows=[],
            border=ft.Border.all(1, ft.Colors.OUTLINE),
            border_radius=8,
        )
        self._shared = shared

    def build(self) -> ft.Control:
        """Return Flet control for this component."""
        return ft.Column(
            controls=[
                ft.Text('📊 Status', size=20, weight=ft.FontWeight.BOLD),
                ft.Container(
                    content=ft.Column(
                        controls=[
                            ft.Row(
                                controls=[
                                    ft.Text('Phase:', size=14),
                                    self._phase_text,
                                ],
                                spacing=8,
                            ),
                            ft.Row(
                                controls=[
                                    ft.Text('Round:', size=14),
                                    self._round_text,
                                ],
                                spacing=8,
                            ),
                            self._alive_text,
                            ft.Divider(height=10),
                            ft.Container(
                                content=self._agents_table,
                                expand=True,
                            ),
                        ],
                        spacing=10,
                    ),
                    padding=10,
                    border=ft.Border.all(1, ft.Colors.OUTLINE),
                    border_radius=8,
                    expand=True,
                ),
            ],
            expand=True,
        )

    def update_state(self) -> None:
        """Update status panel with new game state."""
        self._phase_text.value = self._shared.phase.value.replace('_', ' ')
        self._round_text.value = str(self._shared.round)
        self._alive_text.value = (
            f'Alive: {len(self._shared.alive)} | '
            f'Eliminated: {len(self._shared.eliminated)}'
        )
        rows = []
        for a in self._shared.shuffled:
            status_icon = '✅' if a.status is AgentStatus.ALIVE else '💀'
            rows.append(
                ft.DataRow(
                    cells=[
                        ft.DataCell(ft.Text(a.name.name)),
                        ft.DataCell(ft.Text(a.role.value)),
                        ft.DataCell(ft.Text(status_icon)),
                    ]
                )
            )
        self._agents_table.rows = rows
        self._phase_text.update()
        self._round_text.update()
        self._alive_text.update()
        self._agents_table.update()
