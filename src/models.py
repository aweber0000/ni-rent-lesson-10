"""
Data models for the apartment management system.
"""

import json
from typing import Dict, List

from pydantic import BaseModel


class Parameters(BaseModel):
    """
    Configuration parameters for the apartment management system.
    """

    apartments_json_path: str = "data/apartments.json"
    """Path to apartment data JSON file."""
    tenants_json_path: str = "data/tenants.json"
    """Path to tenant data JSON file."""
    transfers_json_path: str = "data/transfers.json"
    """Path to transfer data JSON file."""
    bills_json_path: str = "data/bills.json"
    """Path to bill data JSON file."""
    tenants_blacklist_json_path: str = "data/tenants_blacklist.json"
    """Path to tenant blacklist JSON file."""
    apartment_events_json_path: str = "data/apartment_events.json"
    """Path to apartment events JSON file."""

    max_transfer_pln: float = 4500.0
    """Maximum size of a transfer, in PLN."""
    max_refund_pln: float = 2500.0
    """Maximum size of a refund, in PLN."""


class Room(BaseModel):
    """
    A room model in the apartment.
    """

    name: str
    """Name of the room."""
    area_m2: float
    """Area in meters squared."""


class Apartment(BaseModel):
    """
    An apartment model containing details about the apartment and its rooms.
    """

    key: str
    """Unique identifier of the apartment."""
    name: str
    """Human-readable name of the apartment."""
    location: str
    """Where the apartment is located."""
    area_m2: float
    """Area in meters squared."""
    rooms: Dict[str, Room]
    """Rooms in the apartment; dictionary where the key is the room ID, and the
    value is the room."""

    @staticmethod
    def from_json_file(file_path: str) -> Dict[str, "Apartment"]:
        """
        Load apartments from a JSON file and return a dictionary of Apartment instances.

        Args:
        -----
            file_path: Path to the JSON file.

        Returns:
        --------
            Dictionary, where the key is the apartment ID/key, and the value
            is an Apartment object representing the apartment.
        """
        data = None
        with open(file_path, "r", encoding="utf-8") as file:
            data = json.load(file)
        assert isinstance(data, dict), "Expected a dictionary of apartments"
        return {key: Apartment(**apartment) for key, apartment in data.items()}


class Tenant(BaseModel):
    """
    A tenant model in the apartment management system.
    """

    name: str
    """The tenant's full name and surname."""
    apartment: str
    """Apartment key of the apartment the tenant lives in."""
    room: str
    """The room this tenant lives in."""
    rent_pln: float
    """How much this tenant pays monthly in rent, in PLN."""
    deposit_pln: float
    """The tenant's deposit, in PLN."""
    date_agreement_from: str
    """When this tenant's agreement starts; YYYY-MM-DD format."""
    date_agreement_to: str
    """When this tenant's agreement ends; YYYY-MM-DD format."""

    @staticmethod
    def from_json_file(file_path: str) -> Dict[str, "Tenant"]:
        """
        Load tenants from a JSON file.

        Args:
        -----
            file_path: path to the JSON file

        Returns:
        --------
            A dictionary, where the key is the tenant's ID, and the value is
            an instance of Tenant.
        """
        data = None
        with open(file_path, "r", encoding="utf-8") as file:
            data = json.load(file)
        assert isinstance(data, dict), "Expected a dictionary of tenants"
        return {key: Tenant(**tenant) for key, tenant in data.items()}


class TenantBlacklistEntry(BaseModel):
    """
    A blacklist entry for a tenant in the apartment management system.
    """

    tenant: str
    """Full name and surname of the tenant."""
    reason: str
    """The reason for the tenant's inclusion on the list."""

    @staticmethod
    def from_json_file(file_path: str) -> List["TenantBlacklistEntry"]:
        """
        Load tenant blacklist entries from a JSON file.

        Args:
        -----
            file_path: path to the JSON file

        Returns:
        --------
            A list of TenantBlacklistEntry instances.
        """
        data = None
        with open(file_path, "r", encoding="utf-8") as file:
            data = json.load(file)
        assert isinstance(data, list), "Expected a list of blacklist entries"
        return [TenantBlacklistEntry(**entry) for entry in data]


class Transfer(BaseModel):
    """
    A transfer model representing a financial transaction in the apartment management system.
    """

    amount_pln: float
    """Amount of money sent in the transfer."""
    date: str
    """Date of the transfer, in YYYY-MM-DD format."""
    settlement_year: int | None
    """The year of the settlement this transfer concerns."""
    settlement_month: int | None
    """The month of the settlement this transfer concerns."""
    tenant: str
    """The ID of the tenant who submitted this transfer."""
    type: str | None = None
    """Type of the transfer."""

    @staticmethod
    def from_json_file(file_path: str) -> List["Transfer"]:
        """
        Load transfers from a JSON file.

        Args:
        -----
            file_path: path to the JSON file

        Returns:
        --------
            A list of Transfer instances.
        """
        data = None
        with open(file_path, "r", encoding="utf-8") as file:
            data = json.load(file)
        assert isinstance(data, list), "Expected a list of transfers"
        return [Transfer(**transfer) for transfer in data]


class Bill(BaseModel):
    """
    A bill model representing a financial obligation in the apartment management system.
    """

    amount_pln: float
    """Amount of money due, in PLN."""
    date_due: str
    """Date of when the bill is due, inclusive, in YYYY-MM-DD format."""
    apartment: str
    """Key/ID of the apartment this bill concerns."""
    settlement_year: int
    """The year of the bill this transfer concerns."""
    settlement_month: int
    """The year of the month this transfer concerns."""
    type: str
    """Type of the bill: bill or utility."""

    @staticmethod
    def from_json_file(file_path: str) -> List["Bill"]:
        """
        Load bills from a JSON file.

        Args:
            file_path: path to the JSON file

        Returns:
            A list of Bill instances.
        """
        data = None
        with open(file_path, "r", encoding="utf-8") as file:
            data = json.load(file)
        assert isinstance(data, list), "Expected a list of bills"
        return [Bill(**bill) for bill in data]


class ApartmentSettlement(BaseModel):
    """
    An apartment settlement model representing the financial summary for an apartment
    in a given month and year.
    """

    key: str
    """Unique key of this settlement."""
    apartment: str
    """Apartment key of the apartment this settlement concerns."""
    month: int
    """Month of the settlement."""
    year: int
    """Year of the settlement."""
    total_due_pln: float
    """Total amount of money due in this settlement, in PLN."""
    total_transfers_pln: float = 0.0
    """Total amount of money already sent towards this settlement, in PLN."""
    balance_pln: float = 0.0
    """The remaining balance to pay, in PLN."""


class TenantSettlement(BaseModel):
    """
    A tenant settlement model representing the financial summary for a tenant
    in a given month and year.
    """

    tenant: str
    """ID of the tenant this settlement concerns."""
    apartment_settlement: str
    """Key/ID of the apartment settlement this settlement concerns."""
    month: int
    """Month of the settlement."""
    year: int
    """Year of the settlement."""
    total_due_pln: float
    """Total amount of money due in this settlement, in PLN."""
    total_transfers_pln: float = 0.0
    """Total amount of money already sent towards this settlement, in PLN."""
    balance_pln: float = 0.0
    """The remaining balance to pay, in PLN."""


class ApartmentEvent(BaseModel):
    """
    An apartment event model representing an event or issue related to an apartment.
    """

    date: str
    """Date of the event, in YYYY-MM-DD format."""
    apartment: str
    """Key of the apartment this event concerns."""
    amount_pln: float | None = None
    """Amount of money used as part of this event, if relevant."""
    tenant: str | None = None
    """Tenant responsible for the event, if relevant."""
    description: str
    """Description of the event."""
    solved: bool = False
    """Whether the situation in the event has been resolved."""

    @staticmethod
    def from_json_file(file_path: str) -> List["ApartmentEvent"]:
        """
        Load apartment events from a JSON file.

        Args:
        -----
            file_path: path to the JSON file

        Returns:
        --------
            A list of ApartmentEvent instances.
        """
        data = None
        with open(file_path, "r", encoding="utf-8") as file:
            data = json.load(file)
        assert isinstance(data, list), "Expected a list of apartment events"
        return [ApartmentEvent(**event) for event in data]
