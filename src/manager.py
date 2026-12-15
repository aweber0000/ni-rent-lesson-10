"""
Manager class for handling apartment management operations.
"""

from typing import List
from datetime import datetime

from src.models import (
    Apartment,
    Bill,
    Parameters,
    Tenant,
    ApartmentEvent,
    TenantBlacklistEntry,
    TenantSettlement,
    Transfer,
    ApartmentSettlement,
)


class Manager:
    """
    Manager class responsible for loading data and providing methods
    to manage apartments, tenants, transfers, bills, and apartment events.
    """

    def __init__(self, parameters: Parameters):
        """
        Initialize the Manager object.

        Args:
        -----
            parameters: instance of Parameters object containing paths to
            JSON data files.

        Example:
        ----
            >>> manager = Manager(Parameters())
        """

        self.parameters = parameters

        self.apartments = {}
        self.tenants = {}
        self.transfers = []
        self.bills = []
        self.tenants_blacklist = []
        self.apartment_events = []

        self.load_data()

    def load_data(self):
        """
        Load data from JSON files specified in the parameters.

        Example:
        ----
            >>> manager = Manager(Parameters())  # calls load_data()
            >>> assert len(manager.apartments) != 0  # passes succesfully
        """
        self.apartments = Apartment.from_json_file(self.parameters.apartments_json_path)
        self.tenants = Tenant.from_json_file(self.parameters.tenants_json_path)
        self.transfers = Transfer.from_json_file(self.parameters.transfers_json_path)
        self.bills = Bill.from_json_file(self.parameters.bills_json_path)
        self.tenants_blacklist = TenantBlacklistEntry.from_json_file(
            self.parameters.tenants_blacklist_json_path
        )

    def load_additional_data(self):
        """
        Load additional data such as apartment events from JSON files.


        Example:
        ----
            >>> manager = Manager(Parameters())
            >>> assert len(manager.apartment_events) == 0
            >>> manager.load_additional_data()
            >>> assert len(manager.apartment_events) != 0
        """
        self.apartment_events = ApartmentEvent.from_json_file(
            self.parameters.apartment_events_json_path
        )

    def generate_apartment_events_report(
        self, apartment_key: str, only_unsolved: bool = True
    ) -> List[ApartmentEvent]:
        """
        Generate a report of apartment events for a given apartment key.

        Args:
        -----
            apartment_key: Key of the apartment for which to search for events.
            only_unsolved: If True (the default), only return events which have
            not been marked as solved.

        Returns:
        --------
            List of ApartmentEvent instances representing the events.

        Example:
        ----
            >>> manager = Manager(Parameters())
            >>> manager.generate_apartment_events_report("apartment-1")
        """
        if apartment_key not in self.apartments:
            raise ValueError("Apartment key does not exist")
        return [
            event
            for event in self.apartment_events
            if event.apartment == apartment_key
            and (not event.solved or not only_unsolved)
        ]

    def check_tenants_apartment_keys(self) -> bool:
        """
        Check if all tenants have valid apartment keys that exist in the apartments data.

        Returns:
        --------
            True if all tenants have valid apartment keys, False otherwise.

        Example:
        ----
            >>> manager = Manager(Parameters())
            >>> assert manager.check_tenants_apartment_keys() is True
        """
        for tenant in self.tenants.values():
            if tenant.apartment not in self.apartments:
                return False
        return True

    def get_apartment(self, apartment_key: str) -> Apartment | None:
        """Get an apartment by its key."""
        return self.apartments.get(apartment_key, None)

    def get_apartment_costs(
        self, apartment_key: str, year: int = None, month: int = None
    ) -> float | None:
        """
        Calculate the total costs for a given apartment, optionally filtered by year/month.

        Args:
        -----
            apartment_key: Key of the apartment for which to calculate the result.
            year: Year for which to calculate costs.
            month: Month for which to calculate costs; requires year to be set.

        Returns:
        --------
            Float representing the costs, or None if the apartment does not exist.

        Example:
        ----
            >>> manager = Manager(Parameters())
            >>> manager.get_apartment_costs("apart-polanka", 2025, 1)
        """
        if month is not None and (month < 1 or month > 12):
            raise ValueError("Month must be between 1 and 12")
        if apartment_key not in self.apartments:
            return None
        total_cost = 0.0
        for bill in self.bills:
            if (
                bill.apartment == apartment_key
                and (year is None or bill.settlement_year == year)
                and (month is None or bill.settlement_month == month)
            ):
                total_cost += bill.amount_pln
        return total_cost

    def get_settlement(
        self, apartment_key: str, year: int, month: int
    ) -> ApartmentSettlement | None:
        """
        Get the apartment settlement for a given apartment key, year, and month.

        Args:
        -----
            apartment_key: Key of the apartment for which to calculate the result.
            year: Year for which to calculate costs.
            month: Month for which to calculate costs; requires year to be set.

        Returns:
        --------
            Float representing the costs, or None if the apartment does not exist.

        Example:
        ----
            >>> manager = Manager(Parameters())
            >>> manager.get_settlement("apart-polanka", 2025, 1)
        """
        if month < 1 or month > 12:
            raise ValueError("Month must be between 1 and 12")
        if apartment_key not in self.apartments:
            return None
        total_cost = self.get_apartment_costs(apartment_key, year, month)
        if total_cost is None:
            return None

        return ApartmentSettlement(
            key=f"{apartment_key}-{year}-{month}",
            apartment=apartment_key,
            year=year,
            month=month,
            total_due_pln=total_cost,
        )

    def create_tenants_settlements(
        self, apartment_settlement: ApartmentSettlement
    ) -> List[TenantSettlement] | None:
        """
        Create tenant settlements based on the apartment settlement.

        Args:
        -----
            apartment_settlement: The apartment settlement to use to generate
            tenant settlements.

        Returns:
        --------
            A list of TennantSettlement instances for every tenant of the
            apartment, or an empty list if no relevant results exist.

        Example:
        ----
            >>> manager = Manager(Parameters())
            >>> apartment_settlement = manager.get_settlement("apart-polanka", 2025, 1)
            >>> manager.create_tenants_settlements(apartment_settlement)
        """
        if apartment_settlement.month < 1 or apartment_settlement.month > 12:
            raise ValueError("Month must be between 1 and 12")
        if apartment_settlement.apartment not in self.apartments:
            return None
        tenants_in_apartment = [
            tenant
            for tenant in self.tenants.values()
            if tenant.apartment == apartment_settlement.apartment
        ]
        if not tenants_in_apartment:
            return []

        return [
            TenantSettlement(
                tenant=tenant.name,
                apartment_settlement=apartment_settlement.key,
                month=apartment_settlement.month,
                year=apartment_settlement.year,
                total_due_pln=apartment_settlement.total_due_pln
                / len(tenants_in_apartment),
            )
            for tenant in tenants_in_apartment
        ]

    def get_debtors(self, apartment_key: str, year: int, month: int) -> List[str]:
        """
        Get a list of tenant names (debtors) for a given apartment key, year, and month.

        Args:
        -----
            apartment_key: Key of the apartment for which to fetch the result.
            year: Year for which to get debtors.
            month: Month for which to get debtors; requires year to be set.

        Returns:
        --------
            List of strings with full tenant names, or empty list if no relevant
            results are found.

        Example:
        ----
            >>> manager = Manager(Parameters())
            >>> manager.get_debtors("apart-polanka", 2025, 1)
        """
        if month < 1 or month > 12:
            raise ValueError("Month must be between 1 and 12")
        output = []
        settlement = self.get_settlement(apartment_key, year, month)
        tenant_settlements = self.create_tenants_settlements(settlement)

        for tenant_settlement in tenant_settlements:
            tenant_transfers = [
                transfer
                for transfer in self.transfers
                if self.tenants[transfer.tenant].name == tenant_settlement.tenant
                and transfer.settlement_year == year
                and transfer.settlement_month == month
            ]
            total_paid = sum(
                transfer.amount_pln
                for transfer in tenant_transfers
                if transfer.settlement_year == year
                and transfer.settlement_month == month
            )
            if total_paid < tenant_settlement.total_due_pln:
                output.append(tenant_settlement.tenant)
        return output

    def calculate_tax(self, year: int, month: int, tax_rate: float) -> float:
        """
        Calculate the tax amount based on the total income from transfers.

        Args:
        -----
            year: Year to fetch transfers from.
            month: Month to fetch transfers from.
            tax_rate: Multiplier to apply to the transfer sum.

        Returns:
        --------
            Float representing the amount of tax.

        Example:
        ----
            >>> manager = Manager(Parameters())
            >>> manager.calculate_tax(2025, 1, 0.10)
        """
        total_income = sum(
            transfer.amount_pln
            for transfer in self.transfers
            if transfer.settlement_year == year and transfer.settlement_month == month
        )
        return round(total_income * tax_rate, 0)

    def check_deposits(self) -> float:
        """
        Check if the total deposits from tenants cover the total due amounts.

        Returns:
        --------
            Float representing the difference between all deposits and due amounts.
        """
        total_deposits = 0.0
        total_due = 0.0
        for _, tenant in self.tenants.items():
            total_deposits += sum(
                transfer.amount_pln
                for transfer in self.transfers
                if self.tenants[transfer.tenant].name == tenant.name
                and transfer.type == "deposit"
            )
            total_due += tenant.deposit_pln

        return total_deposits - total_due

    def get_annual_balance(self, year: int) -> float:
        """
        Calculate the annual balance for a given year based on transfers and bills.

        Args:
        -----
            year: Year to calculate the annual balance for.

        Returns:
        --------
            Float representing the difference between the total inome and due
            payments.

        Example:
        ----
            >>> manager = Manager(Parameters())
            >>> manager.get_annual_balance(2025)
        """
        total_income = sum(
            transfer.amount_pln
            for transfer in self.transfers
            if transfer.settlement_year == year
        )
        total_due = sum(
            bill.amount_pln for bill in self.bills if bill.settlement_year == year
        )
        return total_income - total_due

    def has_any_bills(self, apartment_key: str, year: int, month: int) -> bool:
        """
        Check if there are any bills for a given apartment key, year, and month.

        Args:
        -----
            apartment_key: Key of the apartment for which to fetch the result.
            year: Year for which to get debtors.
            month: Month for which to get debtors.

        Returns:
        --------
            True if there are any bills, False otherwise.

        Example:
        ----
            >>> manager = Manager(Parameters())
            >>> manager.has_any_bills("apart-polanka", 2025, 1)
        """
        if month < 1 or month > 12:
            raise ValueError("Month must be between 1 and 12")
        if apartment_key not in self.apartments:
            raise ValueError("Apartment key does not exist")
        return any(
            bill
            for bill in self.bills
            if bill.apartment == apartment_key
            and bill.settlement_year == year
            and bill.settlement_month == month
        )

    def check_transfers_amount_range(self) -> bool:
        """
        Check if all transfers have amounts within the specified range in parameters.

        Returns:
        --------
            True if all transfers fit within the range, False otherwise.

        Example:
        ----
            >>> manager = Manager(Parameters())
            >>> assert manager.check_transfers_amount_range() is True
        """
        for transfer in self.transfers:
            if (
                transfer.amount_pln > self.parameters.max_transfer_pln
                or transfer.amount_pln < -self.parameters.max_refund_pln
            ):
                return False
        return True

    def check_tenant_blacklist(self, tenant_name: str) -> bool:
        """
        Check if a tenant is in the blacklist.

        Args:
        -----
            tenant_name: Full name and surname of the tenant.

        Returns:
        --------
            True if the tenant is in the blacklist, False otherwise.

        Example:
        ----
            >>> manager = Manager(Parameters())
            >>> manager.check_tenant_blacklist("Jan Zly")
        """
        return any(
            entry for entry in self.tenants_blacklist if entry.tenant == tenant_name
        )

    def check_transfers_tenant(self) -> bool:
        """
        Check if all transfers are associated with valid tenants and their agreement dates.

        Returns:
        --------
            True if all transfers are valid, False otherwise.

        Example:
        ----
            >>> manager = Manager(Parameters())
            >>> assert manager.check_transfers_tenant() is True
        """
        for transfer in self.transfers:
            if transfer.tenant not in self.tenants:
                return False
            if (
                transfer.settlement_year is not None
                and transfer.settlement_month is not None
            ):
                agreement_from = self.tenants[transfer.tenant].date_agreement_from
                agreement_from = datetime.strptime(agreement_from, "%Y-%m-%d").date()
                agreement_to = self.tenants[transfer.tenant].date_agreement_to
                agreement_to = datetime.strptime(agreement_to, "%Y-%m-%d").date()
                if (transfer.settlement_year < agreement_from.year) or (
                    transfer.settlement_year > agreement_to.year
                ):
                    return False

        return True
