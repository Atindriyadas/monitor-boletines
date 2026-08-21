import streamlit as st
import yaml
import os
from datetime import datetime
import pandas as pd

from src.scrapers.chubut import ChubutScraper
from src.scrapers.nacional import NacionalScraper
from src.parsers.pdf_parser import PDFParser
from src.detectors.keyword_detector import KeywordDetector

st.set_page_config(page_title="Monitor de Boletines", page_icon="📰", layout="wide")

CONFIG_FILE = 'config.yaml'

def load_config():
    with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
        return yaml.safe_load(f)

def save_config(config):
    with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
        yaml.safe_dump(config, f, allow_unicode=True, sort_keys=False)

config = load_config()
detector = KeywordDetector(CONFIG_FILE)

st.title("📰 Monitor de Boletines Oficiales")
st.markdown("### Detección de Quiebras, Concursos y Problemas Económicos")

st.sidebar.header("⚙️ Configuración")
source_option = st.sidebar.radio("Seleccionar Boletín:", ["Solo Chubut", "Solo Nacional", "Ambos"])
num_bulletins = st.sidebar.slider("Boletines a revisar (por fuente)", min_value=1, max_value=10, value=3)

st.sidebar.markdown("---")
st.sidebar.header("🔑 Gestión de Palabras Clave")

for category, keywords in config['keywords'].items():
    st.sidebar.markdown(f"**{category.replace('_', ' ').title()}**")
    for kw in keywords:
        col1, col2 = st.sidebar.columns([4, 1])
        col1.markdown(f"• {kw}")
        if col2.button("🗑️", key=f"del_{category}_{kw}"):
            config['keywords'][category].remove(kw)
            save_config(config)
            st.rerun()
    
    new_kw = st.sidebar.text_input(f"Agregar a {category}", key=f"add_{category}")
    if st.sidebar.button("➕ Agregar", key=f"btn_{category}"):
        if new_kw.strip() and new_kw.strip() not in config['keywords'][category]:
            config['keywords'][category].append(new_kw.strip())
            save_config(config)
            st.rerun()

st.sidebar.markdown("---")
st.sidebar.info("💡 Los cambios en palabras clave se guardan en `config.yaml`.")

if st.sidebar.button("🔍 Buscar", type="primary"):
    with st.spinner("Iniciando búsqueda..."):
        try:
            scrapers_to_run = []
            if source_option in ["Solo Chubut", "Ambos"]:
                scrapers_to_run.append(("Chubut", ChubutScraper(config['scrapers']['chubut'])))
            if source_option in ["Solo Nacional", "Ambos"]:
                scrapers_to_run.append(("Nacional", NacionalScraper(config['scrapers']['nacional'])))

            all_results = []
            
            for source_name, scraper in scrapers_to_run:
                st.info(f"📡 Conectando con Boletín {source_name}...")
                try:
                    bulletins = scraper.get_latest_bulletins(num_bulletins)
                    progress_bar = st.progress(0)
                    
                    for i, bulletin in enumerate(bulletins):
                        progress_bar.progress((i + 1) / len(bulletins))
                        print(f"\n[DEBUG] Descargando Boletín {source_name} N° {bulletin.number}...")
                        
                        try:
                            pages = PDFParser.extract_by_pages(bulletin.url)
                            print(f"[DEBUG] -> Se extrajeron {len(pages)} páginas/segmentos de texto.")
                            
                            matches = detector.detect_in_pages(pages)
                            
                            if matches:
                                print(f"[DEBUG] -> ✅ ¡Se encontraron {len(matches)} coincidencias!")
                                for match in matches:
                                    all_results.append({
                                        'Fuente': bulletin.source,
                                        'Boletín': f"N° {bulletin.number}",
                                        'Fecha': bulletin.date.strftime('%d/%m/%Y') if hasattr(bulletin.date, 'strftime') else 'N/A',
                                        'Categoría': match.keyword_category.replace('_', ' ').title(),
                                        'Palabra Clave': f"🔹 {match.keyword_found}",
                                        'Página': match.page_number,
                                        'Contexto': match.context[:250] + "..." if len(match.context) > 250 else match.context,
                                        'URL': bulletin.url
                                    })
                            else:
                                print(f"[DEBUG] -> ⚪ Analizado sin resultados (limpio).")
                                
                        except Exception as e:
                            print(f"[DEBUG] -> ❌ Error al procesar PDF: {str(e)[:100]}")
                            st.warning(f"⚠️ No se pudo leer el boletín {bulletin.number} ({str(e)[:50]}...)")
                    
                    st.success(f"✅ {source_name} procesado correctamente.")
                    
                except Exception as e:
                    print(f"[DEBUG] -> ❌ Error general en {source_name}: {str(e)}")
                    st.error(f"❌ Error en {source_name}: {str(e)}")

            st.markdown("---")
            if all_results:
                st.success(f"🎯 ¡Se encontraron **{len(all_results)}** coincidencias en total!")
                df = pd.DataFrame(all_results)
                
                col1, col2 = st.columns(2)
                with col1:
                    cat_filter = st.multiselect("Filtrar por Categoría", options=df['Categoría'].unique(), default=df['Categoría'].unique())
                with col2:
                    source_filter = st.multiselect("Filtrar por Fuente", options=df['Fuente'].unique(), default=df['Fuente'].unique())
                
                df_filtered = df[df['Categoría'].isin(cat_filter) & df['Fuente'].isin(source_filter)]
                
                # MEJORA CLAVE: Configuración de columna para mostrar la URL como un enlace clicable
                st.dataframe(
                    df_filtered,
                    use_container_width=True,
                    height=450,
                    column_config={
                        "URL": st.column_config.LinkColumn(
                            "Enlace al Boletín",
                            help="Haz clic para abrir el PDF o la página web del boletín",
                            display_text="🔗 Abrir Boletín"
                        ),
                        "Contexto": st.column_config.TextColumn(
                            "Contexto",
                            width="large"
                        )
                    }
                )
                
                csv = df_filtered.to_csv(index=False).encode('utf-8')
                st.download_button(
                    label="📥 Descargar Resultados en CSV",
                    data=csv,
                    file_name=f"alertas_boletines_{datetime.now().strftime('%Y%m%d_%H%M')}.csv",
                    mime="text/csv"
                )
            else:
                st.info("ℹ️ Todo limpio. No se encontraron palabras clave de riesgo en los boletines revisados.")

        except Exception as e:
            st.error(f"❌ Error general: {str(e)}")
