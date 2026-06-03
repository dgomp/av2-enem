import pandas as pd
import enem_ref as ref


def test_uf_from_municipio():
    assert ref.uf_sigla_from_municipio(4314902) == "RS"   # Porto Alegre
    assert ref.uf_sigla_from_municipio(2611606) == "PE"   # Recife
    assert ref.uf_sigla_from_municipio("3550308") == "SP"  # São Paulo (aceita str)


def test_regiao_from_uf():
    assert ref.regiao_from_uf("RS") == "Sul"
    assert ref.regiao_from_uf("PE") == "Nordeste"
    assert ref.regiao_from_uf("DF") == "Centro-Oeste"
    assert ref.regiao_from_uf("AM") == "Norte"
    assert ref.regiao_from_uf("SP") == "Sudeste"


def test_tipo_local_capital():
    assert ref.tipo_local(3550308) == "Capital"   # São Paulo
    assert ref.tipo_local(4314902) == "Capital"   # Porto Alegre
    assert ref.tipo_local(4318903) == "Interior"  # São Luiz Gonzaga/RS


def test_label_sexo_raca():
    assert ref.label_sexo("M") == "Masculino"
    assert ref.label_sexo("F") == "Feminino"
    assert ref.label_cor_raca(1) == "Branca"
    assert ref.label_cor_raca(3) == "Parda"
    assert ref.label_cor_raca(0) == "Não declarado"


def test_faixa_etaria_e_grupo():
    assert ref.label_faixa_etaria(2) == "17 anos"
    assert ref.grupo_etario(1) == "Até 17"
    assert ref.grupo_etario(2) == "Até 17"      # 17 anos
    assert ref.grupo_etario(5) == "18-24"       # 20 anos
    assert ref.grupo_etario(10) == "25-30"      # 25 anos
    assert ref.grupo_etario(12) == "31+"        # 31-35


def test_renda_q007():
    assert ref.label_renda("A") == "Nenhuma Renda"
    assert ref.renda_ordinal("A") == 0
    assert ref.renda_ordinal("Q") == 16
    assert ref.grupo_renda("A") == "Sem renda"
    assert ref.grupo_renda("B") == "Baixa"
    assert ref.grupo_renda("C") == "Baixa"
    assert ref.grupo_renda("D") == "Média"
    assert ref.grupo_renda("G") == "Média"
    assert ref.grupo_renda("H") == "Alta"
    assert ref.grupo_renda("Q") == "Alta"


def test_dependencia_rede():
    assert ref.label_dependencia(1) == "Federal"
    assert ref.label_dependencia(4) == "Privada"
    assert ref.rede(1) == "Pública"
    assert ref.rede(4) == "Privada"
    assert ref.rede(None) == "Não informado"


def test_localizacao_esc():
    assert ref.label_localizacao(1) == "Urbana"
    assert ref.label_localizacao(2) == "Rural"
    assert ref.label_localizacao(None) == "Não informado"


def test_escolaridade_mae_q002():
    assert ref.label_escolaridade("A").lower().startswith("nunca")
    assert "pós-graduação" in ref.label_escolaridade("G").lower()


def test_tipo_escola_em_q023():
    assert "pública" in ref.label_tipo_escola("A").lower()
    assert "privada" in ref.label_tipo_escola("D").lower()


def test_montar_dim_local():
    df = ref.montar_dim_local([4314902, 4318903, 2611606])
    row = df[df.CO_MUNICIPIO == 4314902].iloc[0]
    assert row.SG_UF == "RS" and row.REGIAO == "Sul" and row.TIPO_LOCAL == "Capital"
    assert set(df.columns) == {"CO_MUNICIPIO", "NO_MUNICIPIO", "SG_UF", "NO_UF", "REGIAO", "TIPO_LOCAL"}
    assert df.CO_MUNICIPIO.is_unique


def test_areas_constante():
    assert ref.AREAS["RED"] == "Redação"
    assert set(ref.AREAS) == {"CN", "CH", "LC", "MT", "RED"}
