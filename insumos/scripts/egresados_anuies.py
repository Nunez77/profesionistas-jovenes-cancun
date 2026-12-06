"""Uno · Egresados de técnico superior y licenciatura (ANUIES), Riviera Maya y Cancún, anuarios 2020-2021 a 2025-2026.

Lee los JSON crudos de la consulta del anuario (insumos/anuies, copias de /opt/carreras/raw/anuies del VPS).
Riviera Maya = Playa del Carmen (así nombra la ANUIES a Solidaridad), Tulum y Puerto Morelos; Cancún = Benito Juárez.
Técnico superior y licenciatura = TÉCNICO SUPERIOR + LICENCIATURA UNIVERSITARIA Y TECNOLÓGICA + LICENCIATURA EN
EDUCACIÓN NORMAL (el mismo universo que la pieza de cobertura).

Año de egreso: el anuario de un ciclo sale del cuestionario 911 de INICIO de cursos, que registra los egresados del
ciclo ANTERIOR (formato 911.9A de la SEP, inicio 2018-2019: «Número de egresados en el ciclo escolar 2017-2018»;
copia en insumos/documentacion). Así, el anuario 2025-2026 cuenta a quienes egresaron en el ciclo 2024-2025, que
termina a mediados de 2025.
Uso: python3 -I scripts/egresados_anuies.py
"""
import csv, json, os
AQ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CICLOS = ['2020-2021', '2021-2022', '2022-2023', '2023-2024', '2024-2025', '2025-2026']
REG = {'Riviera Maya': {'Playa del Carmen', 'Tulum', 'Puerto Morelos'}, 'Cancún': {'Benito Juárez'}}
NIV = {'TÉCNICO SUPERIOR': 'Técnico superior', 'LICENCIATURA UNIVERSITARIA Y TECNOLÓGICA': 'Licenciatura universitaria y tecnológica',
       'LICENCIATURA EN EDUCACIÓN NORMAL': 'Licenciatura en educación normal'}
ent = lambda v: int(str(v).replace(',', '') or 0)

filas, mun = [], []
for cy in CICLOS:
    d = json.load(open(os.path.join(AQ, 'insumos', 'anuies', f'anuies_{cy}_p1.json'), encoding='utf-8'))
    assert d['ok'] and not d['meta']['truncated'] and d['meta']['rowCount'] == len(d['rows']), cy
    a0, a1 = map(int, cy.split('-'))
    egreso = f'{a0 - 1}-{a0}'
    for reg, ms in REG.items():
        tot = {'E': 0, 'E_M': 0, 'E_H': 0, 'T': 0}
        for niv, rot in NIV.items():
            for sost in ('PÚBLICO', 'PARTICULAR'):
                rs = [r for r in d['rows'] if r['ENTIDAD'] == 'QUINTANA ROO' and r['MUNICIPIO_CORREGIDO'] in ms
                      and r['NIVEL'] == niv and r['SOSTENIMIENTO'] == sost]
                e = sum(ent(r['E']) for r in rs); em = sum(ent(r['E_M']) for r in rs); eh = sum(ent(r['E_H']) for r in rs)
                t = sum(ent(r['T']) for r in rs)
                assert em + eh == e, (cy, reg, niv, sost, e, em, eh)
                filas.append([cy, egreso, reg, rot, 'Pública' if sost == 'PÚBLICO' else 'Privada', e, em, eh, t])
                for k, v in (('E', e), ('E_M', em), ('E_H', eh), ('T', t)): tot[k] += v
        filas.append([cy, egreso, reg, 'Técnico superior y licenciatura', 'Total', tot['E'], tot['E_M'], tot['E_H'], tot['T']])
        for m in sorted(ms):
            e = sum(ent(r['E']) for r in d['rows'] if r['ENTIDAD'] == 'QUINTANA ROO' and r['MUNICIPIO_CORREGIDO'] == m and r['NIVEL'] in NIV)
            mun.append([cy, egreso, reg, 'Solidaridad' if m == 'Playa del Carmen' else m, e])

os.makedirs(os.path.join(AQ, 'salidas'), exist_ok=True)
with open(os.path.join(AQ, 'salidas', '1_egresados_anuies_ciclo.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f)
    w.writerow(['anuario_ciclo', 'ciclo_de_egreso', 'region', 'nivel', 'sostenimiento', 'egresados', 'egresados_mujeres', 'egresados_hombres', 'titulados'])
    w.writerows(filas)
with open(os.path.join(AQ, 'salidas', '1b_egresados_anuies_municipio.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f)
    w.writerow(['anuario_ciclo', 'ciclo_de_egreso', 'region', 'municipio', 'egresados_tsu_y_licenciatura'])
    w.writerows(mun)
for r in filas:
    if r[4] == 'Total': print(r[0], '→ egreso', r[1], f'{r[2]:13s}', r[5])
