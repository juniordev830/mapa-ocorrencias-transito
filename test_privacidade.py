"""Fronteira de confiança da CLI: dados e arquivos fictícios."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent
EXEMPLO = (ROOT / "exemplo.json").read_bytes()


def cli(*args, payload=None):
    return subprocess.run([sys.executable, str(ROOT / "app.py"), *args],
                          input=payload, capture_output=True, timeout=3)


class PrivacidadeTest(unittest.TestCase):
    def erro(self, resultado):
        self.assertEqual(resultado.returncode, 2)
        self.assertEqual(resultado.stdout, b"")
        self.assertNotIn(b"PRIVADO_FICTICIO", resultado.stderr)
        self.assertNotIn(b"Traceback", resultado.stderr)

    def test_erros_nao_revelam_entrada(self):
        self.erro(cli("-", payload=b'{"PRIVADO_FICTICIO":1,"PRIVADO_FICTICIO":2}'))
        self.erro(cli("PRIVADO_FICTICIO/inexistente.json"))
        self.erro(cli("-", payload=b'\xffPRIVADO_FICTICIO'))

    def test_controles_em_dados_e_filtros(self):
        for campo in ("local", "tipo"):
            for controle in ("\x00", "\x1b", "\x7f", "\x85", "\x9b", "\t", "\n"):
                for flags in ((), ("--csv",), ("--resumo",)):
                    with self.subTest(campo=campo, controle=repr(controle), flags=flags):
                        dados = json.loads(EXEMPLO)
                        dados["ocorrencias"][0][campo] += controle
                        self.erro(cli("-", *flags, payload=json.dumps(dados).encode()))
        self.erro(cli("-", "--tipo", "obra\x85", payload=EXEMPLO))

    @unittest.skipUnless(hasattr(os, "mkfifo"), "FIFO POSIX")
    def test_arquivo_regular_sem_links_e_fifos(self):
        with tempfile.TemporaryDirectory() as pasta:
            root = Path(pasta)
            original = root / "original.json"
            original.write_bytes(EXEMPLO)
            link = root / "PRIVADO_FICTICIO.json"
            link.symlink_to(original)
            fifo = root / "PRIVADO_FICTICIO.fifo"
            os.mkfifo(fifo)
            for path in (link, fifo, root):
                with self.subTest(path=path.name):
                    self.erro(cli(str(path)))
            self.assertEqual(original.read_bytes(), EXEMPLO)

    def test_limites_exatos(self):
        for n in (999_999, 1_000_000, 1_000_001):
            result = cli("-", "--resumo", payload=EXEMPLO.ljust(n))
            self.assertEqual(result.returncode, 0 if n <= 1_000_000 else 2)
        dados = json.loads(EXEMPLO)
        for n in (4999, 5000, 5001):
            dados["ocorrencias"] = [dados["ocorrencias"][0]] * n
            result = cli("-", "--resumo", payload=json.dumps(dados).encode())
            self.assertEqual(result.returncode, 0 if n <= 5000 else 2)
            if n <= 5000:
                self.assertEqual(json.loads(result.stdout)["ativas"], n)

    def test_rejeita_utf16(self):
        self.erro(cli("-", payload=EXEMPLO.decode().encode("utf-16")))
