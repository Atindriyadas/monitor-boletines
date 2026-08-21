import os
os.environ['PYTHONHTTPSVERIFY'] = '0'
import ssl
ssl._create_default_https_context = ssl._create_unverified_context

import requests
import urllib3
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

class NacionalScraper(BaseScraper):
    def get_latest_bulletins(self, count: int) -> List[Bulletin]:
        try:
            url = "https://www.boletinoficial.gob.ar/"
            response = session.get(url, timeout=15, verify=False)
            
            # Si el sitio devuelve un error de Cloudflare o servidor, lo detectamos
            if response.status_code in [403, 503, 500] or "cloudflare" in response.text.lower() or "error en el sistema" in response.text.lower():
                raise Exception("El sitio está bloqueando solicitudes automatizadas (Cloudflare) o tiene errores internos.")
            
            response.raise_for_status()
            
            # Si llegamos aquí, intentamos buscar enlaces (aunque es poco probable que funcione consistentemente)
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(response.text, 'html.parser')
            links = soup.find_all('a', href=True)
            
            candidate_links = []
            for link in links:
                href = link['href']
                if '.pdf' in href.lower() or 'edicion' in href.lower():
                    full_url = f"https://www.boletinoficial.gob.ar{href}" if href.startswith('/') else href
                    if full_url not in candidate_links:
                        candidate_links.append(full_url)
            
            if candidate_links:
                bulletins = []
                for i, link in enumerate(list(dict.fromkeys(candidate_links))[:count]):
                    bulletins.append(Bulletin(number=i+1, date=datetime.now(), url=link, source='Nacional'))
                return bulletins

            raise Exception("No se encontraron enlaces. El sitio puede haber cambiado su estructura o estar bloqueando el acceso.")

        except Exception as e:
            # Devolvemos una excepción clara que la app puede mostrar al usuario
            raise Exception(f"⚠️ El Boletín Nacional bloqueó la conexión o tiene errores. (Detalle: {str(e)})\n\n Recomendación: Para el monitoreo nacional, se sugiere usar servicios profesionales como 'Dateas' o 'vLex', o revisar manualmente la web, ya que su protección anti-bots es muy agresiva.")