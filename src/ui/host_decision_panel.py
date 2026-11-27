import flet as ft

from core import Shared
from schemas import AgentName, GamePhase, HostDecision, HostDecisionAction


class HostDecisionPanel:
    """Host decision panel component.

    Shown only during HOST_DECISION phase.
    Provides Approve/Reject/Override buttons.

    """

    def __init__(
        self,
        on_decision_fn,  # type: ignore[no-untyped-def]
        shared: Shared,
    ) -> None:
        self._on_decision_fn = on_decision_fn
        self._visible = False
        self._shared = shared

        self._override_dropdown = ft.Dropdown(
            label='Override target',
            width=200,
            options=[],
        )
        self._approve_button = ft.ElevatedButton(
            '✅ Approve',
            on_click=self._handle_approve,  # type: ignore[arg-type]
            bgcolor=ft.Colors.GREEN,
            color=ft.Colors.WHITE,
        )
        self._reject_button = ft.ElevatedButton(
            '❌ Reject',
            on_click=self._handle_reject,  # type: ignore[arg-type]
        )
        self._override_button = ft.ElevatedButton(
            '🔁 Override',
            on_click=self._handle_override,  # type: ignore[arg-type]
        )

        self._container = ft.Container(
            content=ft.Column(
                controls=[
                    ft.Text(
                        '⚖️ Host Decision Required',
                        size=20,
                        weight=ft.FontWeight.BOLD,
                    ),
                    ft.Container(
                        content=ft.Text(
                            'Phase: HOST_DECISION — choose an action below',
                            size=14,
                            color=ft.Colors.ORANGE,
                        ),
                        bgcolor=ft.Colors.ORANGE_100,
                        padding=10,
                        border_radius=8,
                    ),
                    ft.Row(
                        controls=[
                            self._approve_button,
                            self._reject_button,
                            self._override_dropdown,
                            self._override_button,
                        ],
                        spacing=10,
                        alignment=ft.MainAxisAlignment.CENTER,
                    ),
                ],
                spacing=10,
            ),
            padding=10,
            border=ft.Border.all(2, ft.Colors.ORANGE),
            border_radius=8,
            visible=False,
        )

    def build(self) -> ft.Control:
        """Return Flet control for this component."""
        return self._container

    def update_visibility(self) -> None:
        """Update panel visibility based on game phase."""
        should_show = self._shared.phase is GamePhase.HOST_DECISION

        if should_show:
            self._override_dropdown.options = [
                ft.DropdownOption(
                    key=a.name.name,
                    text=a.name.name,
                )
                for a in self._shared.alive
            ]
            if self._override_dropdown.value not in self._shared.alive:
                self._override_dropdown.value = (
                    self._shared.alive[0].name.name if self._shared.alive else None
                )
            self._override_dropdown.update()

        self._container.visible = should_show
        self._container.update()

    async def _send_decision(
        self,
        decision: HostDecision,
        success_msg: str,
        page: ft.BasePage | None,
    ) -> None:
        """Send decision."""
        try:
            self._shared.host_decision = decision
            await self._on_decision_fn(success_msg)
            if page:
                page.show_dialog(
                    ft.SnackBar(
                        content=ft.Text(success_msg),
                        bgcolor=ft.Colors.GREEN,
                    )
                )
        except Exception as exc:
            if page:
                page.show_dialog(
                    ft.SnackBar(
                        content=ft.Text(f'Error: {exc.__str__()}'),
                        bgcolor=ft.Colors.RED,
                    )
                )

    async def _handle_approve(self, e: ft.ControlEvent) -> None:
        """Handle approve button click."""
        await self._send_decision(
            HostDecision(action=HostDecisionAction.APPROVE, target=AgentName.NoOne),
            'Host: APPROVED majority vote',
            e.page,
        )

    async def _handle_reject(self, e: ft.ControlEvent) -> None:
        """Handle reject button click."""
        await self._send_decision(
            HostDecision(action=HostDecisionAction.REJECT, target=AgentName.NoOne),
            'Host: REJECTED elimination',
            e.page,
        )

    async def _handle_override(self, e: ft.ControlEvent) -> None:
        """Handle override button click."""
        agent_name = self._override_dropdown.value
        if not agent_name:
            if e.page:
                e.page.show_dialog(
                    ft.SnackBar(
                        content=ft.Text('Please select override target'),
                        bgcolor=ft.Colors.ORANGE,
                    )
                )
            return

        await self._send_decision(
            HostDecision(
                action=HostDecisionAction.OVERRIDE,
                target=AgentName[agent_name],
            ),
            f'OVERRIDE → {AgentName[agent_name].name}',
            e.page,
        )
