"""ORM models, matching docs/datenmodell.md (E-37)."""

from app.models.color_scheme import ColorScheme
from app.models.location import Location
from app.models.manufacturer import Manufacturer
from app.models.material import Material
from app.models.product import FilamentDetail, Product, ProductGroup, ProductLink, StockSetting
from app.models.item import Item
from app.models.item_event import ItemEvent
from app.models.inventur import InventoryCheck, InventoryFind
from app.models.mailbox import MailFund, Mailbox, MailRegel
from app.models.settings import AppSettings, ModulStatus
from app.models.spool_type import SpoolType
from app.models.staging import StagingEntry, StagingStatus
from app.models.storage import Storage, StorageMaterialDefault
from app.models.tag import Tag, TagAssignment
from app.models.user import ApiToken, Rolle, User, UserSession

__all__ = [
    "ColorScheme",
    "Location",
    "Manufacturer",
    "Material",
    "ProductGroup",
    "Product",
    "ProductLink",
    "StockSetting",
    "FilamentDetail",
    "SpoolType",
    "Item",
    "ItemEvent",
    "InventoryCheck",
    "InventoryFind",
    "Mailbox",
    "MailRegel",
    "MailFund",
    "AppSettings",
    "ModulStatus",
    "StagingEntry",
    "StagingStatus",
    "Storage",
    "StorageMaterialDefault",
    "Tag",
    "TagAssignment",
    "User",
    "UserSession",
    "ApiToken",
    "Rolle",
]
