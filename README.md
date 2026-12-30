# GeoSalud Puno

Accesibilidad geográfica a los establecimientos públicos de salud en el departamento de Puno (Perú), analizada por capas en QGIS.

**Autor:** Caceres Flores Diomar Waldimar (186029), Ingeniería de Sistemas, UNA Puno

![Índice de prioridad](mapas/mapa_08_prioridad.png)

## Resultados

| Indicador | Valor |
|---|---|
| Establecimientos públicos analizados | 486 (11 hospitales) |
| Centros poblados | 16 788 |
| Población a más de 5 km de un establecimiento | 154 382 (12,5 %) |
| Centros poblados a más de 5 km | 7 500 (44,7 %) |
| Población a más de 30 km de un hospital público | 27,6 % |

Las distancias son en línea recta, no por carretera.

## Contenido

| Carpeta | Contenido |
|---|---|
| `documento/` | Informe del proyecto en Word |
| `qgis/` | Proyecto `geosalud_puno.qgz` con capas, 9 temas y 9 composiciones de impresión |
| `datos/originales/` | Datos de partida, recortados a Puno |
| `datos/procesados/` | GeoPackage con las 12 capas, indicadores distritales y resumen (CSV) |
| `mapas/` | Mapas exportados desde QGIS (PNG) |
| `scripts/` | Procesamiento de datos y creación del proyecto |

## Cómo abrirlo

1. Descargar el repositorio (**Code > Download ZIP**) y descomprimirlo completo.
2. Abrir `qgis/geosalud_puno.qgz` con QGIS 3.34 o posterior. Las rutas son relativas, por lo que no hay que mover carpetas.
3. Cambiar de mapa con el icono del ojo del panel Capas. Las composiciones están en **Proyecto > Composiciones**.

Para regenerar todo: `pip install geopandas`, `python scripts/01_procesar_datos.py` y, con el Python de QGIS, `python scripts/02_crear_proyecto_qgis.py`.

## Fuentes

| Datos | Entidad | Obtenido de |
|---|---|---|
| Límites distritales | INEI | [MayraOA/emergency_access_peru](https://github.com/MayraOA/emergency_access_peru) |
| Establecimientos (RENIPRESS, 30/11/2026) | SUSALUD | [open-good-works/acceso-salud-peru](https://github.com/open-good-works/acceso-salud-peru) |
| Centros poblados y población estimada | IGN; HRSL (Meta y CIESIN) | [open-good-works/acceso-salud-peru](https://doi.org/10.5281/zenodo.24947269) |
| Pobreza, IDH, vulnerabilidad alimentaria, altitud | INEI, PNUD, CEPLAN | [jmcastagnetto/ubigeo-peru-aumentado](https://github.com/jmcastagnetto/ubigeo-peru-aumentado) |
| Límites departamentales | INEI | [juaneladio/peru-geojson](https://github.com/juaneladio/peru-geojson) |
| Lago, vías y países | Natural Earth | [nvkelso/natural-earth-vector](https://github.com/nvkelso/natural-earth-vector) |

Los datos de centros poblados se redistribuyen con atribución a sus autores (ODbL y CC BY 4.0).
