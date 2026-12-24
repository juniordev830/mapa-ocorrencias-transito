# Registro de ocorrências de trânsito

**Navegação** · [Rodar](#rodar) · [Uso](#uso) · [Google Maps](#google-maps) · [Código e estudo](docs/ENGENHARIA_REVERSA.md)

Filtre registros locais de obras, alagamentos e bloqueios por data de validade.

## Mapa da arquitetura

<!-- mapa-arquitetura: referencia-2026-12-17 -->

[`app.py`](app.py) valida e filtra os registros localmente. [`relatorio_csv.py`](relatorio_csv.py) formata a saída de planilha. `--resumo` não inclui endereços nem links; nos modos detalhados os links são montados, não consultados pelo programa.

```mermaid
flowchart TD
  subgraph MAPA["Fluxo do projeto"]
    A("Arquivo regular ou stdin UTF-8<br/>ler_entrada em app.py")
    B("Validação e seleção de ocorrências<br/>run em app.py")
    C("Detalhes e links de busca<br/>busca em app.py")
    D("Relatório detalhado<br/>JSON")
    E("Exportação de planilha<br/>relatorio_csv.py")
    F("Resumo por gravidade<br/>resumo_por_gravidade em app.py")
    A -->|"alimenta"| B
    B -->|"seleciona ativos para"| C
    C -->|"emite"| D
    C -->|"fornece linhas para"| E
    B -->|"conta sem gerar links no"| F
  end
  classDef card fill:#f1f3ff,stroke:#8b80ad,color:#222440
  classDef output fill:#e6f4ea,stroke:#82a993,color:#20362b
  class A,B,C,D,E card
  class F output
  style MAPA fill:#e4e8fb,stroke:#9b8cba,color:#232642
```

## Rodar

Python 3.10 ou mais recente. Cada execução lê um JSON local e imprime outro JSON no terminal.

```bash
python app.py exemplo.json
python -m unittest -v
```

## Uso

As datas devem ser datas reais do calendário, no formato `AAAA-MM-DD` (por exemplo, `2026-11-15`); formatos compactos, dias impossíveis e separadores alternativos são rejeitados.

As ocorrências do exemplo são fictícias. Informe sua data de consulta e as datas de início e fim de cada ocorrência, inclusive. O programa ordena as ativas por gravidade e oferece um link de mapa por ponto.

Os textos precisam ser representáveis em UTF-8. Se um local, tipo ou filtro
contiver um caractere Unicode incompleto, o programa informa o erro sem
imprimir um relatório parcial. Acentos e emojis completos são preservados.

## Google Maps

Os links seguem a documentação de [Maps URLs](https://developers.google.com/maps/documentation/urls/get-started) e abrem o app ou site sem chave. O programa gera links de busca por local, não calcula rotas nem verifica se uma via está bloqueada. Confira as condições reais antes de se deslocar. Os valores numéricos no arquivo de exemplo são demonstrações.

## Estado do projeto

Versão 1.0.0 funcional por linha de comando para consultas locais em Linux, sem interface web. Usa apenas a biblioteca padrão do Python. Os testes executam os exemplos e verificam as regras do projeto.

Use o campo opcional `gravidade_minima` na entrada para exibir somente ocorrências ativas com gravidade igual ou superior ao valor informado, de 1 a 3. O padrão é 1.

## Exportação para planilha

Use `python app.py exemplo.json --csv > relatorio.csv` para exportar as ocorrências ativas por gravidade. O CSV usa ponto e vírgula, conserva a ordem do relatório e inclui o cabeçalho mesmo quando a seleção está vazia. O JSON continua sendo a saída padrão.

Também é possível encadear a ferramenta com outro comando usando `-` como entrada. Exemplo em um terminal Bash:

```bash
cat exemplo.json | python app.py -
```

Arquivos e entrada padrão JSON são limitados a 1 MB (1.000.000 bytes). Ocorrências enviadas acima desse limite não serão carregadas.


## Novo recurso

A lista opcional `tipos` filtra ocorrências ativas por categoria sem distinção de caixa e acentos. A validade temporal e gravidade continuam sendo respeitadas; os dados são cadastrados, não um feed ao vivo.

Para escolher categorias na hora, sem alterar o arquivo, use
`python app.py exemplo.json --tipo obra --tipo bloqueio --resumo`.
Cada `--tipo` acrescenta uma categoria à seleção da consulta. Juntas, as
categorias da CLI substituem o filtro `tipos` salvo; data e gravidade
continuam valendo. Sem `--tipo`, o filtro salvo continua em uso.

## Resumo sem endereços

Use `python app.py exemplo.json --resumo` para gerar um JSON apenas com o total de ocorrências ativas e as contagens por gravidade (3, 2 e 1, incluindo níveis com zero). A data e os filtros de gravidade e tipo continuam valendo. O resumo continua validando os registros, mas não gera links do Maps nem mostra locais ou tipos individuais. Não pode ser combinado com `--csv`. Sem a opção, as saídas JSON e CSV continuam iguais.

Para consultar outro dia sem editar o catálogo, use
`python app.py exemplo.json --resumo --data 2026-11-14`.
A data é inclusiva e também pode ser usada na saída detalhada ou em CSV.
O arquivo de origem inteiro continua sendo validado.

## Código e roteiro de estudo

Como testar uma ocorrência cuja vigência termina hoje sem depender do relógio real? O [guia de engenharia reversa](docs/ENGENHARIA_REVERSA.md) reúne o mapa dos módulos e uma pergunta técnica baseada no projeto.

Mantido por [João Junior](https://github.com/juniordev830).

## Privacidade das rotas

Consulte [tratamento de localização](docs/PRIVACIDADE_LOCALIZACAO.md) antes de usar endereços reais ou publicar relatórios.


## Distribuição fonte e limites

Versão 1.0.0 para consulta individual offline em Linux, Python 3.10+.
A entrada UTF-8 (BOM opcional) limita-se a 1.000.000 bytes e 5.000
ocorrências; textos têm até 300 caracteres. Controles C0/C1 e DEL são
recusados inclusive nas bordas do texto. Arquivos precisam ser regulares,
sem link simbólico final; verificamos o descritor após abrir. Erros de
leitura e chaves JSON repetidas não expõem caminhos ou nomes; erros de
dados não produzem relatório parcial. Retorno 0 indica sucesso,
2 indica erro nos dados, argumentos ou leitura.

Use `--resumo` para compartilhar contagens sem endereços ou links.
Saída detalhada inclui locais; abrir o link transmite o local ao Google.
Não há requisições de rede, GPS, persistência, navegação ou atualização
em tempo real. Os registros são fornecidos pelo operador e não verificados
contra fatos externos. O arquivo original é somente leitura; nunca
redirecione a saída do shell para o próprio arquivo de entrada.

Para gerar e verificar o pacote a partir de uma cópia limpa:

```bash
python empacotar.py
python verificar_distribuicao.py
```

O pacote inclui lista explícita de fontes, licença MIT existente,
documentação, demonstração fictícia e testes, sem dados privados,
interpretador Python ou bibliotecas de terceiros. O verificador compara
dois ZIPs e executa os testes e fluxos principais na extração; também
mede a mediana de cinco processos com 10, 100, 1.000 e 5.000 registros
fictícios. Consulte [CHANGELOG](CHANGELOG.md). Para reverter, extraia outro
pacote validado em uma pasta separada: não há migração de dados.
