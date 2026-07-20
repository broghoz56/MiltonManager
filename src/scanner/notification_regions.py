"""Относительные зоны интерфейса GTA5RP Milton для полного кадра."""
from __future__ import annotations
from dataclasses import dataclass
from PIL import Image

@dataclass(frozen=True)
class NotificationRegion:
    name: str
    label: str
    left: float
    top: float
    right: float
    bottom: float
    save_transactions: bool = True

    def crop(self, image: Image.Image) -> Image.Image:
        width, height = image.size
        return image.crop((
            max(0, int(width * self.left)),
            max(0, int(height * self.top)),
            min(width, int(width * self.right)),
            min(height, int(height * self.bottom)),
        ))

BALANCE_REGION = NotificationRegion(
    name="player_balance", label="Баланс персонажа",
    left=0.72, top=0.875, right=0.995, bottom=0.995,
    save_transactions=False,
)
BALANCE_REGIONS = (BALANCE_REGION,)
BANK_REGION = NotificationRegion(
    name="bank_transfer_popup", label="Банковский перевод",
    left=0.25, top=0.42, right=0.72, bottom=0.68,
)
OPERATIONS_REGION = NotificationRegion(
    name="bottom_operations", label="Доходы и расходы",
    left=0.25, top=0.78, right=0.72, bottom=0.995,
)
DEFAULT_REGIONS = (BANK_REGION, OPERATIONS_REGION)
MONEY_REGION = BANK_REGION
