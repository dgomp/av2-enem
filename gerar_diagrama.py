"""Gera o diagrama do modelo OLAP (esquema constelação) em diagrama_modelo.png."""

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

# Definição das tabelas: (x, y, largura, altura, título, linhas, cor)
FATO = "#2E5A88"
DIM = "#3C8C5A"
PONTE = "#A8541E"
TXT = "white"

TABELAS = {
    "DIM_LOCAL": (0.5, 7.4, 3.0, 1.5, "DIM_LOCAL  (conformada)",
                  ["CO_MUNICIPIO (PK)", "NO_MUNICIPIO", "SG_UF / NO_UF", "REGIAO", "TIPO_LOCAL"], DIM),
    "DIM_AREA": (0.3, 4.7, 2.3, 1.0, "DIM_AREA",
                 ["COD_AREA (PK)", "NOME_AREA"], DIM),
    "DIM_ESCOLA": (0.3, 2.9, 2.3, 1.2, "DIM_ESCOLA",
                   ["SK_ESCOLA (PK)", "REDE", "DEPENDENCIA", "LOCALIZACAO"], DIM),
    "FATO_NOTA": (3.4, 3.4, 3.0, 1.5, "FATO_NOTA",
                  ["CO_MUNICIPIO (FK)", "SK_ESCOLA (FK)", "COD_AREA (FK)", "NOTA  ◆"], FATO),
    "FATO_PARTICIPANTE": (7.2, 3.4, 3.0, 1.5, "FATO_PARTICIPANTE",
                          ["CO_MUNICIPIO (FK)", "SK_DEMO (FK)", "SK_SOCIO (FK)", "QTD  ◆"], FATO),
    "DIM_DEMOGRAFIA": (11.0, 5.3, 2.6, 1.3, "DIM_DEMOGRAFIA",
                       ["SK_DEMO (PK)", "SEXO / COR_RACA", "FAIXA_ETARIA", "GRUPO_ETARIO"], DIM),
    "DIM_SOCIOECONOMICO": (11.0, 3.2, 2.6, 1.5, "DIM_SOCIOECONOMICO",
                           ["SK_SOCIO (PK)", "FAIXA_RENDA", "GRUPO_RENDA", "RENDA_ORDINAL",
                            "ESCOLARIDADE_MAE", "TIPO_ESCOLA_EM"], DIM),
    "FATO_PERFIL_UF": (4.7, 0.4, 4.5, 1.7, "FATO_PERFIL_UF  (ponte agregada por UF)",
                       ["SG_UF / REGIAO", "nota_media_* (por área)  ◆",
                        "pct_* (gênero, raça, idade, renda)  ◆", "renda_media_ordinal  ◆"], PONTE),
}

# Relacionamentos dimensão -> fato (linhas)
LIGACOES = [
    ("DIM_LOCAL", "FATO_NOTA"), ("DIM_AREA", "FATO_NOTA"), ("DIM_ESCOLA", "FATO_NOTA"),
    ("DIM_LOCAL", "FATO_PARTICIPANTE"), ("DIM_DEMOGRAFIA", "FATO_PARTICIPANTE"),
    ("DIM_SOCIOECONOMICO", "FATO_PARTICIPANTE"),
]


def _centro(t):
    x, y, w, h, *_ = TABELAS[t]
    return (x + w / 2, y + h / 2)


def desenhar():
    fig, ax = plt.subplots(figsize=(15, 9))
    ax.set_xlim(0, 14)
    ax.set_ylim(0, 9.2)
    ax.axis("off")

    ax.text(7, 8.9, "Modelo OLAP ENEM 2024,  Esquema Constelação",
            ha="center", fontsize=17, fontweight="bold")

    for a, b in LIGACOES:
        xa, ya = _centro(a)
        xb, yb = _centro(b)
        ax.plot([xa, xb], [ya, yb], color="#999999", lw=1.3, zorder=1)

    for nome, (x, y, w, h, titulo, linhas, cor) in TABELAS.items():
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08",
                                    linewidth=1.2, edgecolor="#222222", facecolor=cor, zorder=2))
        ax.text(x + w / 2, y + h - 0.22, titulo, ha="center", va="top",
                fontsize=9.5, fontweight="bold", color=TXT, zorder=3)
        for i, ln in enumerate(linhas):
            ax.text(x + 0.12, y + h - 0.5 - i * 0.235, ln, ha="left", va="top",
                    fontsize=7.6, color=TXT, zorder=3)

    # Legenda
    leg = [(FATO, "Tabela de fato"), (DIM, "Dimensão"), (PONTE, "Fato-ponte (agregado)")]
    for i, (c, txt) in enumerate(leg):
        ax.add_patch(FancyBboxPatch((5.2 + i * 3.0, 8.45), 0.28, 0.28,
                                    boxstyle="round,pad=0.01", facecolor=c, edgecolor="#222"))
        ax.text(5.55 + i * 3.0, 8.59, txt, va="center", fontsize=8.5)

    ax.text(7, 0.1, "DIM_LOCAL é a dimensão conformada (município da prova), único elo entre as duas bases (LGPD). "
                    "FATO_PERFIL_UF cruza nota x perfil no nível do estado.",
            ha="center", fontsize=8.5, style="italic", color="#444")

    fig.tight_layout()
    fig.savefig("diagrama_modelo.png", dpi=150, bbox_inches="tight")
    print("diagrama_modelo.png gerado.")


if __name__ == "__main__":
    desenhar()
