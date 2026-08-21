import os
os.environ['PYTHONHTTPSVERIFY'] = '0'
import ssl
ssl._create_default_https_context = ssl._create_unverified_context

import requests
import urllib3
import pdfplumber
import io
from bs4 import BeautifulSoup
from typing import List, Tuple

# Ocultar advertencias de SSL
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# Sesión robusta con headers de navegador
session = requests.Session()
session.headers.update({
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Accept': 'text/html,application/pdf,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
    'Accept-Language': 'es-AR,es;q=0.9',
})

class PDFParser:
    @staticmethod
    def extract_by_pages(url: str) -> List[Tuple[int, str]]:
        try:
            response = session.get(url, timeout=30, verify=False)
            response.raise_for_status()
            
            # 1. Detectar si es un PDF o una página HTML
            content_type = response.headers.get('Content-Type', '').lower()
            
            if 'application/pdf' in content_type or url.lower().endswith('.pdf'):
                # --- ES UN PDF (Caso Chubut y PDFs Nacionales) ---
                pdf_file = io.BytesIO(response.content)
                pages_text = []
                with pdfplumber.open(pdf_file) as pdf:
                    for i, page in enumerate(pdf.pages, 1):
                        page_text = page.extract_text()
                        if page_text:
                            pages_text.append((i, page_text))
                return pages_text
                
            else:
                # --- ES UNA PÁGINA HTML (Caso Edictos Nacionales) ---
                soup = BeautifulSoup(response.text, 'html.parser')
                
                # Extraer todo el texto visible de la página, limpio de etiquetas
                text = soup.get_text(separator=' ', strip=True)
                
                # Devolvemos el texto como si fuera una sola "página" 
                # para que el detector de palabras clave funcione igual
                if text:
                    return [(1, text)]
                else:
                    return []
                
        except Exception as e:
            raise Exception(f"Error al procesar {url}: {str(e)}")