"""Converte os CSVs do modelo para o formato brasileiro (separador ';' e decimal ',').

Lê os arquivos gerados pelo etl_enem.py (que usam ',' e '.') e os reescreve no formato
que o Power BI em português lê nativamente, sem precisar ajustar localidade.
Uso: python reformatar_br.py [pasta]   (default: modelo_olap)
"""

import os
import sys

import pandas as pd

GRANDES = {"FATO_NOTA.csv", "FATO_PARTICIPANTE.csv"}


def converter(pasta="modelo_olap"):
    for nome in sorted(os.listdir(pasta)):
        if not nome.endswith(".csv"):
            continue
        origem = os.path.join(pasta, nome)
        destino = origem + ".tmp"
        if nome in GRANDES:
            primeiro = True
            for ch in pd.read_csv(origem, sep=",", encoding="utf-8-sig", chunksize=1_000_000):
                ch.to_csv(destino, sep=";", decimal=",", mode="w" if primeiro else "a",
                          header=primeiro, index=False, encoding="utf-8-sig")
                primeiro = False
        else:
            df = pd.read_csv(origem, sep=",", encoding="utf-8-sig")
            df.to_csv(destino, sep=";", decimal=",", index=False, encoding="utf-8-sig")
        os.replace(destino, origem)
        print(f"  convertido: {nome}")
    print("Concluído (formato BR: ';' e ',').")


if __name__ == "__main__":
    converter(*(sys.argv[1:] or []))
