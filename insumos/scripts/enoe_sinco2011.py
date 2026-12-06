"""Dos (revisión) · «Ocupaciones fuera de directivos y profesionistas» con la serie entera en SINCO 2011.

Mismo universo, factores y supresión que scripts/enoe_profesionistas.py (profesionistas de 25 a 34 años, Cancún = cd_a 41
y país; menos de 30 casos se suprime). Reusa su lectura de los zip.

CAMBIO DE CLASIFICACIÓN. La ENOE codifica la ocupación (p3) con el SINCO 2011 hasta 2021T2 y con el SINCO 2019 desde
2021T3 (INEGI, «Actualización de clasificaciones y nuevas preguntas en la ENOEN, tercer trimestre de 2021»). Aquí se
comprueba con los microdatos: por trimestre, casos de ocupados con un código que sólo existe en el SINCO 2019.

RECODIFICACIÓN. Desde 2021T3, cada p3 del SINCO 2019 pasa a su código del SINCO 2011 con la «Tabla de equivalencia
SINCO 2011-2019» del INEGI (anexo del SINCO 2019, pp. 357-403), leída del PDF por /opt/carreras/scripts/
ia_exposicion_cancun.py con sus correcciones manuales documentadas (copia y sha256 en insumos/sinco_equivalencia/).
Si un código 2019 corresponde a varios 2011, todos están en la misma división (se comprueba). Los seis residuales
nuevos de 2019 sin equivalente 2011 (5299, 7199, 7299, 7399, 7599, 9599, «otros … no clasificados») se quedan en su
división. 9999 («no especificadas») queda fuera, como antes.

INDICADORES (sobre ocupados con p3 válido, divisiones 1 a 9):
  fuera_dir_prof_original   divisiones 3 a 9 con el código tal como viene (el indicador ya entregado, renombrado)
  fuera_dir_prof_sinco2011  divisiones 3 a 9 con toda la serie en SINCO 2011
  fuera_dir_prof_aux_sinco2011  variante sin la división 3 (trabajadores auxiliares en actividades administrativas):
                            divisiones 4 a 9, mismo denominador, SINCO 2011

Uso: .venv/bin/python -I scripts/enoe_sinco2011.py
"""
import os, sys
import pandas as pd

AQ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(AQ, 'scripts'))
import enoe_profesionistas as E  # noqa: E402

EQ = pd.read_csv(os.path.join(AQ, 'insumos', 'sinco_equivalencia', 'ia_cruce_sinco2019_ciuo08.csv'), dtype=str)
A2011 = {}
for c19, c11 in zip(EQ['sinco2019'], EQ['sinco2011'].fillna('')):
    cands = [x for x in c11.split('|') if x]
    divs = {x[0] for x in cands}
    assert len(divs) <= 1 and (not divs or divs == {c19[0]}), (c19, c11)
    A2011[c19] = cands[0] if cands else c19      # residual sin equivalente: conserva su división
S19 = set(EQ['sinco2019'])
S11 = set(E.SINCO['sinco2011'])
CAMBIO = '2021T3'


def indicadores(g):
    w = g['w']
    ocu = g['clase2'].eq(1)
    ok = ocu & g['p3'].fillna('').str.fullmatch(r'[1-9]\d{3}') & g['p3'].ne('9999')
    d0 = pd.to_numeric(g['p3'].str[:1], errors='coerce')
    d1 = pd.to_numeric(g['p3_11'].str[:1], errors='coerce')
    n = int(ok.sum()); den = w[ok].sum()
    pct = lambda m: round(100 * w[ok & m].sum() / den, 1) if n >= E.MIN and den else None
    return {'casos_ocupados_con_ocupacion': n,
            'pct_fuera_dir_prof_original': pct(d0.between(3, 9)),
            'pct_fuera_dir_prof_sinco2011': pct(d1.between(3, 9)),
            'pct_fuera_dir_prof_aux_sinco2011': pct(d1.between(4, 9)),
            'casos_division_cambia_al_recodificar': int((ok & d0.ne(d1)).sum())}


def main():
    trim, anual, ver = [], [], []
    por_anio = {}
    for p, f in E.PERIODOS:
        s, _ = E.carga(p, f)
        base = s['r_def'].eq(0) & s['c_res'].isin([1, 3]) & s['cs_p13_1'].isin([7, 8, 9]) & s['eda'].between(25, 34)
        ocu = s['clase2'].eq(1)
        cod = s['p3'].fillna('')
        valido = ocu & cod.str.fullmatch(r'\d{4}') & cod.ne('9999')
        if p >= CAMBIO:
            s['p3_11'] = cod.map(lambda c: A2011.get(c, c))
        else:
            s['p3_11'] = s['p3']
        ver.append({'periodo': p, 'version_que_se_supone': 'SINCO 2019' if p >= CAMBIO else 'SINCO 2011',
                    'casos_ocupados_con_codigo': int(valido.sum()),
                    'casos_codigo_solo_en_sinco2019': int((valido & cod.isin(S19 - S11)).sum()),
                    'casos_codigo_fuera_de_la_tabla_2019': int((valido & ~cod.isin(S19)).sum()) if p >= CAMBIO else None,
                    'casos_codigo_recodificado_distinto': int((valido & s['p3_11'].ne(s['p3'])).sum()),
                    'casos_division_distinta_tras_recodificar': int((valido & s['p3_11'].str[:1].ne(cod.str[:1])).sum())})
        for area, msk in (('Cancún', s['cd_a'].eq(E.CD_CANCUN)), ('Nacional', pd.Series(True, index=s.index))):
            g = s[base & msk]
            trim.append({'periodo': p, 'area': area, **indicadores(g)})
            por_anio.setdefault((p[:4], area), []).append(g)
        print(p, ver[-1], flush=True)
    for (a, area), gs in sorted(por_anio.items()):
        n = len(gs); g = pd.concat(gs); g = g.assign(w=g['w'] / n)
        anual.append({'anio': a, 'trimestres': n, 'area': area, **indicadores(g)})
    pd.DataFrame(trim).to_csv(os.path.join(E.SAL, '2e_fuera_dir_prof_sinco2011_trimestral.csv'), index=False)
    pd.DataFrame(anual).to_csv(os.path.join(E.SAL, '2f_fuera_dir_prof_sinco2011_anual.csv'), index=False)
    pd.DataFrame(ver).to_csv(os.path.join(E.SAL, '2g_sinco_version_por_trimestre.csv'), index=False)


if __name__ == '__main__':
    main()
