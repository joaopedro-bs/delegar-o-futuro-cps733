# Delegar o futuro: dados e código

Material de apoio ao artigo **"Delegar o futuro: matriz e cenários de delegação humano–IA na prospecção tecnológica de competências (horizonte 2035)"**, de João Pedro Barbosa Martins e Viviane Cunha Farias da Costa (PESC/COPPE, Universidade Federal do Rio de Janeiro), escrito para a disciplina CPS733, Prospecção Tecnológica.

O artigo propõe uma matriz que atribui, a nove fases da prospecção tecnológica, um teto de delegação à IA e um mecanismo de verificação. A matriz é confrontada com 165 obras e complementada por uma *Futures Wheel*, quatro cenários e um AI Delphi com painelistas sintéticos.

## O que há aqui

| Pasta | Conteúdo |
|---|---|
| `dados/corpus` | as 165 obras: referência, fases, nível de delegação, verificação, classificação e frase de análise |
| `dados/matriz`, `dados/cenarios`, `dados/futures_wheel`, `dados/mapa_2x2` | os instrumentos e resultados da análise |
| `dados/selecao` | registro das buscas, decisões da triagem, validação cega, auditoria dos excluídos e revisão humana |
| `protocolo` | *strings* de busca, perfil de triagem, protocolo do Delphi e *prompts* do parecer do Claude |
| `delphi` | *scripts*, *prompts*, respostas brutas, registro das chamadas e análises das três rodadas |
| `codigo` | `conferir_numeros.py`, que recalcula os números do artigo, e os *scripts* usados no estudo |
| `figuras` | as figuras do artigo |

As colunas de cada arquivo estão descritas em [`DICIONARIO.md`](DICIONARIO.md).

## Como conferir os números

```bash
python3 codigo/conferir_numeros.py
```

O *script* usa só a biblioteca padrão do Python. Para refazer as análises do Delphi, instale o `polars`, mova `delphi/analise` para outro lugar (os *scripts* não sobrescrevem) e execute, dentro de `delphi/`:

```bash
python3 analisar_delphi_v01.py R1 --base base --reteste reteste
python3 analisar_delphi_v01.py R2
python3 analisar_delphi_v01.py R3
python3 analisar_delphi_v02.py
python3 analisar_delphi_v03.py R2 R3
```

Os arquivos `rodar_delphi_*.py` fazem chamadas pagas às APIs e exigem chaves próprias.

Os *scripts* em `codigo/usado_no_estudo` documentam o procedimento, mas não rodam aqui: leem resumos e planilhas que não podem ser redistribuídos, e parte deles depende de um *pipeline* de triagem mantido em outro repositório. Neles, só os caminhos de pastas locais foram alterados. Nos cenários, `montar_insumos_v11.py` substitui a regra de dívida de `montar_cenarios_2035_v01.py`, e `montar_tabelas_v07.py` gera a figura no lugar de `figuras_ieee_v03.py`.

## O que não está aqui, e por quê

- **Textos completos e resumos das obras:** os direitos são dos autores e editoras. Use o DOI para chegar a cada obra.
- **Títulos dos registros triados e não incluídos:** as listas de triagem trazem só o DOI e a decisão. Registros sem DOI aparecem com o campo vazio.
- **Justificativas da triagem e comentários da revisão:** parafraseiam os resumos ou são anotações de trabalho.

## Limites a considerar no reuso

- A classificação das obras apoia-se no texto completo em 15 casos e só no resumo em 150. Outras 18 obras foram lidas por inteiro depois, sem recodificação; as ressalvas estão na coluna `ressalva_da_leitura` de `dados/corpus/corpus.csv`.
- A classificação foi proposta por um modelo de linguagem (Claude) e aceita pelo autor; não há segunda classificação independente.
- Os painelistas do Delphi são modelos de linguagem. Nenhum especialista humano participou, e o painel não valida a matriz nem os cenários.
- A validação cega e a auditoria dos excluídos cobrem a busca nas bases, não o *snowballing*.

## Uso de IA

A triagem dos resumos foi feita pelo GPT-6.2 Sol (OpenAI). O Claude (Anthropic) apoiou a extração, a classificação, a programação e a redação. No Delphi, responderam Claude Sonnet 5.5, GPT-6.2 Sol e Gemini 4 Carbon (Google). A declaração completa está no artigo.

## Fontes dos registros

Os registros vieram de OpenAlex, [Semantic Scholar](https://www.semanticscholar.org), Crossref, DOAJ, CORE e OpenAIRE. As contagens de citação são do OpenAlex. Os metadados bibliográficos seguem os termos de cada fonte.

## Licenças

- **Código** (`*.py`): [MIT](LICENSE).
- **Dados, protocolos, figuras e textos do autor:** [CC BY 4.0](LICENSE-DADOS.md).
- As obras citadas e seus metadados não são cobertos por essas licenças.

## Como citar

Use os dados de [`CITATION.cff`](CITATION.cff).
