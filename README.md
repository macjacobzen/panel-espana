# Panel de indicadores de España
1. `pip install requests`
2. `python ingest/ingest.py --sample` → genera datos FICTICIOS para probar la web
3. `cd web && python -m http.server` → http://localhost:8000
4. Para datos reales: en `ingest/catalog.json` rellena `ine_table` (ID de tabla del INE, visible en la URL de tablasINE) y `filters` (textos que deben aparecer en el nombre de la serie). Ejecuta `python ingest/ingest.py`.
5. Sube a GitHub, activa Actions (actualiza a diario) y conecta `web/` a Cloudflare Pages o Netlify.
Paro (SEPE) y afiliación (Seguridad Social) no están en la API del INE: añade una función `fetch_xxx` en ingest.py que lea sus CSV abiertos.

## Añadir un indicador
Nueva entrada en `ingest/catalog.json` con su `area` (Empleo, Vivienda, Sanidad…). Si el área es nueva, aparece sola como sección y en el desplegable.

Frecuencias: `M` mensual, `T` trimestral, `A` anual. `extensive: true` indica magnitud absoluta (solo afecta a los datos de ejemplo).

## Sin saber de terminal
Doble clic en `ACTUALIZAR_Y_ABRIR.bat` (Windows) o `ACTUALIZAR_Y_ABRIR.command` (Mac). Necesita Python instalado (python.org).
