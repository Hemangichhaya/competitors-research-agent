# workflow/state.py
from typing import TypedDict, List, Dict

class VendorState(TypedDict):
    vendor: str
    url: str
    items: List[Dict]
