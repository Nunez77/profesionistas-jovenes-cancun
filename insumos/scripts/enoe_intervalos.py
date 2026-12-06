"""Dos (intervalos) · Intervalos de confianza al 90 % con el diseño muestral de la ENOE, y serie anual con T1-T3.

Mismo universo que scripts/enoe_profesionistas.py: profesionistas de 25 a 34 años (r_def 0; c_res 1 o 3; cs_p13_1 7
a 9; eda 25 a 34), Cancún (cd_a 41) y país. Indicadores (razones de totales ponderados):
  desocupación   desocupados (clase2 2) / PEA (clase1 1)
  informalidad   ocupados con emp_ppal 1 / ocupados (clase2 1)
  fuera de directivos y profesionistas   ocupados con p3 en divisiones 3 a 9 / ocupados con p3 en 1 a 9 (sin 9999)
  ... sin división 3   ocupados con p3 en divisiones 4 a 9 / el mismo denominador (6-dic-2026)
  ingreso mediano real   mediana ponderada de ingocup en pesos del 3T-2026 (ocupados con ing7c 1 a 5 e ingocup > 0;
                 valor inferior en empates, como enoe_profesionistas.py); intervalo de Woodruff: se estima con el
                 diseño el error de la proporción de casos con ingreso menor o igual a la mediana, p, y el intervalo
                 son los cuantiles ponderados 0.5 - t*ee(p) y 0.5 + t*ee(p) (6-dic-2026)

DISEÑO. Estrato = est_d (2019T1-2020T1, ENOE) o est_d_tri (2020T3 en adelante, ENOE^N), con la versión antepuesta
para no mezclar claves de los dos diseños; conglomerado = upm. La clave upm se conserva de un trimestre a otro, pero el
INEGI renumeró los estratos (est_d_tri) varias veces entre 2024T2 y 2026T3; por eso, en el año, una UPM es un solo
conglomerado y lleva un solo estrato, el del último trimestre del año en que aparece (las viviendas del panel se
repiten de un trimestre a otro: así la varianza no las cuenta como independientes). Factor = fac / fac_tri del trimestre; el año junta sus trimestres (la escala no
cambia una razón).
VARIANZA. Linealización de Taylor de la razón R = Y/X: z_i = w_i (y_i - R x_i) / X; var(R) = sum_h n_h/(n_h - 1)
sum_c (z_hc - zbar_h)^2, con conglomerados con reemplazo en el primer paso (la aproximación usual, la del INEGI en sus
estimaciones de precisión). Todas las UPM del estrato entran, también las que no tienen casos del dominio (z = 0), para
que el dominio (Cancún, los profesionistas jóvenes) se estime como subpoblación. Estrato con una sola UPM: se centra en
la media general (lonely PSU «adjust»). Grados de libertad = UPM - estratos en los estratos con casos del dominio;
intervalo = R +/- t(0.95, gl) * ee. Efecto de diseño = var(R) / var de muestreo aleatorio simple con los mismos casos.
DIFERENCIA 2019-2026: ee = raíz(ee_2019^2 + ee_2026^2), como muestras independientes (siete años separan los dos
paneles), gl = el menor de los dos.

Salidas: salidas/2h_intervalos_90_anual.csv, salidas/2i_diferencia_2019_2026.csv, salidas/2j_serie_anual_t1_t3.csv,
salidas/2k_ingreso_mediano_intervalo_90.csv
Uso: .venv/bin/python -I scripts/enoe_intervalos.py
"""
import os, sys
import numpy as np
import pandas as pd
from scipy import stats

AQ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(AQ, 'scripts'))
import enoe_profesionistas as E  # noqa: E402

E.SDEM |= {'upm', 'est_d', 'est_d_tri'}
IND = ['desocupacion', 'informalidad', 'fuera_dir_prof', 'fuera_dir_prof_sin_div3']


def wcuantil(v, w, q):
    o = np.argsort(v, kind='stable'); v, w = np.asarray(v)[o], np.asarray(w)[o]
    cw = np.cumsum(w)
    return float(v[min(np.searchsorted(cw, q * cw[-1]), len(v) - 1)])
AREAS = ['Cancún', 'Nacional']


def var_razon(d, y, x):
    """R, ee, gl, casos, deff y estratos de una UPM, para la razón sum(w y)/sum(w x) con el diseño de d."""
    w = d['w'].to_numpy(); yv = d[y].to_numpy(float); xv = d[x].to_numpy(float)
    X = (w * xv).sum(); R = (w * yv).sum() / X
    z = w * (yv - R * xv) / X
    psu = pd.DataFrame({'h': d['estrato'].to_numpy(), 'c': d['upm_k'].to_numpy(), 'z': z, 'dom': xv > 0})
    g = psu.groupby(['h', 'c'], sort=False).agg(z=('z', 'sum'), dom=('dom', 'any')).reset_index()
    est_dom = set(g.loc[g['dom'], 'h'])
    g = g[g['h'].isin(est_dom)]
    zbar_all = g['z'].mean()
    nh = g.groupby('h')['z'].transform('size')
    zbar_h = g.groupby('h')['z'].transform('mean')
    dev = np.where(nh > 1, g['z'] - zbar_h, g['z'] - zbar_all)
    fac = np.where(nh > 1, nh / (nh - 1), 1.0)
    v = float((fac * dev ** 2).sum())
    n = int((xv > 0).sum())
    v_mas = R * (1 - R) / n if n else np.nan
    return {'pct': 100 * R, 'ee_pp': 100 * v ** 0.5, 'gl': int(len(g) - g['h'].nunique()), 'casos': n,
            'upm': int(len(g)), 'estratos': int(g['h'].nunique()), 'estratos_con_una_upm': int((g.groupby('h').size() == 1).sum()),
            'deff': v / v_mas if v_mas else np.nan}


def main():
    T = E.inpc(); F = {p: T['2026T3'] / v for p, v in T.items()}
    por_anio = {}      # (año) -> lista de dataframes (todas las filas del trimestre, con las variables del cálculo)
    jovenes = {}       # (año, área) -> lista de (g, f_real, trimestre) para la serie T1-T3 con E.resume
    for p, f in E.PERIODOS:
        s, _ = E.carga(p, f)
        era = 'enoe' if p <= '2020T1' else 'enoen'
        est = s['est_d'] if era == 'enoe' else s['est_d_tri']
        assert est.notna().all() and s['upm'].notna().all(), f'{p}: estrato o upm vacíos'
        s['estrato'] = era + ':' + est.astype(str)
        s['upm_k'] = s['upm'].astype(str)
        joven = (s['r_def'].eq(0) & s['c_res'].isin([1, 3]) & s['cs_p13_1'].isin([7, 8, 9]) & s['eda'].between(25, 34))
        ocu = s['clase2'].eq(1)
        p3ok = ocu & s['p3'].fillna('').str.fullmatch(r'[1-9]\d{3}') & s['p3'].ne('9999')
        div = pd.to_numeric(s['p3'].str[:1], errors='coerce')
        out = pd.DataFrame({'w': s['w'], 'estrato': s['estrato'], 'upm_k': s['upm_k'], 'trim': int(p[-1])})
        for area in AREAS:
            dom = joven & (s['cd_a'].eq(E.CD_CANCUN) if area == 'Cancún' else True)
            out[f'{area}_desocupacion_y'] = (dom & s['clase2'].eq(2)).astype(np.int8)
            out[f'{area}_desocupacion_x'] = (dom & s['clase1'].eq(1)).astype(np.int8)
            out[f'{area}_informalidad_y'] = (dom & ocu & s['emp_ppal'].eq(1)).astype(np.int8)
            out[f'{area}_informalidad_x'] = (dom & ocu).astype(np.int8)
            out[f'{area}_fuera_dir_prof_y'] = (dom & p3ok & div.between(3, 9)).astype(np.int8)
            out[f'{area}_fuera_dir_prof_x'] = (dom & p3ok).astype(np.int8)
            out[f'{area}_fuera_dir_prof_sin_div3_y'] = (dom & p3ok & div.between(4, 9)).astype(np.int8)
            out[f'{area}_fuera_dir_prof_sin_div3_x'] = (dom & p3ok).astype(np.int8)
            ci = dom & ocu & s['ing7c'].between(1, 5) & s['ingocup'].gt(0)
            out[f'{area}_ing_x'] = ci.astype(np.int8)
            out[f'{area}_ing_v'] = np.where(ci, s['ingocup'] * F[p], np.nan)
            jovenes.setdefault((p[:4], area), []).append((s[dom], F[p], int(p[-1])))
        por_anio.setdefault(p[:4], []).append(out)
        print(p, 'estratos', s['estrato'].nunique(), 'upm', s['upm_k'].nunique(), flush=True)

    filas = []
    for a, outs in sorted(por_anio.items()):
        d_all = pd.concat(outs, ignore_index=True)
        for conj, d in (('todos los trimestres', d_all), ('trimestres 1 a 3', d_all[d_all['trim'] <= 3])):
            nq = d['trim'].nunique()
            d = d.assign(estrato=d.groupby('upm_k')['estrato'].transform('last'))   # filas en orden de trimestre
            for area in AREAS:
                for k in IND:
                    r = var_razon(d, f'{area}_{k}_y', f'{area}_{k}_x')
                    t = stats.t.ppf(0.95, r['gl'])
                    sup = r['casos'] < E.MIN
                    filas.append({'anio': a, 'conjunto': conj, 'trimestres': nq, 'area': area, 'indicador': k,
                                  'casos': r['casos'], 'pct': None if sup else round(r['pct'], 1),
                                  'ee_pp': None if sup else round(r['ee_pp'], 2),
                                  'li90': None if sup else round(r['pct'] - t * r['ee_pp'], 1),
                                  'ls90': None if sup else round(r['pct'] + t * r['ee_pp'], 1),
                                  'cv_pct': None if sup or not r['pct'] else round(100 * r['ee_pp'] / r['pct'], 1),
                                  'gl': r['gl'], 't_095': round(t, 3), 'upm': r['upm'], 'estratos': r['estratos'],
                                  'estratos_con_una_upm': r['estratos_con_una_upm'], 'deff': round(r['deff'], 2),
                                  '_pct': r['pct'], '_ee': r['ee_pp']})
    ing = []
    for a, outs in sorted(por_anio.items()):
        d_all = pd.concat(outs, ignore_index=True)
        for conj, d in (('todos los trimestres', d_all), ('trimestres 1 a 3', d_all[d_all['trim'] <= 3])):
            d = d.assign(estrato=d.groupby('upm_k')['estrato'].transform('last'))
            for area in AREAS:
                x = d[f'{area}_ing_x'].eq(1)
                n = int(x.sum())
                med = E.wmedian(d.loc[x, f'{area}_ing_v'], d.loc[x, 'w'])
                d['_y'] = (x & d[f'{area}_ing_v'].le(med)).astype(np.int8)
                r = var_razon(d, '_y', f'{area}_ing_x')
                t = stats.t.ppf(0.95, r['gl'])
                ee_p = r['ee_pp'] / 100
                sup = n < E.MIN
                ing.append({'anio': a, 'conjunto': conj, 'trimestres': d['trim'].nunique(), 'area': area,
                            'casos_con_ingreso': n, 'mediana_real_2026t3': None if sup else round(med),
                            'li90': None if sup else round(wcuantil(d.loc[x, f'{area}_ing_v'], d.loc[x, 'w'], 0.5 - t * ee_p)),
                            'ls90': None if sup else round(wcuantil(d.loc[x, f'{area}_ing_v'], d.loc[x, 'w'], 0.5 + t * ee_p)),
                            'p_menor_o_igual_mediana_pct': round(r['pct'], 2), 'ee_p_pp': round(r['ee_pp'], 2), 'gl': r['gl']})
    pd.DataFrame(ing).to_csv(os.path.join(E.SAL, '2k_ingreso_mediano_intervalo_90.csv'), index=False)

    ic = pd.DataFrame(filas)
    ic.drop(columns=['_pct', '_ee']).to_csv(os.path.join(E.SAL, '2h_intervalos_90_anual.csv'), index=False)

    dif = []
    for conj in ('todos los trimestres', 'trimestres 1 a 3'):
        for area in AREAS:
            for k in IND:
                a19 = ic[(ic.anio == '2019') & (ic.conjunto == conj) & (ic.area == area) & (ic.indicador == k)].iloc[0]
                a26 = ic[(ic.anio == '2026') & (ic.conjunto == conj) & (ic.area == area) & (ic.indicador == k)].iloc[0]
                dd = a26['_pct'] - a19['_pct']; ee = (a19['_ee'] ** 2 + a26['_ee'] ** 2) ** 0.5
                gl = min(a19['gl'], a26['gl']); t = stats.t.ppf(0.95, gl)
                li, ls = dd - t * ee, dd + t * ee
                dif.append({'conjunto': conj, 'area': area, 'indicador': k, 'trimestres_2019': a19['trimestres'],
                            'trimestres_2026': a26['trimestres'], 'pct_2019': round(a19['_pct'], 1), 'pct_2026': round(a26['_pct'], 1),
                            'diferencia_pp': round(dd, 1), 'ee_pp': round(ee, 2), 'li90': round(li, 1), 'ls90': round(ls, 1),
                            'gl': gl, 'cero_fuera_del_intervalo': bool(li > 0 or ls < 0),
                            'intervalos_anuales_se_traslapan': bool(not (a19['ls90'] < a26['li90'] or a26['ls90'] < a19['li90']))})
    pd.DataFrame(dif).to_csv(os.path.join(E.SAL, '2i_diferencia_2019_2026.csv'), index=False)

    anual = []
    for (a, area), gs in sorted(jovenes.items()):
        gs = [(g, fr) for g, fr, t in gs if t <= 3]
        n = len(gs)
        g = pd.concat([g.assign(f_real=fr) for g, fr in gs]); g = g.assign(w=g['w'] / n)
        r = E.resume(g, 1.0)
        ci = g['clase2'].eq(1) & g['ing7c'].between(1, 5) & g['ingocup'].gt(0)
        r.pop('ingreso_mensual_mediano_nominal', None)
        r['ingreso_mensual_mediano_real_2026t3'] = (round(E.wmedian(g.loc[ci, 'ingocup'] * g.loc[ci, 'f_real'], g.loc[ci, 'w']))
                                                    if r['casos_con_ingreso'] >= E.MIN else None)
        anual.append({'anio': a, 'trimestres': n, 'area': area, **r})
    pd.DataFrame(anual).to_csv(os.path.join(E.SAL, '2j_serie_anual_t1_t3.csv'), index=False)
    print(pd.DataFrame(dif).to_string(index=False))


if __name__ == '__main__':
    main()
