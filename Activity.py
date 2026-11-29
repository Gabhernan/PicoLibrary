"""
# Activity.py
# Model class representing a CRM customer activity retrieved from the REST API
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


class Activity:
    """
    Model class representing an activity performed with a customer.

    Attributes:
    ----------
    id : str
        Activity identifier (stored as string).
    activity_type : str
        Category/type of the activity.
    name : str
        Name or subject of the activity.
    description : str
        Detailed description of the activity.
    activity_date : str
        Date of the activity, or "No date" if null.
    owner : str
        Owner assigned to the activity.
    location : str
        Location of the activity.
    """

    def __init__(self, data: dict):
        """
        Initialize an Activity from a REST API JSON dictionary.

        Parameters:
        ----------
        data : dict
            Dictionary returned inside the get_activities "items" list.

        Examples:
        ---------
        1. activity = Activity({"id": "55", "name": "Follow-up Call", "activity_date": None})
        """
        self.id = _clean_field(data, "id")
        self.activity_type = _clean_field(data, "activity_type")
        self.name = _clean_field(data, "name")
        self.description = _clean_field(data, "description")
        self.activity_date = _clean_field(data, "activity_date", default="No date")
        self.owner = _clean_field(data, "owner")
        self.location = _clean_field(data, "location")

    def getDisplayLines(self) -> list:
        """
        Build two 16-character LCD display lines for this activity.

        Returns:
        ----------
        list
            Two-element list of strings truncated to 16 characters each.

        Examples:
        ---------
        1. lines = activity.getDisplayLines()
        """
        line1 = self.name[:16]
        line2 = self.activity_date[:16]
        return [line1, line2]


if __name__ == "__main__":
    sample = {
        "id": 98765432109876543210,
        "activity_type": "Call",
        "name": "Quarterly Architecture Review",
        "description": None,
        "activity_date": None,
        "owner": "Gabriella",
        "location": None,
    }
    act = Activity(sample)
    assert act.id == "98765432109876543210"
    assert act.description == "N/A"
    assert act.activity_date == "No date"
    lines = act.getDisplayLines()
    assert lines == ["Quarterly Archit", "No date"]
    Log.i(f"Activity lines: {lines}")
    Log.i("Testing complete - Activity checks passed")
