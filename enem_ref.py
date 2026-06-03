"""Tabelas de referência e decodificação dos microdados ENEM 2024.

Funções puras (sem I/O), usadas pelo ETL para transformar os códigos crus do INEP
em rótulos legíveis e em atributos derivados (região, capital/interior, grupos de
renda e faixa etária). Valores extraídos do dicionário oficial dos microdados.
"""

import pandas as pd

# --- Geografia -------------------------------------------------------------

# Código IBGE da UF (2 primeiros dígitos do código do município) -> sigla
_COD_UF = {
    11: "RO", 12: "AC", 13: "AM", 14: "RR", 15: "PA", 16: "AP", 17: "TO",
    21: "MA", 22: "PI", 23: "CE", 24: "RN", 25: "PB", 26: "PE", 27: "AL",
    28: "SE", 29: "BA",
    31: "MG", 32: "ES", 33: "RJ", 35: "SP",
    41: "PR", 42: "SC", 43: "RS",
    50: "MS", 51: "MT", 52: "GO", 53: "DF",
}

_UF_NOME = {
    "RO": "Rondônia", "AC": "Acre", "AM": "Amazonas", "RR": "Roraima",
    "PA": "Pará", "AP": "Amapá", "TO": "Tocantins", "MA": "Maranhão",
    "PI": "Piauí", "CE": "Ceará", "RN": "Rio Grande do Norte", "PB": "Paraíba",
    "PE": "Pernambuco", "AL": "Alagoas", "SE": "Sergipe", "BA": "Bahia",
    "MG": "Minas Gerais", "ES": "Espírito Santo", "RJ": "Rio de Janeiro",
    "SP": "São Paulo", "PR": "Paraná", "SC": "Santa Catarina",
    "RS": "Rio Grande do Sul", "MS": "Mato Grosso do Sul", "MT": "Mato Grosso",
    "GO": "Goiás", "DF": "Distrito Federal",
}

_REGIAO = {
    "Norte": {"RO", "AC", "AM", "RR", "PA", "AP", "TO"},
    "Nordeste": {"MA", "PI", "CE", "RN", "PB", "PE", "AL", "SE", "BA"},
    "Centro-Oeste": {"MS", "MT", "GO", "DF"},
    "Sudeste": {"MG", "ES", "RJ", "SP"},
    "Sul": {"PR", "SC", "RS"},
}

# Códigos IBGE (7 dígitos) das 27 capitais
_CAPITAIS = {
    1100205,  # Porto Velho/RO
    1200401,  # Rio Branco/AC
    1302603,  # Manaus/AM
    1400100,  # Boa Vista/RR
    1501402,  # Belém/PA
    1600303,  # Macapá/AP
    1721000,  # Palmas/TO
    2111300,  # São Luís/MA
    2211001,  # Teresina/PI
    2304400,  # Fortaleza/CE
    2408102,  # Natal/RN
    2507507,  # João Pessoa/PB
    2611606,  # Recife/PE
    2704302,  # Maceió/AL
    2800308,  # Aracaju/SE
    2927408,  # Salvador/BA
    3106200,  # Belo Horizonte/MG
    3205309,  # Vitória/ES
    3304557,  # Rio de Janeiro/RJ
    3550308,  # São Paulo/SP
    4106902,  # Curitiba/PR
    4205407,  # Florianópolis/SC
    4314902,  # Porto Alegre/RS
    5002704,  # Campo Grande/MS
    5103403,  # Cuiabá/MT
    5208707,  # Goiânia/GO
    5300108,  # Brasília/DF
}

# --- Rótulos categóricos ---------------------------------------------------

_COR_RACA = {
    0: "Não declarado", 1: "Branca", 2: "Preta", 3: "Parda",
    4: "Amarela", 5: "Indígena", 6: "Não dispõe da informação",
}

_FAIXA_ETARIA = {
    1: "Menor de 17 anos", 2: "17 anos", 3: "18 anos", 4: "19 anos",
    5: "20 anos", 6: "21 anos", 7: "22 anos", 8: "23 anos", 9: "24 anos",
    10: "25 anos", 11: "Entre 26 e 30 anos", 12: "Entre 31 e 35 anos",
    13: "Entre 36 e 40 anos", 14: "Entre 41 e 45 anos", 15: "Entre 46 e 50 anos",
    16: "Entre 51 e 55 anos", 17: "Entre 56 e 60 anos", 18: "Entre 61 e 65 anos",
    19: "Entre 66 e 70 anos", 20: "Maior de 70 anos",
}

_RENDA = {  # Q007,  renda mensal da família
    "A": "Nenhuma Renda",
    "B": "Até R$ 1.412,00",
    "C": "De R$ 1.412,01 até R$ 2.118,00",
    "D": "De R$ 2.118,01 até R$ 2.824,00",
    "E": "De R$ 2.824,01 até R$ 3.530,00",
    "F": "De R$ 3.530,01 até R$ 4.236,00",
    "G": "De R$ 4.236,01 até R$ 5.648,00",
    "H": "De R$ 5.648,01 até R$ 7.060,00",
    "I": "De R$ 7.060,01 até R$ 8.472,00",
    "J": "De R$ 8.472,01 até R$ 9.884,00",
    "K": "De R$ 9.884,01 até R$ 11.296,00",
    "L": "De R$ 11.296,01 até R$ 12.708,00",
    "M": "De R$ 12.708,01 até R$ 14.120,00",
    "N": "De R$ 14.120,01 até R$ 16.944,00",
    "O": "De R$ 16.944,01 até R$ 21.180,00",
    "P": "De R$ 21.180,01 até R$ 28.240,00",
    "Q": "Acima de R$ 28.240,00",
}

# Q001/Q002,  escolaridade do pai/mãe
_ESCOLARIDADE = {
    "A": "Nunca estudou",
    "B": "Não completou o Ensino Fundamental I (4ª série/5º ano)",
    "C": "Completou o Fundamental I, mas não o Fundamental II (8ª série/9º ano)",
    "D": "Completou o Ensino Fundamental, mas não o Ensino Médio",
    "E": "Completou o Ensino Médio, mas não a Faculdade",
    "F": "Completou a Faculdade, mas não a Pós-graduação",
    "G": "Completou a Pós-graduação",
    "H": "Não sei",
}

# Q023,  tipo de escola no Ensino Médio
_TIPO_ESCOLA = {
    "A": "Somente em escola pública",
    "B": "Parte pública, parte privada sem bolsa integral",
    "C": "Parte pública, parte privada com bolsa integral",
    "D": "Somente em escola privada sem bolsa integral",
    "E": "Somente em escola privada com bolsa integral",
    "F": "Não frequentei escola de Ensino Médio",
}

_DEPENDENCIA = {1: "Federal", 2: "Estadual", 3: "Municipal", 4: "Privada"}
_LOCALIZACAO = {1: "Urbana", 2: "Rural"}

# Áreas de conhecimento (chave do FATO_NOTA / DIM_AREA)
AREAS = {
    "CN": "Ciências da Natureza",
    "CH": "Ciências Humanas",
    "LC": "Linguagens e Códigos",
    "MT": "Matemática",
    "RED": "Redação",
}


# --- Funções de decodificação ---------------------------------------------

def _to_int(x):
    """Converte para int aceitando str/float; retorna None se não der."""
    try:
        if x is None or (isinstance(x, float) and x != x):  # NaN
            return None
        return int(float(str(x).strip()))
    except (TypeError, ValueError):
        return None


def uf_sigla_from_municipio(cod):
    c = _to_int(cod)
    return _COD_UF.get(int(str(c)[:2])) if c is not None else None


def uf_nome(sigla):
    return _UF_NOME.get(sigla)


def regiao_from_uf(sigla):
    for reg, ufs in _REGIAO.items():
        if sigla in ufs:
            return reg
    return None


def tipo_local(cod):
    c = _to_int(cod)
    return "Capital" if c in _CAPITAIS else "Interior"


def label_sexo(s):
    return {"M": "Masculino", "F": "Feminino"}.get(s)


def label_cor_raca(c):
    i = _to_int(c)
    return _COR_RACA.get(i, "Não declarado") if i is not None else "Não declarado"


def label_faixa_etaria(f):
    return _FAIXA_ETARIA.get(_to_int(f))


def grupo_etario(f):
    f = _to_int(f)
    if f is None:
        return None
    if f <= 2:
        return "Até 17"
    if f <= 9:
        return "18-24"
    if f <= 11:
        return "25-30"
    return "31+"


def label_renda(q):
    return _RENDA.get(q)


def renda_ordinal(q):
    return ord(q) - ord("A") if q in _RENDA else None


_RENDA_LABEL_ORD = {v: (ord(k) - ord("A")) for k, v in _RENDA.items()}


def renda_ordinal_from_label(label):
    return _RENDA_LABEL_ORD.get(label)


def grupo_renda(q):
    if q == "A":
        return "Sem renda"
    if q in ("B", "C"):
        return "Baixa"
    if q in ("D", "E", "F", "G"):
        return "Média"
    if q in _RENDA:  # H..Q
        return "Alta"
    return None


def label_dependencia(d):
    return _DEPENDENCIA.get(_to_int(d), "Não informado")


def rede(d):
    i = _to_int(d)
    if i == 4:
        return "Privada"
    if i in (1, 2, 3):
        return "Pública"
    return "Não informado"


def label_localizacao(l):
    return _LOCALIZACAO.get(_to_int(l), "Não informado")


def label_escolaridade(q):
    return _ESCOLARIDADE.get(q)


def label_tipo_escola(q):
    return _TIPO_ESCOLA.get(q)


# --- Montagem de dimensão geográfica ---------------------------------------

def montar_dim_local(codigos_municipio, nomes=None):
    """Monta DIM_LOCAL a partir de um iterável de códigos de município.

    nomes: dict opcional {cod_int: nome_municipio}.
    """
    nomes = nomes or {}
    vistos = set()
    for c in codigos_municipio:
        i = _to_int(c)
        if i is not None:
            vistos.add(i)
    rows = []
    for cod in sorted(vistos):
        uf = uf_sigla_from_municipio(cod)
        rows.append({
            "CO_MUNICIPIO": cod,
            "NO_MUNICIPIO": nomes.get(cod, ""),
            "SG_UF": uf,
            "NO_UF": uf_nome(uf),
            "REGIAO": regiao_from_uf(uf),
            "TIPO_LOCAL": tipo_local(cod),
        })
    return pd.DataFrame(
        rows,
        columns=["CO_MUNICIPIO", "NO_MUNICIPIO", "SG_UF", "NO_UF", "REGIAO", "TIPO_LOCAL"],
    )
