from dataclasses import dataclass
from typing import List
from datetime import datetime

@dataclass
class Match:
    keyword_category: str
    keyword_found: str
    context: str
    page_number: int

@dataclass
class Bulletin:
    number: int
    date: datetime
    url: str
    source: str
    matches: List[Match] = None
    total_pages: int = 0
    
    def __post_init__(self):
        if self.matches is None:
            self.matches = []
    
    def has_matches(self) -> bool:
        return len(self.matches) > 0