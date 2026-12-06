"""Dos y cuatro · ENOE (INEGI), profesionistas, Cancún y país, por trimestre 2019T1-2026T3 (sin 2020T2).

Lee los zip trimestrales de insumos/enoe tal como los publica el INEGI (sellados en insumos/SHA256SUMS.txt).

UNIVERSO «profesionistas de 25 a 34 años»: residentes con entrevista completa (r_def = 0; c_res 1 o 3), 25 a 34 años
cumplidos (eda), último nivel aprobado licenciatura o profesional, maestría o doctorado (cs_p13_1 = 7, 8 o 9). Es el
mismo criterio de nivel de la pieza educacion-superior-riviera-maya. La ENOE no separa el técnico superior
universitario de la carrera técnica con bachillerato (cs_p13_1 = 6), así que el TSU no entra.
CANCÚN: ciudad autorrepresentada cd_a = 41 (se comprueba que todas sus filas son de la entidad 23). PAÍS: toda la
muestra. La ENOE no es representativa para los municipios de la Riviera Maya.
FACTOR: fac (2019T1-2020T1) o fac_tri (2020T3 en adelante). 2020T2 no tiene ENOE (el INEGI levantó la ETOE por teléfono).

INDICADORES (cada uno con sus casos de muestra; con menos de 30 casos el valor se suprime):
  desocupación      desocupados (clase2 = 2) / PEA (clase1 = 1)
  informalidad      ocupados con empleo informal (emp_ppal = 1) / ocupados (clase2 = 1)
  fuera de directivos y profesionistas
                    ocupados cuya ocupación (p3, SINCO, en el COE1) está en las divisiones 3 a 9 / ocupados con p3
                    en las divisiones 1 a 9. Divisiones 1 (funcionarios, directores y jefes) y 2 (profesionistas y
                    técnicos) quedan fuera del numerador; 9999 («ocupaciones no especificadas») queda fuera de todo.
                    (Antes se llamó «no piden título»; renombrado el 5-dic-2026.) Las nueve divisiones son las mismas
                    en el SINCO 2011 y en el SINCO 2019, y la equivalencia del INEGI no pasa ningún código de una
                    división a otra (scripts/enoe_sinco2011.py). La división 2 incluye técnicos.
  ingreso mediano   ingocup de los ocupados con ing7c 1 a 5 e ingocup > 0 (sin imputar rangos), mediana ponderada
                    (valor inferior en empates, como la pieza hermana), en pesos del tercer trimestre de 2026: cada
                    ingocup por INPC(2026T3) / INPC(trimestre), con el INPC trimestral = promedio de sus tres meses.

Uso: .venv/bin/python -I scripts/enoe_profesionistas.py
"""
import csv, io, os, re, sys, zipfile
import numpy as np
import pandas as pd

AQ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENOE = os.path.join(AQ, 'insumos', 'enoe')
SAL = os.path.join(AQ, 'salidas')
MIN = 30
CD_CANCUN = 41
# Grupos unitarios del SINCO 2011 (tablas comparativas del INEGI, hoja SINCO-CIUO) y del SINCO 2019 (PDF del INEGI,
# pp. 63-340), armados por scripts/sinco_codigos.py. Sólo sirven para saber qué versión usa cada trimestre.
import json
SINCO = json.load(open(os.path.join(AQ, 'salidas', 'sinco_codigos_2011_2019.json')))

PERIODOS = []
for a in range(2019, 2027):
    for t in range(1, 5):
        if (a, t) == (2020, 2) or (a, t) > (2026, 3):
            continue
        if a == 2019 or (a, t) == (2020, 1):
            f = f'{a}trim{t}_csv.zip'
        elif a <= 2022:
            f = f'enoe_n_{a}_trim{t}_csv.zip'
        else:
            f = f'enoe_{a}_trim{t}_csv.zip'
        PERIODOS.append((f'{a}T{t}', f))

LLAVE = ['cd_a', 'ent', 'con', 'v_sel', 'n_hog', 'h_mud', 'n_ren', 'tipo', 'mes_cal', 'ca']
RENOMBRA = {'cve_ent': 'ent', 'cve_mun': 'mun', 'cve_loc': 'loc', 'cve_ageb': 'ageb'}
SDEM = set(LLAVE) | {'r_def', 'c_res', 'eda', 'cs_p13_1', 'cs_p14_c', 'clase1', 'clase2', 'emp_ppal', 'ing7c', 'ingocup',
                     'hrsocup', 'fac', 'fac_tri', 'pos_ocu', 'sex'}
COE1 = set(LLAVE) | {'p3'}
CAMPO = {'01': 'Educación', '02': 'Artes y humanidades', '03': 'Ciencias sociales y derecho', '04': 'Administración y negocios',
         '05': 'Ciencias naturales, matemáticas y estadística', '06': 'Tecnologías de la información y la comunicación',
         '07': 'Ingeniería, manufactura y construcción', '08': 'Agronomía y veterinaria', '09': 'Ciencias de la salud',
         '10': 'Servicios', '99': 'No especificado'}


def nombre(c):
    c = c.strip().lstrip('﻿').replace('ï»¿', '').lower()
    return RENOMBRA.get(c, c)


def lee(z, patron, quiero):
    f = [n for n in z.namelist() if re.search(patron, os.path.basename(n).lower())]
    assert len(f) == 1, (patron, f)
    d = pd.read_csv(z.open(f[0]), encoding='latin-1', dtype=str, usecols=lambda c: nombre(c) in quiero, low_memory=False)
    d.columns = [nombre(c) for c in d.columns]
    for c in d.columns:
        d[c] = d[c].str.strip().replace('', np.nan)
    return d, f[0]


def num(s):
    return pd.to_numeric(s, errors='coerce')


def wmedian(x, w):
    o = np.argsort(x, kind='stable'); x, w = np.asarray(x)[o], np.asarray(w)[o]
    cw = np.cumsum(w)
    return float(x[np.searchsorted(cw, cw[-1] / 2)])


def inpc():
    z = zipfile.ZipFile(os.path.join(AQ, 'insumos', 'inpc', 'conjunto_de_datos_inpc_indicador_mensual_csv.zip'))
    i = pd.read_csv(io.BytesIO(z.read('conjunto_de_datos/conjunto_de_datos_inpc_mensual.csv')), dtype=str)
    i = i[i['CONCEPTO'].str.endswith('Precios al Consumidor (INPC)')]
    M = {(int(f[6:10]), int(f[3:5])): float(v) for f, v in zip(i['FECHA'], i['VALOR'])}
    T = {}
    for p, _ in PERIODOS:
        a, t = int(p[:4]), int(p[-1])
        ms = [(a, 3 * t - 2), (a, 3 * t - 1), (a, 3 * t)]
        assert all(m in M for m in ms), f'falta INPC de {p}'
        T[p] = sum(M[m] for m in ms) / 3
    return T


def carga(p, f):
    z = zipfile.ZipFile(os.path.join(ENOE, f))
    s, fs = lee(z, r'sdemt\d+\.csv$', SDEM)
    c, fc = lee(z, r'coe1t\d+\.csv$', COE1)
    w = 'fac_tri' if 'fac_tri' in s.columns else 'fac'
    s['w'] = num(s[w])
    for col in ['r_def', 'c_res', 'eda', 'cs_p13_1', 'clase1', 'clase2', 'emp_ppal', 'ing7c', 'ingocup', 'hrsocup', 'pos_ocu', 'cd_a', 'ent']:
        s[col] = num(s[col])
    s['cs_p14_c'] = s['cs_p14_c'].where(~s['cs_p14_c'].fillna('').str.fullmatch(r'\d+'), s['cs_p14_c'].str.zfill(6))
    llave = [k for k in LLAVE if k in s.columns and k in c.columns]
    for k in llave:
        s[k] = num(s[k]).astype('Int64'); c[k] = num(c[k]).astype('Int64')
    dup = c.duplicated(llave).sum()
    assert dup == 0, f'{p}: {dup} llaves repetidas en COE1'
    s = s.merge(c[llave + ['p3']], on=llave, how='left', validate='m:1')
    s['periodo'] = p
    s['factor'] = w
    can = s['cd_a'].eq(CD_CANCUN)
    assert s.loc[can, 'ent'].eq(23).all(), f'{p}: cd_a 41 con entidad distinta de 23'
    ocu = s['clase2'].eq(1)
    sin_p3 = (ocu & s['p3'].isna()).sum()
    # Qué SINCO usa el trimestre: casos de ocupados con un código que sólo existe en una de las dos versiones
    codigos = s.loc[ocu & s['p3'].fillna('').str.fullmatch(r'\d{4}') & s['p3'].ne('9999'), 'p3']
    s11, s19 = set(SINCO['sinco2011']), set(SINCO['sinco2019'])
    return s, {'periodo': p, 'zip': f, 'sdem': os.path.basename(fs), 'coe1': os.path.basename(fc), 'factor': w,
               'llave_union': '+'.join(llave), 'filas_sdem': len(s), 'filas_coe1': len(c),
               'ocupados_sin_p3_en_coe1': int(sin_p3), 'casos_cancun': int(can.sum()),
               'casos_ocupados_codigo_solo_sinco2011': int(codigos.isin(s11 - s19).sum()),
               'casos_ocupados_codigo_solo_sinco2019': int(codigos.isin(s19 - s11).sum()),
               'casos_ocupados_codigo_en_ninguna': int((~codigos.isin(s11 | s19)).sum()),
               'casos_ocupados_con_codigo': len(codigos)}


def resume(g, f_real):
    w = g['w']
    pea = g['clase1'].eq(1); des = g['clase2'].eq(2); ocu = g['clase2'].eq(1)
    inf = ocu & g['emp_ppal'].eq(1)
    div = pd.to_numeric(g['p3'].str[:1], errors='coerce')
    p3ok = ocu & g['p3'].fillna('').str.fullmatch(r'[1-9]\d{3}') & g['p3'].ne('9999')
    fuera = p3ok & div.between(3, 9)
    ci = ocu & g['ing7c'].between(1, 5) & g['ingocup'].gt(0)
    r = {'casos_poblacion': len(g), 'poblacion': round(w.sum()),
         'casos_pea': int(pea.sum()), 'casos_ocupados': int(ocu.sum()),
         'casos_ocupados_con_ocupacion': int(p3ok.sum()), 'casos_con_ingreso': int(ci.sum())}
    sup = lambda n, v: v if n >= MIN else None
    r['tasa_desocupacion_pct'] = sup(r['casos_pea'], round(100 * w[des].sum() / w[pea].sum(), 1) if w[pea].sum() else None)
    r['tasa_informalidad_pct'] = sup(r['casos_ocupados'], round(100 * w[inf].sum() / w[ocu].sum(), 1) if w[ocu].sum() else None)
    r['pct_ocupaciones_fuera_de_directivos_y_profesionistas'] = sup(r['casos_ocupados_con_ocupacion'],
                                                      round(100 * w[fuera].sum() / w[p3ok].sum(), 1) if w[p3ok].sum() else None)
    if ci.sum():
        med = wmedian(g.loc[ci, 'ingocup'], w[ci])
        r['ingreso_mensual_mediano_nominal'] = sup(r['casos_con_ingreso'], round(med))
        r['ingreso_mensual_mediano_real_2026t3'] = sup(r['casos_con_ingreso'], round(med * f_real))
    else:
        r['ingreso_mensual_mediano_nominal'] = r['ingreso_mensual_mediano_real_2026t3'] = None
    return r


def main():
    T = inpc(); F = {p: T['2026T3'] / v for p, v in T.items()}
    filas, meta, anual = [], [], []
    controles = {}
    guarda = []  # para el punto cuatro: Cancún, licenciatura o más, 15 a 98 años, 2024T4-2026T3
    por_anio = {}
    for p, f in PERIODOS:
        s, m = carga(p, f)
        meta.append(m)
        base = s['r_def'].eq(0) & s['c_res'].isin([1, 3])
        prof = base & s['cs_p13_1'].isin([7, 8, 9])
        joven = prof & s['eda'].between(25, 34)
        for area, msk in (('Cancún', s['cd_a'].eq(CD_CANCUN)), ('Nacional', pd.Series(True, index=s.index))):
            g = s[joven & msk]
            filas.append({'periodo': p, 'area': area, **resume(g, F[p])})
            por_anio.setdefault((p[:4], area), []).append(g.assign(w=g['w'], f_real=F[p]))
        # Control nacional, toda la población de 15 años y más (para cotejar con lo que publica el INEGI)
        n15 = base & s['eda'].between(15, 98)
        g = s[n15]; w = g['w']
        controles[p] = {'desocupacion_15ymas_pct': round(100 * w[g['clase2'].eq(2)].sum() / w[g['clase1'].eq(1)].sum(), 2),
                        'informalidad_til1_15ymas_pct': round(100 * w[g['clase2'].eq(1) & g['emp_ppal'].eq(1)].sum() / w[g['clase2'].eq(1)].sum(), 2)}
        if p >= '2024T4':
            guarda.append(s[prof & s['eda'].between(15, 98) & s['cd_a'].eq(CD_CANCUN)])
        print(p, f, m['factor'], 'Cancún 25-34 prof.:', int((joven & s['cd_a'].eq(CD_CANCUN)).sum()), 'casos', flush=True)

    # Anual: los trimestres del año juntos, factor dividido entre el número de trimestres (2020: tres; 2026: tres)
    for (a, area), gs in sorted(por_anio.items()):
        g = pd.concat(gs); n = len(gs)
        g = g.assign(w=g['w'] / n)
        r = resume(g, 1.0)
        # la mediana real anual se calcula sobre el ingreso ya deflactado de cada trimestre
        ci = g['clase2'].eq(1) & g['ing7c'].between(1, 5) & g['ingocup'].gt(0)
        r['ingreso_mensual_mediano_nominal'] = None
        r['ingreso_mensual_mediano_real_2026t3'] = round(wmedian((g.loc[ci, 'ingocup'] * g.loc[ci, 'f_real']), g.loc[ci, 'w'])) if r['casos_con_ingreso'] >= MIN else None
        anual.append({'anio': a, 'trimestres': n, 'area': area, **r})

    os.makedirs(SAL, exist_ok=True)
    pd.DataFrame(filas).to_csv(os.path.join(SAL, '2_enoe_profesionistas_25_34_trimestral.csv'), index=False)
    pd.DataFrame(anual).drop(columns=['ingreso_mensual_mediano_nominal']).to_csv(os.path.join(SAL, '2b_enoe_profesionistas_25_34_anual.csv'), index=False)
    pd.DataFrame(meta).to_csv(os.path.join(SAL, '2c_enoe_archivos_y_union.csv'), index=False)
    pd.DataFrame([{'periodo': p, 'inpc_promedio_trimestre': round(T[p], 6), 'factor_a_2026t3': round(F[p], 6)} for p, _ in PERIODOS]).to_csv(
        os.path.join(SAL, '2d_inpc_trimestral.csv'), index=False)
    pd.DataFrame([{'periodo': p, **v} for p, v in controles.items()]).to_csv(os.path.join(SAL, 'control_enoe_nacional_15ymas.csv'), index=False)

    # Cuatro · de dónde sale el 14.5 %: Cancún, licenciatura o más, 15 a 98 años, 2024T4-2026T3 (promedio de 8 trimestres)
    d = pd.concat(guarda)
    assert d['periodo'].nunique() == 8
    d['campo'] = d['cs_p14_c'].str[:2].fillna('99').map(CAMPO).fillna('No especificado')
    out = []
    for campo, g in [('TOTAL', d)] + sorted(d.groupby('campo'), key=lambda x: x[0]):
        for univ, ocu in (('todos los ocupados', g['clase2'].eq(1)), ('ocupados con 30 h o más', g['clase2'].eq(1) & g['hrsocup'].ge(30))):
            w = g['w'][ocu]; inf = g['emp_ppal'][ocu].eq(1)
            out.append({'campo': campo, 'universo': univ, 'casos_ocupados': int(ocu.sum()), 'casos_informales': int(inf.sum()),
                        'ocupados_prom_8t': round(w.sum() / 8), 'informales_prom_8t': round(w[inf].sum() / 8),
                        'tasa_informalidad_pct': round(100 * w[inf].sum() / w.sum(), 1) if w.sum() else None})
    pd.DataFrame(out).to_csv(os.path.join(SAL, '4_informalidad_cancun_campo_2024t4_2026t3.csv'), index=False)
    ed = d[(d['campo'] == 'Educación') & d['clase2'].eq(1)]
    pos = {1: 'Subordinado y remunerado', 2: 'Empleador', 3: 'Cuenta propia', 4: 'Sin pago', 5: 'No especificado'}
    det = []
    for univ, msk in (('todos los ocupados', pd.Series(True, index=ed.index)), ('ocupados con 30 h o más', ed['hrsocup'].ge(30))):
        g = ed[msk]
        for k, h in g.groupby(g['pos_ocu'].map(pos).fillna('Sin dato')):
            inf = h['emp_ppal'].eq(1)
            det.append({'universo': univ, 'posicion_en_la_ocupacion': k, 'casos_ocupados': len(h), 'casos_informales': int(inf.sum()),
                        'ocupados_prom_8t': round(h['w'].sum() / 8), 'informales_prom_8t': round(h.loc[inf, 'w'].sum() / 8)})
    pd.DataFrame(det).to_csv(os.path.join(SAL, '4b_informalidad_educacion_cancun_posicion.csv'), index=False)
    print('listo')


if __name__ == '__main__':
    main()
