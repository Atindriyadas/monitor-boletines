from abc import ABC, abstractmethod
from typing import List
from ..models.bulletin import Bulletin

class BaseScraper(ABC):
    def __init__(self, config: dict):
        self.config = config
        self.base_url = config['base_url']
        self.max_pages = config.get('max_pages', 10)
    
    @abstractmethod
    def get_latest_bulletins(self, count: int) -> List[Bulletin]:
        pass