'Filtre registros locais de obras, alagamentos e bloqueios por data de validade.'


def texto(value, max_chars=300):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Use texto não vazio.")
    normalized = value.strip()
    if len(normalized) > max_chars:
        raise ValueError(f"Use texto com até {max_chars} caracteres.")
    if any(ord(char) < 32 or 127 <= ord(char) <= 159 for char in value):
        raise ValueError("O texto não pode conter caracteres de controle.")
    try:
        normalized.encode("utf-8")
    except UnicodeEncodeError:
        raise ValueError("O texto contém um caractere Unicode incompleto.") from None
    return normalized


def inteiro(value, minimo=0):
    if type(value) is not int or value < minimo:
        raise ValueError(f"Use um número inteiro a partir de {minimo}.")
    return value


from urllib.parse import urlencode


def _url(acao, parametros):
    url = "https://www.google.com/maps/" + acao + "?" + urlencode({"api": 1, **parametros})
    if len(url) > 2048:
        raise ValueError("O endereço gerado ultrapassa o limite do Google Maps.")
    return url


def busca(local):
    return _url("search/", {"query": texto(local)})


from datetime import date
import re


def data_iso(value):
    """Require a calendar-valid date in canonical YYYY-MM-DD form."""
    value = texto(value)
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError("Use datas no formato AAAA-MM-DD.")
    return date.fromisoformat(value)


def run(data, *, incluir_detalhes=True, data_consulta=None, tipos_consulta=None):
    if not isinstance(data, dict):
        raise ValueError("A entrada deve ser um objeto JSON.")
    ocorrencias = data["ocorrencias"]
    if (not isinstance(ocorrencias, list) or len(ocorrencias) > 5000
            or any(not isinstance(item, dict) for item in ocorrencias)):
        raise ValueError("O campo ocorrencias deve conter até 5000 objetos.")
    dia = data_iso(data["data"])
    if data_consulta is not None:
        dia = data_iso(data_consulta)
    minima = inteiro(data.get("gravidade_minima", 1), 1)
    if minima > 3:
        raise ValueError("A gravidade mínima deve estar entre 1 e 3.")
    from unicodedata import normalize, combining

    def chave(value):
        return "".join(c for c in normalize("NFKD", texto(value).casefold()) if not combining(c)).strip()

    def filtro_tipos(tipos):
        if tipos is None:
            return None
        if not isinstance(tipos, list) or not tipos:
            raise ValueError("tipos deve ser uma lista não vazia de textos.")
        selecionados = {chave(tipo) for tipo in tipos}
        if "" in selecionados:
            raise ValueError("Informe um tipo não vazio após normalização.")
        return selecionados

    filtro = filtro_tipos(data.get("tipos"))
    if tipos_consulta is not None:
        filtro = filtro_tipos(tipos_consulta)
    ativas = []
    for item in ocorrencias:
        inicio = data_iso(item["inicio"])
        fim = data_iso(item["fim"])
        gravidade = inteiro(item["gravidade"], 1)
        if inicio > fim or gravidade > 3:
            raise ValueError("Use um período crescente e gravidade de 1 a 3.")
        local = texto(item["local"])
        tipo = texto(item["tipo"])
        if inicio <= dia <= fim and gravidade >= minima:
            if filtro is not None and chave(tipo) not in filtro:
                continue
            if incluir_detalhes:
                ativas.append({"local": local, "tipo": tipo, "gravidade": gravidade,
                               "google_maps": busca(local)})
            else:
                ativas.append({"gravidade": gravidade})
    if incluir_detalhes:
        ativas.sort(key=lambda item: (-item["gravidade"], item["local"]))
    return {"ocorrencias": ativas, "ativas": len(ativas)}


def resumo_por_gravidade(relatorio):
    """Gera um resumo sem locais nem links a partir das ocorrências filtradas."""
    contagens = {1: 0, 2: 0, 3: 0}
    for item in relatorio["ocorrencias"]:
        contagens[item["gravidade"]] += 1
    return {"ativas": relatorio["ativas"], "por_gravidade": [
        {"gravidade": nivel, "quantidade": contagens[nivel]}
        for nivel in (3, 2, 1)
    ]}


import argparse
import os
import stat
import sys
from relatorio_csv import escrever_csv
import json
from pathlib import Path

MAX_JSON_BYTES = 1_000_000


def objeto_sem_campos_repetidos(pares):
    objeto = {}
    for chave, valor in pares:
        if chave in objeto:
            raise ValueError("Campo JSON repetido.")
        objeto[chave] = valor
    return objeto


def rejeitar_constante_json(constante):
    raise ValueError(f"Constante numérica inválida em JSON: {constante}.")


def ler_entrada(entrada):
    """Limita a leitura e recusa arquivos especiais e links finais."""
    if entrada == "-":
        return sys.stdin.buffer.read(MAX_JSON_BYTES + 1)
    caminho = Path(entrada)
    antes = caminho.lstat()
    if not stat.S_ISREG(antes.st_mode):
        raise ValueError("A entrada deve ser um arquivo regular sem link simbólico.")
    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0)
    flags |= getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_NOFOLLOW", 0)
    fd = os.open(caminho, flags)
    with os.fdopen(fd, "rb") as fonte:
        atual = os.fstat(fonte.fileno())
        if not stat.S_ISREG(atual.st_mode) or not os.path.samestat(antes, atual):
            raise ValueError("A entrada mudou durante a abertura.")
        return fonte.read(MAX_JSON_BYTES + 1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("entrada", help="Arquivo JSON com os dados ou - para a entrada padrão")
    parser.add_argument("--data", metavar="AAAA-MM-DD", help="Consultar outra data sem alterar o arquivo")
    parser.add_argument("--tipo", action="append", metavar="CATEGORIA",
                        help="Substituir tipos do arquivo; repita para escolher mais de um")
    saida = parser.add_mutually_exclusive_group()
    saida.add_argument("--csv", action="store_true", help="Exportar as ocorrências ativas por gravidade em CSV")
    saida.add_argument("--resumo", action="store_true", help="Mostrar somente contagens por gravidade, sem locais ou links")
    args = parser.parse_args()

    try:
        raw = ler_entrada(args.entrada)
        if len(raw) > MAX_JSON_BYTES:
            raise ValueError("JSON excede o limite de 1 MB.")
        data = json.loads(
            raw.decode("utf-8-sig"),
            object_pairs_hook=objeto_sem_campos_repetidos,
            parse_constant=rejeitar_constante_json,
        )
        if not isinstance(data, dict):
            raise ValueError("A entrada deve ser um objeto JSON.")
        result = run(data, incluir_detalhes=not args.resumo, data_consulta=args.data, tipos_consulta=args.tipo)
    except RecursionError:
        parser.exit(2, "O JSON tem níveis de aninhamento demais.\n")
    except OSError:
        parser.exit(2, "Não foi possível ler o arquivo de entrada.\n")
    except UnicodeError:
        parser.exit(2, "Use JSON com codificação UTF-8 válida.\n")
    except json.JSONDecodeError as exc:
        parser.exit(2, f"JSON inválido na linha {exc.lineno}, coluna {exc.colno}.\n")
    except (KeyError, TypeError):
        parser.exit(2, "Estrutura de dados incompleta ou inválida.\n")
    except ValueError as exc:
        parser.exit(2, f"Erro nos dados ou na execução: {exc}\n")

    sys.stdout.reconfigure(encoding="utf-8", newline="\n")
    if args.csv:
        escrever_csv(result, sys.stdout)
    else:
        if args.resumo:
            result = resumo_por_gravidade(result)
        print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
