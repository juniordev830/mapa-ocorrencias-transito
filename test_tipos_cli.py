import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

APP = Path(__file__).with_name("app.py")


class TiposCliTest(unittest.TestCase):
    dados = {
        "data": "2026-12-01", "tipos": ["Obra"], "gravidade_minima": 2,
        "ocorrencias": [
            {"local": "Lugar fictício A", "tipo": "Obra", "inicio": "2026-12-01",
             "fim": "2026-12-01", "gravidade": 2},
            {"local": "Lugar fictício B", "tipo": "Alagamento", "inicio": "2026-12-01",
             "fim": "2026-12-01", "gravidade": 3},
            {"local": "Lugar fictício C", "tipo": "Bloqueio", "inicio": "2026-12-01",
             "fim": "2026-12-01", "gravidade": 2},
            {"local": "Lugar fictício D", "tipo": "Bloqueio", "inicio": "2026-12-01",
             "fim": "2026-12-01", "gravidade": 1},
        ],
    }

    def cli(self, *args, data=None, arquivo="-"):
        return subprocess.run([sys.executable, str(APP), arquivo, *args],
                              input=json.dumps(self.dados if data is None else data),
                              text=True, capture_output=True, timeout=10)

    def test_repetir_tipos_substitui_filtro_salvo_sem_alterar_arquivo(self):
        with tempfile.TemporaryDirectory() as pasta:
            entrada = Path(pasta) / "entrada.json"
            original = json.dumps(self.dados).encode()
            entrada.write_bytes(original)
            resultado = self.cli("--tipo", "ALAGAMÉNTO", "--tipo", "Bloqueio", "--tipo",
                                 "bloqueio", "--resumo", arquivo=str(entrada))
            self.assertEqual(resultado.returncode, 0, resultado.stderr)
            self.assertEqual(json.loads(resultado.stdout), {"ativas": 2, "por_gravidade": [
                {"gravidade": 3, "quantidade": 1}, {"gravidade": 2, "quantidade": 1},
                {"gravidade": 1, "quantidade": 0}]})
            self.assertEqual(entrada.read_bytes(), original)

    def test_preserva_validacao_da_entrada_e_recusa_tipo_vazio(self):
        for dados, tipo in [(self.dados, " "), ({**self.dados, "tipos": []}, "Obra")]:
            with self.subTest(tipo=tipo):
                resultado = self.cli("--tipo", tipo, data=dados)
                self.assertEqual((resultado.returncode, resultado.stdout), (2, ""))
                self.assertIn("Erro nos dados", resultado.stderr)
