import os
os.environ['PYTHONHTTPSVERIFY'] = '0'
import ssl
ssl._create_default_https_context = ssl._create_unverified_context

import requests
import urllib3
from bs4 import BeautifulSoup
from datetime import datetime
from typing import List
from .base import BaseScraper
from ..models.bulletin import Bulletin

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

session = requests.Session()
session.headers.update({
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
    'Accept-Language': 'es-AR,es;q=0.9',
})

class ChubutScraper(BaseScraper):
    def get_latest_bulletins(self, count: int) -> List[Bulletin]:
        try:
            response = session.get(self.base_url, timeout=15, verify=False)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.text, 'html.parser')
            table = soup.find('table')
            
            if not table:
                raise Exception("No se encontro la tabla de boletines")
            
            bulletins = []
            rows = table.find_all('tr')[1:count+1]
            
            for row in rows:
                cols = row.find_all('td')
                if len(cols) >= 4:
                    number = int(cols[0].text.strip())
                    date_str = cols[1].text.strip()
                    
                    date = datetime.strptime(date_str, '%d/%m/%Y')
                    filename = cols[3].text.strip()
                    pdf_url = f"{self.base_url}archivos/boletines/{filename}"
                    
                    bulletin = Bulletin(
                        number=number,
                        date=date,
                        url=pdf_url,
                        source='Chubut'
                    )
                    bulletins.append(bulletin)
            
            return bulletins
            
        except Exception as e:
            raise Exception(f"Error al obtener boletines de Chubut: {str(e)}")