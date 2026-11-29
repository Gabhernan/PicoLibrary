"""
# Customer.py
# Model class representing a CRM customer, composing Contact and Activity records
# Author: Gabriella Hernandez
"""

from Log import *
from Contact import Contact
from Activity import Activity


def _clean_field(data, key, default="N/A"):
    """Return string field from dict, substituting default when value is None."""
    if data is None:
        return default
    val = data.get(key)
    if val is None:
        return default
    return str(val)


class Customer:
    """
    Model class representing a CRM customer and its contacts and activities.

    Attributes:
    ----------
    id : str
        Customer identifier (stored as string to preserve 39-digit IDs).
    customer_name : str
        Customer organization or display name.
    category : str
        Customer category code.
    category_description : str
        Description of the customer category.
    geography_name : str
        Geographic region of the customer.
    type : str
        Customer type.
    contacts : list
        List of Contact objects owned by this customer.
    activities : list
        List of Activity objects owned by this customer.
    detailsLoaded : bool
        True once contacts and activities have been retrieved for this customer.
    """

    def __init__(self, data: dict):
        """
        Initialize a Customer from a REST API JSON dictionary.

        Parameters:
        ----------
        data : dict
            Dictionary returned inside the get_customers "items" list.

        Examples:
        ---------
        1. customer = Customer({"id": "123", "customer_name": "Acme Corp"})
        """
        self.id = _clean_field(data, "id")
        self.customer_name = _clean_field(data, "customer_name")
        self.category = _clean_field(data, "category")
        self.category_description = _clean_field(data, "category_description")
        self.geography_name = _clean_field(data, "geography_name")
        self.type = _clean_field(data, "type")
        self.contacts = []
        self.activities = []
        self.detailsLoaded = False

    def addContact(self, contact: Contact):
        """
        Append a Contact object to this customer's contacts list.

        Parameters:
        ----------
        contact : Contact
            The Contact instance to add.

        Examples:
        ---------
        1. customer.addContact(Contact({"id": "1", "name": "Alice"}))
        """
        self.contacts.append(contact)

    def addActivity(self, activity: Activity):
        """
        Append an Activity object to this customer's activities list.

        Parameters:
        ----------
        activity : Activity
            The Activity instance to add.

        Examples:
        ---------
        1. customer.addActivity(Activity({"id": "1", "name": "Demo"}))
        """
        self.activities.append(activity)

    def hasActivities(self) -> bool:
        """
        Check whether this customer has at least one activity.

        Returns:
        ----------
        bool
            True if one or more activities are present, False otherwise.

        Examples:
        ---------
        1. if customer.hasActivities(): ...
        """
        return len(self.activities) > 0

    def getActivityCount(self) -> int:
        """
        Return the total number of activities recorded for this customer.

        Returns:
        ----------
        int
            Count of Activity objects in self.activities.

        Examples:
        ---------
        1. count = customer.getActivityCount()
        """
        return len(self.activities)

    def getDisplayLines(self) -> list:
        """
        Build two 16-character LCD display lines for this customer.

        Returns:
        ----------
        list
            Two-element list of strings truncated to 16 characters each.

        Examples:
        ---------
        1. lines = customer.getDisplayLines()
        """
        line1 = self.customer_name[:16]
        line2 = self.category[:16]
        return [line1, line2]


if __name__ == "__main__":
    c = Customer({
        "id": "129432791335747547015671805918300516439",
        "customer_name": "Sunrise Solutions Incorporated",
        "category": "TECH",
        "category_description": None,
        "geography_name": "North America",
        "type": "Enterprise",
    })
    assert c.id == "129432791335747547015671805918300516439"
    assert c.category_description == "N/A"
    assert c.detailsLoaded is False
    assert c.hasActivities() is False
    assert c.getActivityCount() == 0

    c.addContact(Contact({"id": "10", "name": "Alice", "phone": "555-1212"}))
    c.addActivity(Activity({"id": "20", "name": "Kickoff", "activity_date": None}))
    assert len(c.contacts) == 1
    assert c.hasActivities() is True
    assert c.getActivityCount() == 1
    assert c.getDisplayLines() == ["Sunrise Solution", "TECH"]
    Log.i(f"Customer lines: {c.getDisplayLines()}")
    Log.i("Testing complete - Customer checks passed")
