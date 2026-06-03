# Relatório,  Dashboard BI ENEM 2024

**Disciplina:** Sistemas de Apoio à Tomada de Decisão (SAD),  Trabalho AV2
**Ferramenta:** Microsoft Power BI · **Modelagem:** OLAP (esquema constelação)

---

## 1. Contexto e objetivo

Como integrantes (hipotéticos) do Ministério da Educação, analisamos os **Microdados do ENEM 2024**
(INEP) para apoiar decisões sobre o futuro do exame e de programas educacionais correlatos. A tarefa
exigiu transformar os dados do formato **OLTP** (dois grandes arquivos `.csv`) em um **modelo
multidimensional (OLAP)** e construir um **dashboard** capaz de responder a 10 perguntas de negócio.

Volume processado: **4.332.944 participantes** e **15.338.784 registros de nota** (uma linha por aluno
por área de conhecimento).

## 2. Processo de desenvolvimento do modelo

### 2.1 Da origem OLTP ao modelo dimensional
Os microdados vêm em dois arquivos: `PARTICIPANTES_2024.csv` (462 MB) e `RESULTADOS_2024.csv`
(1,68 GB). Pelo volume, o ETL (`etl_enem.py`) lê os arquivos **em blocos** (`chunksize`), evitando
estourar a memória. Cada bloco é decodificado (códigos → rótulos), agregado e gravado de forma
incremental.

### 2.2 Decisões de transformação
- **Decodificação:** todos os códigos foram convertidos em rótulos legíveis usando o dicionário oficial
  (sexo, cor/raça, faixa etária, renda Q007, escolaridade da mãe Q002, tipo de escola Q023, dependência
  administrativa, localização da escola).
- **Atributos derivados:** `REGIAO` (a partir da UF), `TIPO_LOCAL` (Capital/Interior, via lista das 27
  capitais), `GRUPO_ETARIO`, `GRUPO_RENDA` (Sem renda/Baixa/Média/Alta) e `RENDA_ORDINAL` (0–16, para
  permitir correlações).
- **Notas em formato longo:** as 5 notas (CN, CH, LC, MT e Redação) foram "despivotadas" para uma linha
  por aluno x área (`FATO_NOTA`), o que permite analisar qualquer pergunta "por área de conhecimento"
  apenas filtrando a dimensão `DIM_AREA`.
- **Filtro de validade:** somente notas presentes e maiores que zero entram no `FATO_NOTA` (faltantes e
  eliminados são descartados para não distorcer médias).
- **Dimensões compactas:** `DIM_DEMOGRAFIA`, `DIM_SOCIOECONOMICO` e `DIM_ESCOLA` guardam apenas as
  combinações de atributos observadas, com chaves substitutas (surrogate keys).

### 2.3 Modelo final,  esquema constelação
- **Dimensões:** `DIM_LOCAL` (conformada), `DIM_AREA`, `DIM_ESCOLA`, `DIM_DEMOGRAFIA`, `DIM_SOCIOECONOMICO`.
- **Fatos:** `FATO_NOTA` (grão: aluno x área), `FATO_PARTICIPANTE` (grão: aluno), `FATO_PERFIL_UF`
  (ponte agregada por estado).

![Modelo OLAP](diagrama_modelo.png)

## 3. Justificativa central: a restrição da LGPD

O ponto mais importante do projeto é uma característica dos dados de 2024. Em cumprimento à **LGPD**, o
INEP passou a divulgar os microdados em duas bases **sem chave de ligação em comum** (declarado no
Leia-Me e no dicionário oficial: *"variável distinta da NU_INSCRICAO... não é possível utilizá-la para
relacionar as duas bases"*):

| Base | Contém | Não contém |
|---|---|---|
| PARTICIPANTES | sexo, raça, idade, **socioeconômico**, município/UF da prova | **notas** |
| RESULTADOS | **notas**, escola (rede, localização), município/UF da prova | perfil/socioeconômico |

**Consequência:** é tecnicamente impossível cruzar a nota de um aluno com o seu perfil
**individualmente**. Para responder mesmo assim às perguntas que pedem "nota x perfil" (2, 5, 6, 7 e 9),
usamos o único elo comum entre as bases,  a **localização geográfica da prova**,  como **dimensão
conformada** e construímos a tabela-ponte `FATO_PERFIL_UF`, que reúne, **por estado**, a nota média e a
composição do perfil. As relações resultantes são **correlações ecológicas** (válidas no nível do
estado, não do indivíduo). Rejeitamos deliberadamente qualquer cruzamento individual artificial (por
ordem de linha ou aleatório), que geraria correlações falsas e violaria a intenção da norma.

Essa escolha demonstra entendimento de modelagem dimensional **e** de governança de dados.

## 4. Insights obtidos

### Desempenho geográfico (perguntas 1, 3, 4, 8)
- **Por região**, a média geral segue um gradiente claro: **Sudeste 563**, Sul 554, Centro-Oeste 547,
  Nordeste 529 e **Norte 513**.
- **Melhores estados:** SP (566), SC (565) e DF (565); **menores:** AM (505), PA (511) e MA (512).
- **Capital x Interior:** alunos de **capitais** têm média **559**, contra **536** no interior,  uma
  diferença de ~23 pontos que sugere desigualdade de infraestrutura/oferta educacional.
- **Redação (P3, por estado e município):** no nível **estadual**, as maiores médias de redação estão
  em MG (686), ES (684) e GO (676); as menores no Norte (AM 593, RR 622, AC 622). No nível **municipal**
  (entre municípios com 500 ou mais participantes), as maiores médias aparecem em **Acaraú/CE (749)**,
  **Formiga/MG (741)** e **Nova Friburgo/RJ (740)**, com destaque para o interior de MG, CE e RJ. Já os
  **12 participantes que alcançaram a nota máxima (1000)** estão espalhados por 12 municípios de 10
  estados (RJ e MG aparecem com 2 cada: Rio de Janeiro/Niterói e Belo Horizonte/Viçosa).

### Rede de ensino (pergunta 10)
- Escolas **privadas** superam as **públicas** em **todas** as áreas. A diferença é mais dramática em
  **Matemática** (616 x 496, +120 pts) e **Redação** (773 x 630, +143 pts). É o achado de maior impacto
  para política pública.

### Correlações socioeconômicas e demográficas por estado (perguntas 2, 5, 6, 7, 9)
Correlação (r) entre a nota média geral do estado e atributos do perfil (n = 27 UFs):

| Atributo do estado | Correlação com a nota média | Leitura |
|---|---|---|
| Renda média (ordinal) | **+0,80** | estados mais ricos pontuam mais |
| % na faixa de renda alta | +0,79 | reforça a relação renda↔nota |
| % na faixa de renda baixa | , -0,77 | pobreza associada a notas menores |
| % de população branca | **+0,82** | desigualdade racial estrutural |
| % preta + parda | **, -0,80** | estados mais negros têm médias menores |
| % feminino | +0,18 (fraca) | gênero pouco relacionado à média |
| % com 31+ anos | , -0,18 (fraca) | leve queda com idade mais alta |

- **Renda (P2):** correlação **forte e positiva** (+0,80),  o nível socioeconômico do estado é um dos
  preditores mais fortes do desempenho médio.
- **Raça (P7):** as correlações com composição racial (+0,82 para brancos; , -0,80 para pretos e pardos)
  evidenciam uma **desigualdade racial** que acompanha a desigualdade regional e de renda.
- **Gênero (P5/P9):** as mulheres são maioria entre os inscritos (~60% em todas as regiões), mas o
  percentual feminino tem correlação **fraca** com a média do estado,  gênero, no agregado, não explica
  o desempenho tanto quanto renda e raça.
- **Faixa etária (P6):** correlações fracas; estados com mais jovens (18–24) não pontuam
  sistematicamente melhor ou pior.

## 5. Limitações
- As análises de **nota x perfil** são **ecológicas** (nível estadual). Não se deve inferir
  comportamento individual a partir delas (falácia ecológica).
- O dado da **escola de conclusão** existe apenas para parte dos inscritos (vínculo com o Censo
  Escolar), por isso a comparação pública x privada usa o subconjunto com essa informação.
- Considera-se a localização **da prova** como referência geográfica (único elo entre as bases).

## 6. Recomendações de política educacional
1. **Priorizar a rede pública**, especialmente em Matemática e Redação, onde a defasagem para a rede
   privada é maior.
2. **Foco regional no Norte e Nordeste** e no **interior**, que concentram as menores médias.
3. **Programas de equidade** que enfrentem a associação entre renda/raça e desempenho, dado o peso
   dessas variáveis no nível estadual.
4. **Aprimorar a base de dados**: a separação imposta pela LGPD limita análises de equidade no nível
   individual; estudos amostrais consentidos poderiam complementar os microdados sem ferir a privacidade.

---

*Fonte: INEP. Microdados do Enem 2024. Brasília: Inep, 2025.
Disponível em: https://www.gov.br/inep/pt-br/acesso-a-informacao/dados-abertos/microdados/enem*
