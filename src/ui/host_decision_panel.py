import flet as ft

from core import Shared
from schemas import AgentName, GamePhase, HostDecision, HostDecisionAction


class HostDecisionPanel:
    """Mayjor decision panel component."""

    def __init__(self, shared: Shared) -> None:
        self._shared = shared

        self._override_dropdown = ft.Dropdown(
            label='Override target',
            width=200,
            options=[],
        )
        self._approve_button = ft.Button(
            '✅ Approve',
            on_click=self._handle_approve,  # type: ignore[arg-type]
            bgcolor=ft.Colors.GREEN,
            color=ft.Colors.WHITE,
        )
        self._reject_button = ft.Button(
            '❌ Reject',
            on_click=self._handle_reject,  # type: ignore[arg-type]
        )
        self._override_button = ft.Button(
            '🔁 Override',
            on_click=self._handle_override,  # type: ignore[arg-type]
        )

        self._container = ft.Container(
            content=ft.Column(
                controls=[
                    ft.Text(
                        '⚖️ Mayjor Decision',
                        size=20,
                        weight=ft.FontWeight.BOLD,
                    ),
                    ft.Row(
                        controls=[
                            self._approve_button,
                            self._reject_button,
                            self._override_dropdown,
                            self._override_button,
                        ],
                        spacing=10,
                    ),
                ],
                spacing=10,
            ),
            padding=10,
            border=ft.Border.all(2, ft.Colors.ORANGE),
            border_radius=8,
            disabled=True,
        )

    def build(self) -> ft.Control:
        """Return Flet control for this component."""
        return self._container

    def update_visibility(self) -> None:
        """Update panel visibility based on game phase."""

        if (
            self._shared.phase is GamePhase.HOST_DECISION
            and self._shared.host_decision.update
        ):
            self._container.disabled = False
            self._override_dropdown.options = [
                ft.DropdownOption(
                    key=a.name.name,
                    text=a.name.name,
                )
                for a in self._shared.alive
            ]
            self._override_dropdown.value = self._shared.host_decision.day_vote.name
            self._override_dropdown.update()
            self._container.update()
            self._shared.host_decision.update = False

    async def _send_decision(
        self,
        decision: HostDecision,
        success_msg: str,
        page: ft.BasePage | None,
    ) -> None:
        """Send decision."""
        try:
            self._shared.host_decision = decision
            self._container.disabled = True
            self._override_dropdown.value = None
            self._override_dropdown.update()
            self._container.update()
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
            'Mayjor: APPROVED majority vote',
            e.page,
        )

    async def _handle_reject(self, e: ft.ControlEvent) -> None:
        """Handle reject button click."""
        await self._send_decision(
            HostDecision(action=HostDecisionAction.REJECT, target=AgentName.NoOne),
            'Mayjor: REJECTED elimination',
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
