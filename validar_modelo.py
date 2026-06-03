"""Valida a integridade do modelo OLAP gerado pelo etl_enem.py.

Uso: python validar_modelo.py [pasta]   (default: modelo_olap)
Sai com código 1 se encontrar qualquer inconsistência.
"""

import os
import sys

import pandas as pd

OBRIGATORIAS = {
    "DIM_LOCAL", "DIM_AREA", "DIM_ESCOLA", "DIM_DEMOGRAFIA", "DIM_SOCIOECONOMICO",
    "FATO_NOTA", "FATO_PARTICIPANTE", "FATO_PERFIL_UF",
}


def carregar(pasta):
    return {f[:-4]: pd.read_csv(os.path.join(pasta, f), sep=";", decimal=",", encoding="utf-8-sig")
            for f in os.listdir(pasta) if f.endswith(".csv")}


def main(pasta="modelo_olap"):
    t = carregar(pasta)
    erros = []

    faltam = OBRIGATORIAS - set(t)
    if faltam:
        erros.append(f"tabelas faltando: {sorted(faltam)}")

    if not faltam:
        if not t["DIM_LOCAL"].CO_MUNICIPIO.is_unique:
            erros.append("DIM_LOCAL.CO_MUNICIPIO não é único")
        if not t["DIM_AREA"].COD_AREA.is_unique:
            erros.append("DIM_AREA.COD_AREA não é único")
        if not t["DIM_ESCOLA"].SK_ESCOLA.is_unique:
            erros.append("DIM_ESCOLA.SK_ESCOLA não é único")
        if not t["DIM_DEMOGRAFIA"].SK_DEMO.is_unique:
            erros.append("DIM_DEMOGRAFIA.SK_DEMO não é único")
        if not t["DIM_SOCIOECONOMICO"].SK_SOCIO.is_unique:
            erros.append("DIM_SOCIOECONOMICO.SK_SOCIO não é único")

        orfaos = set(t["FATO_NOTA"].CO_MUNICIPIO) - set(t["DIM_LOCAL"].CO_MUNICIPIO)
        if orfaos:
            erros.append(f"FATO_NOTA: {len(orfaos)} municípios órfãos")
        if not set(t["FATO_NOTA"].COD_AREA) <= set(t["DIM_AREA"].COD_AREA):
            erros.append("FATO_NOTA: COD_AREA órfão")
        if not set(t["FATO_NOTA"].SK_ESCOLA) <= set(t["DIM_ESCOLA"].SK_ESCOLA):
            erros.append("FATO_NOTA: SK_ESCOLA órfão")

        orfaos_p = set(t["FATO_PARTICIPANTE"].CO_MUNICIPIO) - set(t["DIM_LOCAL"].CO_MUNICIPIO)
        if orfaos_p:
            erros.append(f"FATO_PARTICIPANTE: {len(orfaos_p)} municípios órfãos")
        if not set(t["FATO_PARTICIPANTE"].SK_DEMO) <= set(t["DIM_DEMOGRAFIA"].SK_DEMO):
            erros.append("FATO_PARTICIPANTE: SK_DEMO órfão")
        if not set(t["FATO_PARTICIPANTE"].SK_SOCIO) <= set(t["DIM_SOCIOECONOMICO"].SK_SOCIO):
            erros.append("FATO_PARTICIPANTE: SK_SOCIO órfão")

        pu = t["FATO_PERFIL_UF"]
        if len(pu) > 27:
            erros.append("FATO_PERFIL_UF com mais de 27 UFs")
        for col in [c for c in pu.columns if c.startswith("pct_")]:
            fora = pu[(pu[col] < 0) | (pu[col] > 100)]
            if len(fora):
                erros.append(f"FATO_PERFIL_UF.{col} fora de [0,100]")

    print(f"== Validação do modelo em '{pasta}' ==")
    for nome in sorted(t):
        print(f"  {nome}: {len(t[nome]):,} linhas")

    if erros:
        print("\nFALHAS:")
        for e in erros:
            print("  -", e)
        sys.exit(1)
    print("\nModelo OK.")


if __name__ == "__main__":
    main(*(sys.argv[1:] or []))
