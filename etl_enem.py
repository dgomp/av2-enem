"""ETL dos microdados ENEM 2024 -> modelo OLAP (esquema constelação).

Lê PARTICIPANTES_2024.csv e RESULTADOS_2024.csv (formato OLTP do INEP, separador ';',
codificação latin-1) em blocos e gera, em `modelo_olap/`, as tabelas:

    DIM_LOCAL, DIM_AREA, DIM_ESCOLA, DIM_DEMOGRAFIA, DIM_SOCIOECONOMICO,
    FATO_NOTA (aluno x área), FATO_PARTICIPANTE (aluno) e FATO_PERFIL_UF (ponte agregada).

Como as duas bases não possuem chave de ligação em comum (LGPD), o cruzamento nota x perfil
é feito no nível geográfico (UF) através da tabela-ponte FATO_PERFIL_UF.

Uso:
    python etl_enem.py                          # base completa em modelo_olap/
    python etl_enem.py --sample 50000 --saida modelo_amostra
"""

import argparse
import os
from collections import defaultdict

import pandas as pd

import enem_ref as ref

NAO_INFO = "Não informado"

# Formato de saída dos CSVs finais: padrão brasileiro (separador ';', decimal ',')
# para o Power BI em pt-BR ler os números decimais corretamente, sem ajuste de localidade.
BR = {"sep": ";", "decimal": ",", "encoding": "utf-8-sig"}

# Colunas usadas de cada base (as demais são ignoradas na leitura)
COLS_PART = ["NU_INSCRICAO", "TP_FAIXA_ETARIA", "TP_SEXO", "TP_COR_RACA",
             "CO_MUNICIPIO_PROVA", "NO_MUNICIPIO_PROVA", "SG_UF_PROVA",
             "Q002", "Q007", "Q023"]

COLS_RES = ["NU_SEQUENCIAL", "CO_MUNICIPIO_PROVA", "NO_MUNICIPIO_PROVA", "SG_UF_PROVA",
            "TP_DEPENDENCIA_ADM_ESC", "TP_LOCALIZACAO_ESC",
            "NU_NOTA_CN", "NU_NOTA_CH", "NU_NOTA_LC", "NU_NOTA_MT", "NU_NOTA_REDACAO"]

NOTA_COL = {"CN": "NU_NOTA_CN", "CH": "NU_NOTA_CH", "LC": "NU_NOTA_LC",
            "MT": "NU_NOTA_MT", "RED": "NU_NOTA_REDACAO"}

# Mapeamentos rótulo -> chave do acumulador de UF
_RACAS = [("Branca", "n_branca"), ("Preta", "n_preta"), ("Parda", "n_parda"),
          ("Amarela", "n_amarela"), ("Indígena", "n_indigena")]
_GRUPOS_ET = [("Até 17", "n_ate17"), ("18-24", "n_18_24"),
              ("25-30", "n_25_30"), ("31+", "n_31mais")]
_GRUPOS_RENDA = [("Sem renda", "n_renda_sem"), ("Baixa", "n_renda_baixa"),
                 ("Média", "n_renda_media"), ("Alta", "n_renda_alta")]


# --------------------------------------------------------------------------
# PARTICIPANTES
# --------------------------------------------------------------------------

def _acumular_uf_part(agg, ch):
    for uf, sub in ch.groupby("SG_UF"):
        a = agg[uf]
        a["n_part"] += len(sub)
        a["n_fem"] += int((sub["SEXO"] == "Feminino").sum())
        for rotulo, key in _RACAS:
            a[key] += int((sub["COR_RACA"] == rotulo).sum())
        for rotulo, key in _GRUPOS_ET:
            a[key] += int((sub["GRUPO_ETARIO"] == rotulo).sum())
        for rotulo, key in _GRUPOS_RENDA:
            a[key] += int((sub["GRUPO_RENDA"] == rotulo).sum())
        ord_ = pd.to_numeric(sub["RENDA_ORDINAL"], errors="coerce").dropna()
        a["soma_renda_ord"] += float(ord_.sum())
        a["n_renda_resp"] += int(ord_.count())


def processar_participantes(path, saida, chunksize, sample):
    municipios = {}
    combos_demo, combos_socio = set(), set()
    agg_uf = defaultdict(lambda: defaultdict(float))
    fato_tmp = os.path.join(saida, "_part_tmp.csv")
    primeiro, lidos = True, 0

    for ch in pd.read_csv(path, sep=";", encoding="latin-1", dtype=str,
                          usecols=lambda c: c in COLS_PART,
                          chunksize=chunksize, na_values=[""]):
        if sample is not None:
            ch = ch.head(max(0, sample - lidos))
            lidos += len(ch)
        ch = ch.dropna(subset=["CO_MUNICIPIO_PROVA", "TP_SEXO"])
        if len(ch) == 0:
            if sample is not None and lidos >= sample:
                break
            continue

        ch["CO_MUNICIPIO"] = ch["CO_MUNICIPIO_PROVA"].astype(float).astype(int)
        ch["SG_UF"] = ch["SG_UF_PROVA"]
        ch["SEXO"] = ch["TP_SEXO"].map(ref.label_sexo)
        ch["COR_RACA"] = ch["TP_COR_RACA"].map(ref.label_cor_raca)
        ch["FAIXA_ETARIA"] = ch["TP_FAIXA_ETARIA"].map(ref.label_faixa_etaria)
        ch["GRUPO_ETARIO"] = ch["TP_FAIXA_ETARIA"].map(ref.grupo_etario)
        ch["FAIXA_RENDA"] = ch["Q007"].map(ref.label_renda)
        ch["GRUPO_RENDA"] = ch["Q007"].map(ref.grupo_renda)
        ch["RENDA_ORDINAL"] = ch["Q007"].map(ref.renda_ordinal)
        ch["ESCOLARIDADE_MAE"] = ch["Q002"].map(ref.label_escolaridade)
        ch["TIPO_ESCOLA_EM"] = ch["Q023"].map(ref.label_tipo_escola)

        cat_cols = ["SEXO", "COR_RACA", "FAIXA_ETARIA", "GRUPO_ETARIO",
                    "FAIXA_RENDA", "GRUPO_RENDA", "ESCOLARIDADE_MAE", "TIPO_ESCOLA_EM"]
        ch[cat_cols] = ch[cat_cols].fillna(NAO_INFO)

        for cod, nome in zip(ch["CO_MUNICIPIO"], ch["NO_MUNICIPIO_PROVA"]):
            municipios.setdefault(int(cod), nome if isinstance(nome, str) else "")

        combos_demo.update(map(tuple, ch[["SEXO", "COR_RACA", "FAIXA_ETARIA", "GRUPO_ETARIO"]].values))
        combos_socio.update(map(tuple, ch[["FAIXA_RENDA", "GRUPO_RENDA", "ESCOLARIDADE_MAE", "TIPO_ESCOLA_EM"]].values))

        _acumular_uf_part(agg_uf, ch)

        cols_fato = ["CO_MUNICIPIO", "SEXO", "COR_RACA", "FAIXA_ETARIA", "GRUPO_ETARIO",
                     "FAIXA_RENDA", "GRUPO_RENDA", "ESCOLARIDADE_MAE", "TIPO_ESCOLA_EM"]
        ch[cols_fato].to_csv(fato_tmp, mode="w" if primeiro else "a",
                             header=primeiro, index=False, encoding="utf-8")
        primeiro = False
        if sample is not None and lidos >= sample:
            break

    return municipios, combos_demo, combos_socio, agg_uf, fato_tmp


def finalizar_dimensoes_part(combos_demo, combos_socio, fato_tmp, saida):
    dim_demo = pd.DataFrame(sorted(combos_demo),
                            columns=["SEXO", "COR_RACA", "FAIXA_ETARIA", "GRUPO_ETARIO"])
    dim_demo.insert(0, "SK_DEMO", range(1, len(dim_demo) + 1))

    dim_socio = pd.DataFrame(sorted(combos_socio),
                             columns=["FAIXA_RENDA", "GRUPO_RENDA", "ESCOLARIDADE_MAE", "TIPO_ESCOLA_EM"])
    dim_socio.insert(0, "SK_SOCIO", range(1, len(dim_socio) + 1))
    dim_socio["RENDA_ORDINAL"] = dim_socio["FAIXA_RENDA"].map(ref.renda_ordinal_from_label)

    dim_demo.to_csv(os.path.join(saida, "DIM_DEMOGRAFIA.csv"), index=False, **BR)
    dim_socio.to_csv(os.path.join(saida, "DIM_SOCIOECONOMICO.csv"), index=False, **BR)

    out = os.path.join(saida, "FATO_PARTICIPANTE.csv")
    primeiro = True
    for ch in pd.read_csv(fato_tmp, chunksize=500_000):
        ch = ch.merge(dim_demo, on=["SEXO", "COR_RACA", "FAIXA_ETARIA", "GRUPO_ETARIO"], how="left")
        ch = ch.merge(dim_socio[["SK_SOCIO", "FAIXA_RENDA", "GRUPO_RENDA", "ESCOLARIDADE_MAE", "TIPO_ESCOLA_EM"]],
                      on=["FAIXA_RENDA", "GRUPO_RENDA", "ESCOLARIDADE_MAE", "TIPO_ESCOLA_EM"], how="left")
        ch["QTD"] = 1
        ch[["CO_MUNICIPIO", "SK_DEMO", "SK_SOCIO", "QTD"]].to_csv(
            out, mode="w" if primeiro else "a", header=primeiro, index=False, **BR)
        primeiro = False
    os.remove(fato_tmp)
    return dim_demo, dim_socio


# --------------------------------------------------------------------------
# RESULTADOS
# --------------------------------------------------------------------------

def _acumular_uf_nota(agg, ch):
    for uf, sub in ch.groupby("SG_UF"):
        a = agg[uf]
        for area, col in NOTA_COL.items():
            v = sub[col]
            valid = v[v > 0]
            a[f"soma_nota_{area}"] += float(valid.sum())
            a[f"n_nota_{area}"] += int(valid.count())


def processar_resultados(path, saida, chunksize, sample):
    municipios = {}
    combos_escola = set()
    agg_uf = defaultdict(lambda: defaultdict(float))
    fato_tmp = os.path.join(saida, "_nota_tmp.csv")
    primeiro, lidos = True, 0

    for ch in pd.read_csv(path, sep=";", encoding="latin-1", dtype=str,
                          usecols=lambda c: c in COLS_RES,
                          chunksize=chunksize, na_values=[""]):
        if sample is not None:
            ch = ch.head(max(0, sample - lidos))
            lidos += len(ch)
        ch = ch.dropna(subset=["CO_MUNICIPIO_PROVA"])
        if len(ch) == 0:
            if sample is not None and lidos >= sample:
                break
            continue

        ch["CO_MUNICIPIO"] = ch["CO_MUNICIPIO_PROVA"].astype(float).astype(int)
        ch["SG_UF"] = ch["SG_UF_PROVA"]
        ch["DEPENDENCIA"] = ch["TP_DEPENDENCIA_ADM_ESC"].map(ref.label_dependencia)
        ch["REDE"] = ch["TP_DEPENDENCIA_ADM_ESC"].map(ref.rede)
        ch["LOCALIZACAO"] = ch["TP_LOCALIZACAO_ESC"].map(ref.label_localizacao)
        for col in NOTA_COL.values():
            ch[col] = pd.to_numeric(ch[col], errors="coerce")

        for cod, nome in zip(ch["CO_MUNICIPIO"], ch["NO_MUNICIPIO_PROVA"]):
            municipios.setdefault(int(cod), nome if isinstance(nome, str) else "")

        combos_escola.update(map(tuple, ch[["REDE", "DEPENDENCIA", "LOCALIZACAO"]].values))
        _acumular_uf_nota(agg_uf, ch)

        long = ch.melt(id_vars=["CO_MUNICIPIO", "REDE", "DEPENDENCIA", "LOCALIZACAO"],
                       value_vars=list(NOTA_COL.values()), var_name="col", value_name="NOTA")
        inv = {v: k for k, v in NOTA_COL.items()}
        long["COD_AREA"] = long["col"].map(inv)
        long = long[long["NOTA"] > 0].drop(columns="col")
        long.to_csv(fato_tmp, mode="w" if primeiro else "a",
                    header=primeiro, index=False, encoding="utf-8")
        primeiro = False
        if sample is not None and lidos >= sample:
            break

    return municipios, combos_escola, agg_uf, fato_tmp


def finalizar_resultados(combos_escola, fato_tmp, saida):
    dim_esc = pd.DataFrame(sorted(combos_escola), columns=["REDE", "DEPENDENCIA", "LOCALIZACAO"])
    dim_esc.insert(0, "SK_ESCOLA", range(1, len(dim_esc) + 1))
    dim_esc.to_csv(os.path.join(saida, "DIM_ESCOLA.csv"), index=False, **BR)

    out = os.path.join(saida, "FATO_NOTA.csv")
    primeiro = True
    for ch in pd.read_csv(fato_tmp, chunksize=1_000_000):
        ch = ch.merge(dim_esc, on=["REDE", "DEPENDENCIA", "LOCALIZACAO"], how="left")
        ch[["CO_MUNICIPIO", "SK_ESCOLA", "COD_AREA", "NOTA"]].to_csv(
            out, mode="w" if primeiro else "a", header=primeiro, index=False, **BR)
        primeiro = False
    os.remove(fato_tmp)
    return dim_esc


# --------------------------------------------------------------------------
# DIM_LOCAL, DIM_AREA, FATO_PERFIL_UF
# --------------------------------------------------------------------------

def montar_dim_local_e_area(municipios, saida):
    ref.montar_dim_local(municipios.keys(), nomes=municipios).to_csv(
        os.path.join(saida, "DIM_LOCAL.csv"), index=False, **BR)
    pd.DataFrame([{"COD_AREA": k, "NOME_AREA": v} for k, v in ref.AREAS.items()]).to_csv(
        os.path.join(saida, "DIM_AREA.csv"), index=False, **BR)


def montar_perfil_uf(agg_part, agg_nota, saida):
    rows = []
    ufs = set(agg_part) | set(agg_nota)
    for uf in sorted(u for u in ufs if u):
        p = agg_part.get(uf, {})
        n = agg_nota.get(uf, {})
        npart = p.get("n_part", 0) or 1

        def pct(key):
            return round(100 * p.get(key, 0) / npart, 2)

        def media_area(a):
            cnt = n.get(f"n_nota_{a}", 0)
            return round(n.get(f"soma_nota_{a}", 0) / cnt, 2) if cnt else None

        medias = {a: media_area(a) for a in ["CN", "CH", "LC", "MT", "RED"]}
        validas = [m for m in medias.values() if m is not None]
        n_renda_resp = p.get("n_renda_resp", 0) or 1

        rows.append({
            "SG_UF": uf,
            "REGIAO": ref.regiao_from_uf(uf),
            "qtd_participantes": int(p.get("n_part", 0)),
            "nota_media_CN": medias["CN"], "nota_media_CH": medias["CH"],
            "nota_media_LC": medias["LC"], "nota_media_MT": medias["MT"],
            "nota_media_RED": medias["RED"],
            "nota_media_geral": round(sum(validas) / len(validas), 2) if validas else None,
            "pct_feminino": pct("n_fem"),
            "pct_masculino": round(100 - pct("n_fem"), 2),
            "pct_branca": pct("n_branca"), "pct_preta": pct("n_preta"),
            "pct_parda": pct("n_parda"), "pct_amarela": pct("n_amarela"),
            "pct_indigena": pct("n_indigena"),
            "pct_ate17": pct("n_ate17"), "pct_18_24": pct("n_18_24"),
            "pct_25_30": pct("n_25_30"), "pct_31mais": pct("n_31mais"),
            "pct_renda_sem": pct("n_renda_sem"), "pct_renda_baixa": pct("n_renda_baixa"),
            "pct_renda_media": pct("n_renda_media"), "pct_renda_alta": pct("n_renda_alta"),
            "renda_media_ordinal": round(p.get("soma_renda_ord", 0) / n_renda_resp, 2),
        })
    pd.DataFrame(rows).to_csv(os.path.join(saida, "FATO_PERFIL_UF.csv"),
                              index=False, **BR)


# --------------------------------------------------------------------------
# Orquestração
# --------------------------------------------------------------------------

def main():
    ap = argparse.ArgumentParser(description="ETL ENEM 2024 -> modelo OLAP")
    ap.add_argument("--dados", default="data/DADOS")
    ap.add_argument("--saida", default="modelo_olap")
    ap.add_argument("--sample", type=int, default=None)
    ap.add_argument("--chunksize", type=int, default=200_000)
    a = ap.parse_args()
    os.makedirs(a.saida, exist_ok=True)

    print(">> PARTICIPANTES_2024 ...")
    p_path = os.path.join(a.dados, "PARTICIPANTES_2024.csv")
    mun_p, cd, cs, agg_part, fato_p = processar_participantes(p_path, a.saida, a.chunksize, a.sample)
    finalizar_dimensoes_part(cd, cs, fato_p, a.saida)

    print(">> RESULTADOS_2024 ...")
    r_path = os.path.join(a.dados, "RESULTADOS_2024.csv")
    mun_r, ce, agg_nota, fato_r = processar_resultados(r_path, a.saida, a.chunksize, a.sample)
    finalizar_resultados(ce, fato_r, a.saida)

    print(">> Dimensões geográficas e ponte por UF ...")
    municipios = {**mun_r, **mun_p}  # PARTICIPANTES costuma ter o nome do município
    montar_dim_local_e_area(municipios, a.saida)
    montar_perfil_uf(agg_part, agg_nota, a.saida)

    print(">> Concluído. Arquivos em:", a.saida)
    for f in sorted(os.listdir(a.saida)):
        if f.endswith(".csv"):
            n = sum(1 for _ in open(os.path.join(a.saida, f), encoding="utf-8-sig")) - 1
            print(f"   {f}: {n:,} linhas")


if __name__ == "__main__":
    main()
