"""Crea el proyecto QGIS (capas, simbología, temas y composiciones) y exporta los mapas.
Se ejecuta con el Python de QGIS:  python scripts/02_crear_proyecto_qgis.py
"""
import os
from pathlib import Path
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from qgis.core import *
from qgis.PyQt.QtCore import QRectF, Qt, QSizeF
from qgis.PyQt.QtGui import QColor, QFont

R = Path(__file__).resolve().parents[1]
G = R / "datos/procesados/geosalud_puno.gpkg"
app = QgsApplication([], False); app.initQgis()
p = QgsProject.instance(); p.clear()
p.setCrs(QgsCoordinateReferenceSystem("EPSG:32719"))
p.setTitle("GeoSalud Puno - Accesibilidad a los establecimientos de salud")
p.setBackgroundColor(QColor("#eef0ee"))
p.setFileName(str(R / "qgis/geosalud_puno.qgz"))
FUENTE = "Open Sans"
MM = QgsUnitTypes.RenderMillimeters

def capa(tabla, titulo):
    l = QgsVectorLayer(f"{G}|layername={tabla}", titulo, "ogr")
    assert l.isValid(), tabla
    p.addMapLayer(l, False)
    return l

def pol(fill, line="#ffffff", w=0.15, estilo="solid", lest="solid"):
    return QgsFillSymbol.createSimple({"color": fill, "outline_color": line, "outline_width": str(w),
                                       "style": estilo, "outline_style": lest})
def pto(fill, size, forma="circle", line="#ffffff", w=0.2):
    return QgsMarkerSymbol.createSimple({"name": forma, "color": fill, "size": str(size),
                                         "outline_color": line, "outline_width": str(w),
                                         "outline_style": "solid" if w else "no"})
def simple(l, s): l.setRenderer(QgsSingleSymbolRenderer(s)); return l

def rangos(l, campo, lims, cols, fmt, sin_dato=False):
    r = QgsRuleBasedRenderer.Rule(None)
    for i, c in enumerate(cols):
        a, b = lims[i], lims[i + 1]
        op = ">=" if i == 0 else ">"
        r.appendChild(QgsRuleBasedRenderer.Rule(
            pol(c) if l.geometryType() == QgsWkbTypes.PolygonGeometry else pto(c, 0.9, w=0),
            filterExp=f'"{campo}" {op} {a} AND "{campo}" <= {b}', label=fmt[i]))
    if sin_dato:
        r.appendChild(QgsRuleBasedRenderer.Rule(pol("#8a8a8a", "#8a8a8a", 0.15, "f_diagonal"),
                                                filterExp=f'"{campo}" IS NULL', label="Sin dato"))
    l.setRenderer(QgsRuleBasedRenderer(r)); return l

def etiqueta(l, expr, size, color="#222222", filtro=None, negrita=False, halo=0.7, prio=5):
    s = QgsPalLayerSettings(); s.fieldName = expr; s.isExpression = True; s.priority = prio
    f = QgsTextFormat(); q = QFont(FUENTE); q.setBold(negrita)
    f.setFont(q); f.setSize(size); f.setColor(QColor(color))
    b = QgsTextBufferSettings(); b.setEnabled(True); b.setSize(halo); b.setColor(QColor("#ffffff")); f.setBuffer(b)
    s.setFormat(f)
    if l.geometryType() == QgsWkbTypes.PolygonGeometry:
        s.placement = QgsPalLayerSettings.Horizontal
    else:
        s.placement = QgsPalLayerSettings.OrderedPositionsAroundPoint; s.dist = 0.6
    if filtro:
        root = QgsRuleBasedLabeling.Rule(None)
        root.appendChild(QgsRuleBasedLabeling.Rule(s, 0, 0, filtro))
        l.setLabeling(QgsRuleBasedLabeling(root))
    else:
        l.setLabeling(QgsVectorLayerSimpleLabeling(s))
    l.setLabelsEnabled(True)

NOMBRE = ("map_get(map('AZANGARO','Azángaro','HUANCANE','Huancané','SAN ROMAN','San Román',"
          "'SAN ANTONIO DE PUTINA','San Antonio de Putina','EL COLLAO','El Collao','CARABAYA','Carabaya','CHUCUITO','Chucuito',"
          "'LAMPA','Lampa','MELGAR','Melgar','MOHO','Moho','PUNO','Puno','SANDIA','Sandia','YUNGUYO','Yunguyo'), \"provincia\")")

# --- Capas y simbología ---------------------------------------------------
paises = simple(capa("paises", "Países"), pol("#e4e6e3", "#8b8f8b", 0.3))
deps = simple(capa("departamentos", "Departamentos vecinos"), pol("#f1f1ee", "#b4b7b2", 0.2))
etiqueta(deps, 'replace(title("NOMBDEP"), \'De\', \'de\')', 7, "#8b8f8b", "\"NOMBDEP\" <> 'PUNO'")
lago = simple(capa("lago", "Lago Titicaca"), pol("#a9cfe3", "#6fa8c4", 0.2))
etiqueta(lago, "'Lago Titicaca'", 7.5, "#2f6d8c", "\"name\" = 'Lago Titicaca'")
vias = simple(capa("vias", "Vías principales"),
              QgsLineSymbol.createSimple({"color": "#a0522d", "width": "0.35"}))
provs = simple(capa("provincias", "Límite provincial"), pol("0,0,0,0", "#4a4f4c", 0.35, "no"))
etiqueta(provs, NOMBRE, 8, "#222222", negrita=True, halo=0.9)
provs_s = simple(capa("provincias", "Límite provincial "), pol("0,0,0,0", "#4a4f4c", 0.3, "no"))
depa = simple(capa("departamento", "Departamento de Puno"), pol("0,0,0,0", "#1c1f1d", 0.6, "no"))
base = simple(capa("distritos", "Distritos"), pol("#fbfaf5", "#c9cbc4", 0.15))
alt = rangos(capa("distritos", "Altitud de la capital distrital"), "altitud", [0, 2000, 3500, 3850, 4000, 5000],
             ["#6fa46b", "#b9cf92", "#efe2ae", "#d6a96c", "#a56b43"],
             ["Hasta 2 000 m", "2 001 - 3 500 m", "3 501 - 3 850 m", "3 851 - 4 000 m", "Más de 4 000 m"])
lejos = rangos(capa("distritos", "Población a más de 5 km (%)"), "pct_lejos", [0, 5, 15, 30, 45, 100],
               ["#eaf3f1", "#b5d8d2", "#72b3ac", "#2f8581", "#0d4f52"],
               ["Hasta 5 %", "5,1 - 15 %", "15,1 - 30 %", "30,1 - 45 %", "Más de 45 %"], True)
pobr = rangos(capa("distritos", "Pobreza monetaria 2018 (%)"), "pobreza_pct", [0, 30, 40, 45, 55, 100],
              ["#f5eef7", "#d6c0e0", "#ae8cc4", "#7f549f", "#4b2470"],
              ["Hasta 30 %", "30,1 - 40 %", "40,1 - 45 %", "45,1 - 55 %", "Más de 55 %"])
prio = rangos(capa("distritos", "Índice de prioridad (0-100)"), "prioridad", [0, 30, 45, 55, 65, 100],
              ["#fdf1dc", "#fbd08f", "#f59a4e", "#d9552b", "#8f1d14"],
              ["Hasta 30 (muy baja)", "30,1 - 45 (baja)", "45,1 - 55 (media)", "55,1 - 65 (alta)", "Más de 65 (muy alta)"], True)
etiqueta(prio, 'to_string("puesto") || \'. \' || title("distrito")', 6.5, "#111111", '"puesto" <= 10', True, 0.8, 9)
buf = simple(capa("cobertura_5km", "Área a menos de 5 km de un establecimiento"), pol("47,133,129,70", "#2f8581", 0.15))
ccpp = rangos(capa("centros_poblados", "Distancia al establecimiento más cercano"), "km_establec", [0, 2.5, 5, 10, 100],
              ["#2c7fb8", "#7fcdbb", "#fdae61", "#c0201f"],
              ["Hasta 2,5 km", "2,5 - 5 km", "5 - 10 km", "Más de 10 km"])
red = capa("red_publica", "Establecimientos públicos")
hosp = simple(capa("hospitales", "Hospital (II-1, II-2)"), pto("#c0201f", 4.2, "cross_fill", "#ffffff", 0.3))
red.setRenderer(QgsCategorizedSymbolRenderer("nivel", [
    QgsRendererCategory("Puesto de salud (I-1, I-2)", pto("#2f8581", 1.7), "Puesto de salud (I-1, I-2)"),
    QgsRendererCategory("Centro de salud (I-3, I-4)", pto("#f08a24", 2.5, "square"), "Centro de salud (I-3, I-4)"),
    QgsRendererCategory("Hospital (II-1, II-2)", pto("#c0201f", 4.2, "cross_fill", "#ffffff", 0.3), "Hospital (II-1, II-2)")]))
calor = capa("centros_poblados", "Concentración de población (mapa de calor)")
h = QgsHeatmapRenderer(); h.setRadius(5); h.setRadiusUnit(MM); h.setWeightExpression('"poblacion_estimada"')
h.setRenderQuality(1); h.setMaximumValue(30000)
h.setColorRamp(QgsGradientColorRamp(QColor(255, 255, 255, 0), QColor("#7a0177"), False,
    [QgsGradientStop(.08, QColor(253, 208, 190, 170)), QgsGradientStop(.35, QColor(247, 104, 161, 210))]))
calor.setRenderer(h)

# --- Árbol de capas -------------------------------------------------------
grupos = [("Servicios de salud", [hosp, red, buf]), ("Población", [ccpp, calor]),
          ("Límites", [depa, provs, provs_s]), ("Contexto (sobre polígonos)", [vias, lago]),
          ("Indicadores distritales", [prio, lejos, pobr, alt, base]), ("Mapa base", [deps, paises])]
raiz = p.layerTreeRoot(); orden = []
for n, ls in grupos:
    g = raiz.addGroup(n)
    for l in ls:
        g.addLayer(l); orden.append(l)

def tema(nombre, ls):
    for l in orden:
        raiz.findLayer(l.id()).setItemVisibilityChecked(l in ls)
    m = QgsLayerTreeModel(raiz)
    p.mapThemeCollection().insert(nombre, QgsMapThemeCollection.createThemeFromCurrentState(raiz, m))

# --- Composiciones de impresión ------------------------------------------
ENT = depa.extent(); W, H = 240, 205
collao = next(f for f in provs.getFeatures() if f["provincia"] == "EL COLLAO").geometry().boundingBox()

def texto(lay, t, x, y, w, h, size, bold=False, color="#1c1f1d"):
    e = QgsLayoutItemLabel(lay); e.setText(t)
    f = QgsTextFormat(); q = QFont(FUENTE); q.setBold(bold); f.setFont(q); f.setSize(size); f.setColor(QColor(color))
    e.setTextFormat(f); lay.addLayoutItem(e); e.attemptSetSceneRect(QRectF(x, y, w, h)); return e

def composicion(cod, titulo, sub, ls, leyenda, fuente, extent=None, barra=50):
    ls = sorted(ls, key=orden.index)
    tema(titulo, ls)
    lay = QgsPrintLayout(p); lay.initializeDefaults(); lay.setName(f"{cod} {titulo}")
    lay.pageCollection().page(0).setPageSize(QgsLayoutSize(W, H))
    m = QgsLayoutItemMap(lay); lay.addLayoutItem(m); m.attemptSetSceneRect(QRectF(5, 5, 155, 195))
    m.setCrs(p.crs()); m.setFrameEnabled(True); m.setBackgroundColor(QColor("#eef0ee"))
    m.setFollowVisibilityPreset(True); m.setFollowVisibilityPresetName(titulo)
    ex = QgsRectangle(extent or ENT); ex.scale(1.06); m.zoomToExtent(ex)
    gr = QgsLayoutItemMapGrid("Cuadrícula", m); gr.setCrs(QgsCoordinateReferenceSystem("EPSG:4326"))
    paso = 1 if extent is None else 0.5
    gr.setIntervalX(paso); gr.setIntervalY(paso); gr.setStyle(QgsLayoutItemMapGrid.FrameAnnotationsOnly)
    gr.setAnnotationEnabled(True); gr.setAnnotationPrecision(0 if paso == 1 else 1)
    gr.setAnnotationFormat(QgsLayoutItemMapGrid.DecimalWithSuffix)
    for lado in (QgsLayoutItemMapGrid.Left, QgsLayoutItemMapGrid.Right, QgsLayoutItemMapGrid.Top, QgsLayoutItemMapGrid.Bottom):
        gr.setAnnotationPosition(QgsLayoutItemMapGrid.InsideMapFrame, lado)
        gr.setAnnotationDisplay(QgsLayoutItemMapGrid.ShowAll if lado in (QgsLayoutItemMapGrid.Left, QgsLayoutItemMapGrid.Bottom)
                                else QgsLayoutItemMapGrid.HideAll, lado)
    gf = QgsTextFormat(); gf.setFont(QFont(FUENTE)); gf.setSize(6); gf.setColor(QColor("#666666")); gr.setAnnotationTextFormat(gf)
    m.grids().addGrid(gr)
    texto(lay, titulo, 164, 6, 72, 24, 13, True)
    corto = len(titulo) < 31
    texto(lay, sub, 164, 15 if corto else 21, 72, 24, 8.5, color="#4a4f4c")
    le = QgsLayoutItemLegend(lay); le.setLinkedMap(m); le.setAutoUpdateModel(False)
    rt = le.model().rootGroup(); rt.removeAllChildren()
    for l in leyenda:
        rt.addLayer(l)
    lt = QgsLegendStyle
    for est, sz, b in ((lt.Subgroup, 8.5, True), (lt.SymbolLabel, 8, False)):
        f = QFont(FUENTE); f.setBold(b); f.setPointSizeF(sz); le.setStyleFont(est, f)
    le.setTitle(""); le.setWrapString("|"); le.setSymbolWidth(6); lay.addLayoutItem(le)
    le.attemptMove(QgsLayoutPoint(162, 32 if corto else 39)); le.adjustBoxSize()
    n = QgsLayoutItemPicture(lay); lay.addLayoutItem(n)
    n.setPicturePath(":/images/north_arrows/layout_default_north_arrow.svg"); n.attemptSetSceneRect(QRectF(144, 9, 12, 14))
    s = QgsLayoutItemScaleBar(lay); lay.addLayoutItem(s); s.setLinkedMap(m); s.setStyle("Single Box")
    s.setUnits(QgsUnitTypes.DistanceKilometers); s.setUnitLabel("km"); s.setNumberOfSegments(2); s.setNumberOfSegmentsLeft(0)
    s.setUnitsPerSegment(barra); s.setHeight(1.6)
    sf = QgsTextFormat(); sf.setFont(QFont(FUENTE)); sf.setSize(7.5); s.setTextFormat(sf)
    s.update(); s.attemptMove(QgsLayoutPoint(163, 160))
    texto(lay, f"Escala 1:{round(m.scale(), -4):,.0f}".replace(",", " ") + "\nWGS 84 / UTM zona 19S (EPSG:32719)\nFuente: " + fuente
          + "\nElaborado en QGIS", 164, 175, 72, 27, 6.8, color="#4a4f4c")
    p.layoutManager().addLayout(lay)
    ex = QgsLayoutExporter(lay); o = QgsLayoutExporter.ImageExportSettings(); o.dpi = 220
    ok = ex.exportToImage(str(R / f"mapas/{cod}.png"), o); print(cod, ok, round(m.scale()))

fondo = [paises, deps, lago, depa]
SAL, IGN = "RENIPRESS (SUSALUD, 30/11/2026)", "IGN; población HRSL"
composicion("mapa_01_ubicacion", "Ámbito de estudio y altitud", "Las 13 provincias y 110 distritos de Puno, según la altitud de la capital distrital.",
            fondo + [alt, provs, vias], [alt, vias, provs, lago], "INEI, Natural Earth.")
composicion("mapa_02_poblacion", "Concentración de la población", "Densidad de población estimada a partir de 16 788 centros poblados. El color más intenso indica mayor concentración.",
            fondo + [base, provs, calor], [provs, lago], IGN + ", INEI.")
composicion("mapa_03_establecimientos", "Red pública de salud", "486 establecimientos públicos activos, según nivel de atención.",
            fondo + [base, provs_s, red, hosp], [red, provs_s, lago], SAL + ", INEI.")
composicion("mapa_04_cobertura", "Cobertura a 5 km", "Área situada a menos de 5 km, en línea recta, de un establecimiento público.",
            fondo + [base, provs_s, buf, hosp], [buf, hosp, provs_s, lago], SAL + ", INEI.")
composicion("mapa_05_distancia", "Distancia de cada centro poblado", "Distancia en línea recta desde cada centro poblado al establecimiento público más cercano.",
            fondo + [base, provs_s, ccpp], [ccpp, provs_s, lago], "IGN, " + SAL + ".")
composicion("mapa_06_poblacion_lejana", "Población a más de 5 km de un establecimiento", "Porcentaje de la población estimada de cada distrito.",
            fondo + [lejos, provs], [lejos, provs, lago], "IGN, HRSL, " + SAL + ", INEI.")
composicion("mapa_07_pobreza", "Pobreza monetaria por distrito", "Porcentaje de población en situación de pobreza, 2018.",
            fondo + [pobr, provs], [pobr, provs, lago], "INEI, Mapa de Pobreza 2018.")
composicion("mapa_08_prioridad", "Índice de prioridad de intervención", "Combina lejanía, pobreza y vulnerabilidad alimentaria. Se rotulan los 10 distritos con mayor puntaje.",
            fondo + [prio, provs_s], [prio, provs_s, lago], "elaboración propia con datos de INEI, IGN, SUSALUD y CEPLAN.")
composicion("mapa_09_el_collao", "Detalle: provincia de El Collao", "Centros poblados y red pública de salud en Ilave, Pilcuyo, Santa Rosa, Conduriri y Capazo.",
            fondo + [base, provs, ccpp, red, hosp], [red, ccpp, provs, lago], "IGN, " + SAL + ", INEI.", collao, 15)

# Vista inicial del proyecto
p.mapThemeCollection().applyTheme("Índice de prioridad de intervención", raiz, QgsLayerTreeModel(raiz))
v = QgsReferencedRectangle(ENT, p.crs()); p.viewSettings().setDefaultViewExtent(v)
for l in orden:
    raiz.findLayer(l.id()).setExpanded(False)
p.writeEntryBool("Paths", "/Absolute", False)
print("guardado", p.write())
