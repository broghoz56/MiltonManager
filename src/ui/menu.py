from rich.console import Console
from rich.panel import Panel

console = Console()


class Menu:
    def show(self):
        console.clear()

        console.print(
            Panel.fit(
                "[bold cyan]MILTON MANAGER v1.0[/bold cyan]",
                border_style="green",
            )
        )

        console.print("[yellow]1.[/yellow] Запустить сканер рынка")
        console.print("[yellow]2.[/yellow] Настройки")
        console.print("[yellow]3.[/yellow] Статистика")
        console.print("[yellow]4.[/yellow] Логи")
        console.print("[red]0.[/red] Выход")
        console.print()

        return input("Выберите пункт: ")
    