import subprocess
import sys
import pandas as pd
import pytest

ROOT = __import__("pathlib").Path(__file__).resolve().parents[1]


def _montar_dados(dados):
    dados.mkdir(parents=True, exist_ok=True)
    part = (
        "NU_INSCRICAO;NU_ANO;TP_FAIXA_ETARIA;TP_SEXO;TP_COR_RACA;CO_MUNICIPIO_PROVA;"
        "NO_MUNICIPIO_PROVA;SG_UF_PROVA;Q002;Q007;Q023\n"
        "1;2024;5;F;1;4314902;Porto Alegre;RS;C;B;A\n"
        "2;2024;11;M;3;2611606;Recife;PE;B;A;A\n"
        "3;2024;2;F;2;3550308;São Paulo;SP;E;G;D\n"
    )
    (dados / "PARTICIPANTES_2024.csv").write_text(part, encoding="latin-1")

    res = (
        "NU_SEQUENCIAL;CO_MUNICIPIO_PROVA;NO_MUNICIPIO_PROVA;SG_UF_PROVA;"
        "TP_DEPENDENCIA_ADM_ESC;TP_LOCALIZACAO_ESC;"
        "NU_NOTA_CN;NU_NOTA_CH;NU_NOTA_LC;NU_NOTA_MT;TP_STATUS_REDACAO;NU_NOTA_REDACAO\n"
        "10;4314902;Porto Alegre;RS;4;1;500;510;520;530;1;800\n"
        "11;2611606;Recife;PE;2;1;400;410;420;430;1;600\n"
    )
    (dados / "RESULTADOS_2024.csv").write_text(res, encoding="latin-1")


@pytest.fixture(scope="module")
def modelo(tmp_path_factory):
    base = tmp_path_factory.mktemp("enem")
    dados = base / "DADOS"
    _montar_dados(dados)
    out = base / "modelo"
    subprocess.run(
        [sys.executable, "etl_enem.py", "--dados", str(dados), "--saida", str(out)],
        check=True, cwd=str(ROOT),
    )
    return out


def _csv(out, nome):
    return pd.read_csv(out / nome, sep=";", decimal=",", encoding="utf-8-sig")


def test_fato_participante(modelo):
    fp = _csv(modelo, "FATO_PARTICIPANTE.csv")
    assert len(fp) == 3
    assert set(fp.columns) == {"CO_MUNICIPIO", "SK_DEMO", "SK_SOCIO", "QTD"}
    assert fp["SK_DEMO"].notna().all() and fp["SK_SOCIO"].notna().all()


def test_dim_demografia_socio(modelo):
    dd = _csv(modelo, "DIM_DEMOGRAFIA.csv")
    assert "Feminino" in set(dd.SEXO) and "Masculino" in set(dd.SEXO)
    ds = _csv(modelo, "DIM_SOCIOECONOMICO.csv")
    assert "GRUPO_RENDA" in ds.columns and "RENDA_ORDINAL" in ds.columns


def test_fato_nota_e_escola(modelo):
    fn = _csv(modelo, "FATO_NOTA.csv")
    assert set(fn.COD_AREA) <= {"CN", "CH", "LC", "MT", "RED"}
    assert (fn.NOTA > 0).all()
    assert len(fn) == 10  # 2 participantes presentes x 5 áreas
    de = _csv(modelo, "DIM_ESCOLA.csv")
    assert "Privada" in set(de.REDE) and "Pública" in set(de.REDE)


def test_dim_local_e_area(modelo):
    dl = _csv(modelo, "DIM_LOCAL.csv")
    assert {"CO_MUNICIPIO", "SG_UF", "REGIAO", "TIPO_LOCAL"} <= set(dl.columns)
    assert dl.CO_MUNICIPIO.is_unique
    assert dl[dl.CO_MUNICIPIO == 4314902].iloc[0].TIPO_LOCAL == "Capital"
    da = _csv(modelo, "DIM_AREA.csv")
    assert len(da) == 5


def test_perfil_uf(modelo):
    pu = _csv(modelo, "FATO_PERFIL_UF.csv")
    assert {"SG_UF", "REGIAO", "nota_media_geral", "pct_feminino", "renda_media_ordinal"} <= set(pu.columns)
    assert pu.pct_feminino.between(0, 100).all()
    assert len(pu) <= 27
    # RS: 1 participante feminino -> 100% feminino
    assert pu[pu.SG_UF == "RS"].iloc[0].pct_feminino == 100.0


def test_fk_integridade(modelo):
    fn = _csv(modelo, "FATO_NOTA.csv")
    dl = _csv(modelo, "DIM_LOCAL.csv")
    de = _csv(modelo, "DIM_ESCOLA.csv")
    da = _csv(modelo, "DIM_AREA.csv")
    assert set(fn.CO_MUNICIPIO) <= set(dl.CO_MUNICIPIO)
    assert set(fn.SK_ESCOLA) <= set(de.SK_ESCOLA)
    assert set(fn.COD_AREA) <= set(da.COD_AREA)
