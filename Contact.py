"""
# Contact.py
# Model class representing a CRM customer contact retrieved from the REST API
# Author: Gabriella Hernandez
"""

from Log import *


def _clean_field(data, key, default="N/A"):
    """Return string field from dict, substituting default when value is None."""
    if data is None:
        return default
    val = data.get(key)
    if val is None:
        return default
    return str(val)


class Contact:
    """
    Model class representing a customer contact in the IoT CRM kiosk.

    Attributes:
    ----------
    id : str
        Contact identifier (stored as string for long numeric IDs).
    name : str
        Contact's full name.
    title : str
        Contact's job title.
    company : str
        Contact's company name.
    phone : str
        Contact's phone number.
    contact_type : str
        Contact classification/type.
    """

    def __init__(self, data: dict):
        """
        Initialize a Contact from a REST API JSON dictionary.

        Parameters:
        ----------
        data : dict
            Dictionary returned inside the get_contacts "items" list.

        Examples:
        ---------
        1. contact = Contact({"id": "101", "name": "Jane Doe", "phone": "555-0100"})
        """
        self.id = _clean_field(data, "id")
        self.name = _clean_field(data, "name")
        self.title = _clean_field(data, "title", default="No title")
        self.company = _clean_field(data, "company")
        self.phone = _clean_field(data, "phone", default="No phone")
        self.contact_type = _clean_field(data, "contact_type")

    def getDisplayLines(self) -> list:
        """
        Build two 16-character LCD display lines for this contact.
        Line 1 is always the name and line 2 is always the title.

        Returns:
        ----------
        list
            Two-element list of strings truncated to 16 characters each.

        Examples:
        ---------
        1. lines = contact.getDisplayLines()
        """
        line1 = self.name[:16]
        line2 = self.title[:16]
        return [line1, line2]


if __name__ == "__main__":
    sample = {
        "id": 123456789012345678901234567890,
        "name": "Maria Alexandra Rodriguez",
        "title": "VP of Operations and Strategy",
        "company": None,
        "phone": "305-555-0142",
        "contact_type": "Primary",
    }
    contact = Contact(sample)
    assert contact.id == "123456789012345678901234567890"
    assert contact.company == "N/A"
    lines = contact.getDisplayLines()
    assert lines == ["Maria Alexandra ", "VP of Operations"]
    Log.i(f"Contact lines: {lines}")

    null_fields = Contact({"id": "2", "name": "Bob", "title": None, "phone": None})
    assert null_fields.title == "No title"
    assert null_fields.phone == "No phone"
    assert null_fields.getDisplayLines() == ["Bob", "No title"]
    Log.i("Testing complete - Contact checks passed")
