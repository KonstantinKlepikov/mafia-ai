import flet as ft

from core import Shared
from schemas import AgentName, Ask, Audience, Message, MessageType, NotaliveAgentError


class AskAgentPanel:
    """Ask agent panel component.

    Allows host to send questions to agents.

    """

    def __init__(self, shared: Shared) -> None:
        self._agent_dropdown = ft.Dropdown(
            label='Agent',
            width=600,
            options=[],
        )
        self._question_field = ft.TextField(
            label='Question',
            multiline=True,
            min_lines=3,
            max_lines=5,
            width=600,
            hint_text='Are you mafia?',
        )
        self._ask_button = ft.Button(
            '📨 Ask',
            on_click=self._handle_ask,  # type: ignore[arg-type]
            width=600,
        )
        self._shared = shared

    def build(self) -> ft.Control:
        """Return Flet control for this component."""
        return ft.Column(
            controls=[
                ft.Text('❓ Ask Agent', size=20, weight=ft.FontWeight.BOLD),
                self._agent_dropdown,
                self._question_field,
                self._ask_button,
            ],
            expand=True,
        )

    def update_agents(self) -> None:
        """Update available agents dropdown."""
        if not self._shared.alive:
            self._agent_dropdown.options = []
            self._agent_dropdown.value = None
        else:
            self._agent_dropdown.options = [
                ft.DropdownOption(
                    key=a.name.name,
                    text=a.name.name,
                )
                for a in self._shared.alive
            ]
            if self._agent_dropdown.value:
                try:
                    name = AgentName[self._agent_dropdown.value]
                    self._shared.alive_agent_by_name(name=name)
                except NotaliveAgentError:
                    self._agent_dropdown.value = None

        self._agent_dropdown.update()

    async def _handle_ask(self, e: ft.ControlEvent) -> None:
        """Handle ask button click."""
        agent_name = self._agent_dropdown.value
        question = self._question_field.value

        if not agent_name or not question or not question.strip():
            if e.page:
                e.page.show_dialog(
                    ft.SnackBar(
                        content=ft.Text('Please select agent and enter question'),
                        bgcolor=ft.Colors.ORANGE,
                    )
                )
            return

        try:
            self._shared.messages.append(
                Message(
                    type=MessageType.MESSAGE,
                    source=AgentName.Mayjor,
                    target=AgentName[agent_name],
                    content=question,
                    audience=Audience.ALL,
                )
            )
            self._shared.asks.append(
                Ask(target=AgentName[agent_name], content=question)
            )
            self._question_field.value = ''
            self._question_field.update()

            if e.page:
                e.page.show_dialog(
                    ft.SnackBar(
                        content=ft.Text('Question sent! Answer will appear in feed.'),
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
