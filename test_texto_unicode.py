import csv
import io
import json
from pathlib import Path
import subprocess
import sys
import unittest


APP = Path(__file__).with_name("app.py")
DATA = "2030-01-06"
OCORRENCIA = {
    "local": "Rotatória Imaginária 🚧",
    "tipo": "Obra fictícia",
    "gravidade": 2,
    "inicio": DATA,
    "fim": DATA,
}


class TextoUnicodeCliTest(unittest.TestCase):
    def executar(self, ocorrencias, *args, **filtros):
        dados = {"data": DATA, "ocorrencias": ocorrencias, **filtros}
        return subprocess.run(
            [sys.executable, str(APP), "-", *args],
            input=json.dumps(dados).encode("ascii"),
            capture_output=True,
            timeout=5,
        )

    def test_caractere_incompleto_nao_deixa_exportacao_parcial(self):
        for flags in ((), ("--csv",), ("--resumo",)):
            with self.subTest(flags=flags):
                resultado = self.executar([OCORRENCIA, {
                    **OCORRENCIA, "local": "Via Imaginária", "tipo": "Obra \ud800",
                }], *flags)
                self.assertEqual(resultado.returncode, 2)
                self.assertEqual(resultado.stdout, b"")
                self.assertIn(b"Unicode incompleto", resultado.stderr)
                self.assertNotIn(b"Traceback", resultado.stderr)

    def test_valida_endereco_incompleto_mesmo_em_ocorrencia_inativa(self):
        resultado = self.executar([{
            **OCORRENCIA, "local": "Rotatória \ud800", "inicio": "2030-01-07", "fim": "2030-01-07",
        }], "--resumo")
        self.assertEqual(resultado.returncode, 2)
        self.assertEqual(resultado.stdout, b"")
        self.assertIn(b"Unicode incompleto", resultado.stderr)

    def test_valida_filtros_e_preserva_unicode_completo(self):
        invalido = self.executar([OCORRENCIA], tipos=["Obra \ud800"])
        self.assertEqual(invalido.returncode, 2)
        self.assertIn(b"Unicode incompleto", invalido.stderr)
        resultado = self.executar([OCORRENCIA], "--csv", tipos=["obra ficticia"])
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        linhas = list(csv.DictReader(io.StringIO(resultado.stdout.decode("utf-8")), delimiter=";"))
        self.assertEqual([(linha["local"], linha["tipo"]) for linha in linhas],
                         [("Rotatória Imaginária 🚧", "Obra fictícia")])
