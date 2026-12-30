"""Preprocesa los datos espaciales de Puno y genera un GeoPackage por capas.
Uso: python scripts/01_procesar_datos.py   (desde la raíz del repositorio)
"""
from pathlib import Path
import geopandas as gpd
import pandas as pd

R = Path(__file__).resolve().parents[1]
O, S = R / "datos/originales", R / "datos/procesados"
GPKG = S / "geosalud_puno.gpkg"
UTM = 32719  # WGS 84 / UTM zona 19S
UMBRAL_KM = 5
if GPKG.exists():
    GPKG.unlink()

# 1. Límites distritales (INEI) + indicadores socioeconómicos
dis = gpd.read_file(O / "distritos_puno.gpkg").to_crs(UTM)
dis["geometry"] = dis.make_valid()
dis = dis.rename(columns={"IDDIST": "ubigeo", "PROVINCIA": "provincia", "DISTRITO": "distrito"})
dis = dis[["ubigeo", "provincia", "distrito", "geometry"]]
ind = pd.read_csv(O / "ubigeo_distrito_puno.csv", dtype={"inei": str})
ind = ind.rename(columns={"inei": "ubigeo", "altitude": "altitud", "pct_pobreza_total": "pobreza_pct",
                          "indice_vulnerabilidad_alimentaria": "vuln_alim", "idh_2019": "idh"})
dis = dis.merge(ind[["ubigeo", "altitud", "idh", "pobreza_pct", "vuln_alim"]], on="ubigeo", how="left")
prov = dis[["provincia", "geometry"]].dissolve("provincia").reset_index()
depa = dis.assign(departamento="PUNO")[["departamento", "geometry"]].dissolve("departamento").reset_index()

# 2. Establecimientos de salud activos (RENIPRESS - SUSALUD)
ips = pd.read_csv(O / "renipress_puno.csv", dtype=str)
n0 = len(ips)
lon, lat = pd.to_numeric(ips.lon, errors="coerce"), pd.to_numeric(ips.lat, errors="coerce")
ips = gpd.GeoDataFrame({
    "codigo": ips["codigo_renipress"], "nombre": ips["nombre"].str.strip(),
    "institucion": ips["institucion"], "categoria": ips["categoria"].replace("0", "Sin categoría"),
    "provincia": ips["provincia"], "distrito": ips["distrito"], "ubicacion": ips["ubicacion"]},
    geometry=gpd.points_from_xy(lon, lat), crs=4326)
con = ips[lon.notna().values & lat.notna().values & (lon != 0).values].to_crs(UTM)
dentro = con[con.within(depa.geometry.iloc[0].buffer(1000))].copy()
niveles = {"I-1": "Puesto de salud (I-1, I-2)", "I-2": "Puesto de salud (I-1, I-2)",
           "I-3": "Centro de salud (I-3, I-4)", "I-4": "Centro de salud (I-3, I-4)",
           "II-1": "Hospital (II-1, II-2)", "II-2": "Hospital (II-1, II-2)"}
dentro["nivel"] = dentro["categoria"].map(niveles)
dentro["publico"] = dentro["institucion"].isin(["GOBIERNO REGIONAL", "MINSA"]).astype(int)
red = dentro[(dentro.publico == 1) & dentro.nivel.notna()].copy()
hosp = red[red.nivel.str.startswith("Hospital")].copy()

# 3. Centros poblados (IGN) con población estimada
cp = pd.read_csv(O / "centros_poblados_puno.csv")
cp = gpd.GeoDataFrame(cp[["centro_poblado", "distrito", "provincia", "altitud_m", "poblacion_estimada"]],
                      geometry=gpd.points_from_xy(cp.lon, cp.lat), crs=4326).to_crs(UTM)
cp = gpd.sjoin(cp.drop(columns=["distrito", "provincia"]), dis[["ubigeo", "distrito", "provincia", "geometry"]],
               predicate="within").drop(columns="index_right").reset_index(drop=True)
n_cp = len(cp)

def cercano(pts, dest, km, nom):
    j = gpd.sjoin_nearest(pts[["geometry"]], dest[["nombre", "geometry"]], distance_col="d")
    j = j[~j.index.duplicated()]
    pts[km], pts[nom] = (j["d"] / 1000).round(2), j["nombre"]

cercano(cp, red, "km_establec", "establec_cercano")
cercano(cp, hosp, "km_hospital", "hospital_cercano")

# 4. Indicadores de accesibilidad por distrito
cp["pob_lejos"] = cp.poblacion_estimada.where(cp.km_establec > UMBRAL_KM, 0)
cp["pxkm"] = cp.poblacion_estimada * cp.km_establec
cp["pxkmh"] = cp.poblacion_estimada * cp.km_hospital
a = cp.groupby("ubigeo").agg(n_ccpp=("km_establec", "size"), poblacion=("poblacion_estimada", "sum"),
                             pob_lejos=("pob_lejos", "sum"), pxkm=("pxkm", "sum"), pxkmh=("pxkmh", "sum"))
a["pct_lejos"] = (100 * a.pob_lejos / a.poblacion).round(1)
a["km_medio"] = (a.pxkm / a.poblacion).round(2)
a["km_hosp_medio"] = (a.pxkmh / a.poblacion).round(1)
dis = dis.merge(a.drop(columns=["pxkm", "pxkmh"]).reset_index(), on="ubigeo", how="left")
ne = gpd.sjoin(red[["geometry"]], dis[["ubigeo", "geometry"]], predicate="within").groupby("ubigeo").size()
dis["n_establec"] = dis.ubigeo.map(ne).fillna(0).astype(int)

# 5. Índice de prioridad (0-100): promedio simple de tres componentes normalizados min-max
mm = lambda s: (s - s.min()) / (s.max() - s.min())
dis["prioridad"] = (100 * (mm(dis.pct_lejos) + mm(dis.pobreza_pct) + mm(dis.vuln_alim)) / 3).round(1)
# Amantaní y Anapia (islas) no tienen centros poblados en la fuente del IGN: quedan "sin dato"
dis["puesto"] = dis.prioridad.rank(ascending=False, method="first").astype("Int64")

# 6. Área de influencia de 5 km y capas de contexto
buf = gpd.GeoDataFrame({"radio_km": [UMBRAL_KM]}, geometry=[red.buffer(UMBRAL_KM * 1000).union_all()], crs=UTM)
buf = gpd.clip(buf, depa)
ctx = {k: gpd.read_file(O / "contexto.gpkg", layer=k).to_crs(UTM) for k in ("lago", "vias", "paises", "departamentos")}

capas = {"distritos": dis, "provincias": prov, "departamento": depa, "establecimientos": dentro,
         "red_publica": red, "hospitales": hosp, "cobertura_5km": buf,
         "centros_poblados": cp.drop(columns=["pxkm", "pxkmh", "pob_lejos"]), **ctx}
for k, g in capas.items():
    g.to_file(GPKG, layer=k, driver="GPKG")

dis.drop(columns="geometry").sort_values("puesto").to_csv(S / "indicadores_distritales.csv", index=False, encoding="utf-8-sig")
P = cp.poblacion_estimada.sum()
res = {"distritos": len(dis), "distritos_sin_dato": int(dis.prioridad.isna().sum()), "provincias": len(prov), "renipress_total": n0, "renipress_con_coordenadas": len(con),
       "renipress_dentro_de_puno": len(dentro), "red_publica": len(red), "red_publica_ubicacion_aproximada": int((red.ubicacion != "registro").sum()), "hospitales": len(hosp), "centros_poblados": n_cp,
       "poblacion_estimada": int(P),
       "pct_pob_a_mas_de_5km": round(100 * cp.pob_lejos.sum() / P, 2),
       "pob_a_mas_de_5km": int(cp.pob_lejos.sum()),
       "pct_ccpp_a_mas_de_5km": round(100 * (cp.km_establec > UMBRAL_KM).mean(), 2),
       "ccpp_a_mas_de_5km": int((cp.km_establec > UMBRAL_KM).sum()),
       "pct_pob_hospital_mas_30km": round(100 * cp.poblacion_estimada[cp.km_hospital > 30].sum() / P, 2),
       "pct_area_cubierta_5km": round(100 * buf.area.sum() / depa.area.sum(), 1)}
pd.Series(res).to_csv(S / "resumen.csv", header=["valor"], index_label="indicador", encoding="utf-8-sig")
print(pd.Series(res).to_string())
print(red.nivel.value_counts().to_string())
