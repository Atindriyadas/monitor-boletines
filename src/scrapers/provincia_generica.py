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
    'Accept': 'text/html,application/pdf,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
    'Accept-Language': 'es-AR,es;q=0.9',
})

class ProvinciaGenericaScraper(BaseScraper):
    def get_latest_bulletins(self, count: int) -> List[Bulletin]:
        display_name = self.config.get('display_name', 'Provincia')
        try:
            response = session.get(self.base_url, timeout=15, verify=False)
            
            # 1. Detección de Cloudflare o bloqueos de servidor
            if response.status_code in [403, 503, 500] or "cloudflare" in response.text.lower() or "access denied" in response.text.lower():
                raise Exception("Protección anti-bots (Cloudflare) activa. Se requiere un navegador real o servicio profesional (ej. Dateas).")
            
            response.raise_for_status()
            
            # 2. Detección de SPAs (Sitios que cargan contenido con JavaScript)
            # Si el HTML es muy corto o tiene contenedores típicos de React/Vue vacíos, no podremos scrapearlo con requests.
            if 'id="app"' in response.text.lower() or 'div id="root"' in response.text.lower() or len(response.text) < 3000:
                raise Exception("El sitio carga su contenido dinámicamente con JavaScript (SPA). Este método de escaneo ligero no puede ejecutar JS.")
            
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Buscar enlaces que parezcan boletines
            links = soup.find_all('a', href=True)
            candidate_links = []
            
            for link in links:
                href = link['href'].lower()
                if '.pdf' in href or 'boletin' in href or 'edicion' in href or 'descarga' in href:
                    if href.startswith('http'):
                        full_url = href
                    elif href.startswith('//'):
                        full_url = f"https:{href}"
                    elif href.startswith('/'):
                        full_url = f"{self.base_url.rstrip('/')}{href}"
                    else:
                        full_url = f"{self.base_url.rstrip('/')}/{href}"
                        
                    if full_url not in candidate_links:
                        candidate_links.append(full_url)
            
            if candidate_links:
                bulletins = []
                for i, link in enumerate(list(dict.fromkeys(candidate_links))[:count]):
                    bulletins.append(Bulletin(
                        number=i+1, 
                        date=datetime.now(), 
                        url=link, 
                        source=display_name
                    ))
                return bulletins

            raise Exception("No se encontraron enlaces a boletines en la página principal. La estructura del sitio puede haber cambiado.")
            
        except requests.exceptions.ConnectionError:
            raise Exception("Error de conexión. El sitio puede estar caído temporalmente o bloqueando la IP del servidor.")
        except Exception as e:
            raise Exception(f"{str(e)}")
