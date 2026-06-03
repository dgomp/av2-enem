# AV2 - Dashboard BI ENEM 2024 (Modelo OLAP + Power BI)

Trabalho da disciplina **Sistemas de Apoio à Tomada de Decisão (SAD)**. A partir dos microdados do
ENEM 2024 (formato OLTP do INEP), construímos um **modelo multidimensional (OLAP - esquema constelação)**
e um **dashboard no Power BI** que responde a 10 perguntas de negócio sobre desempenho, perfil
socioeconômico e distribuição geográfica dos participantes.

---

![Dashboard ENEM 2024 - Modelo OLAP + Power BI](enem2024-pbi.png)

## Apresentação

[![Assistir no YouTube](https://img.shields.io/badge/YouTube-Assistir%20Apresentação-red?logo=youtube)](https://youtu.be/3IabgwGXvb4)

---

* 🔗 Repositório: <https://github.com/dgomp/av2-enem>
* 📊 Dashboard (Power BI): <https://app.powerbi.com/groups/me/reports/7f6f5f17-0adf-4de3-ba01-a1f8f9256305/70848654a0e78300ea93?experience=power-bi>

## A restrição que define o projeto

Por causa da **LGPD**, o INEP dividiu os microdados de 2024 em duas bases **sem chave de ligação em
comum**: `PARTICIPANTES_2024` (perfil + socioeconômico, sem notas) e `RESULTADOS_2024` (notas + escola,
sem perfil). Não é possível cruzar nota x perfil no nível do indivíduo. A solução adotada usa a
**geografia (município/UF da prova)** como dimensão **conformada** e uma tabela-ponte agregada por UF
(`FATO_PERFIL_UF`) para responder as perguntas de nota x perfil por **correlação ecológica**. Os
detalhes estão em [`relatorio.md`](relatorio.md).

## Estrutura

```
av2-enem/
├── etl_enem.py            # ETL: lê os 2 CSVs brutos em blocos e gera o modelo OLAP
├── enem_ref.py            # tabelas de referência e decodificação (funções puras)
├── validar_modelo.py      # valida integridade do modelo gerado (PKs, FKs, percentuais)
├── gerar_diagrama.py      # gera diagrama_modelo.png (esquema constelação)
├── tests/                 # testes (pytest): funções de referência + ETL em amostra
├── modelo_olap/           # SAÍDA: 8 tabelas CSV prontas para o Power BI (não versionado)
├── diagrama_modelo.png    # diagrama do modelo
├── enem2024-pbi.png       # imagem de capa
├── relatorio.md           # processo, justificativas e insights
├── requirements.txt
└── data/                  # microdados brutos do INEP (não versionado - baixar do INEP)
```

## Modelo OLAP (esquema constelação)

- **Dimensões:** `DIM_LOCAL` (conformada), `DIM_AREA`, `DIM_ESCOLA`, `DIM_DEMOGRAFIA`, `DIM_SOCIOECONOMICO`.
- **Fatos:** `FATO_NOTA` (aluno x área), `FATO_PARTICIPANTE` (aluno), `FATO_PERFIL_UF` (ponte agregada por UF).

![Modelo OLAP](diagrama_modelo.png)

## Como reproduzir

1. Baixe os Microdados do ENEM 2024 do INEP e coloque os CSVs em `data/DADOS/`
   (`PARTICIPANTES_2024.csv`, `RESULTADOS_2024.csv`).
2. Instale as dependências:
   ```
   pip install -r requirements.txt
   ```
3. Gere o modelo OLAP (base completa):
   ```
   python etl_enem.py
   ```
   (Para um teste rápido: `python etl_enem.py --sample 50000 --saida modelo_amostra`.)
4. Valide o modelo:
   ```
   python validar_modelo.py modelo_olap
   ```
5. Importe as tabelas de `modelo_olap/`, crie os relacionamentos e monte o dashboard.

## Testes

```
python -m pytest -q
```

## Fonte dos dados

INSTITUTO NACIONAL DE ESTUDOS E PESQUISAS EDUCACIONAIS ANÍSIO TEIXEIRA. **Microdados do Enem 2024**.
Brasília: Inep, 2025. Disponível em:
<https://www.gov.br/inep/pt-br/acesso-a-informacao/dados-abertos/microdados/enem>.
