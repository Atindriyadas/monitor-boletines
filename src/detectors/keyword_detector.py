import re
import yaml
from typing import List
from ..models.bulletin import Match

class KeywordDetector:
    def __init__(self, config_path: str = "config.yaml"):
        with open(config_path, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)
        
        self.keywords = config['keywords']
    
    def detect(self, text: str, page_number: int = 1) -> List[Match]:
        matches = []
        
        for category, keyword_list in self.keywords.items():
            for keyword in keyword_list:
                pattern = re.compile(
                    r'.{0,150}' + re.escape(keyword.lower()) + r'.{0,150}',
                    re.IGNORECASE
                )
                
                found = pattern.findall(text)
                
                for match in found:
                    context = " ".join(match.split())
                    
                    matches.append(Match(
                        keyword_category=category,
                        keyword_found=keyword,
                        context=context,
                        page_number=page_number
                    ))
        
        return matches
    
    def detect_in_pages(self, pages: List[tuple]) -> List[Match]:
        all_matches = []
        
        for page_num, page_text in pages:
            matches = self.detect(page_text, page_num)
            all_matches.extend(matches)
        
        return all_matches