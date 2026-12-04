import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent


class ResumoCliTest(unittest.TestCase):
    def executar(self, ocorrencias, *opcoes, **filtros):
        dados = {"data": "2026-11-15", "ocorrencias": ocorrencias, **filtros}
        return subprocess.run(
            [sys.executable, str(ROOT / "app.py"), "-", *opcoes],
            input=json.dumps(dados), capture_output=True, text=True, check=False,
        )

    def test_resumo_filtra_e_nao_inclui_locais_ou_links(self):
        base = {"local": "Rua Exemplo", "tipo": "Interdição",
                "inicio": "2026-11-01", "fim": "2026-11-15"}
        resultado = self.executar([
            {**base, "gravidade": 3},
            {**base, "gravidade": 3},
            {**base, "gravidade": 2},
            {**base, "gravidade": 1},
            {**base, "gravidade": 3, "fim": "2026-11-14"},
            {**base, "gravidade": 3, "tipo": "Obra"},
        ], "--resumo", tipos=["INTERDICAO"], gravidade_minima=2)
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        self.assertEqual(json.loads(resultado.stdout), {"ativas": 3, "por_gravidade": [
            {"gravidade": 3, "quantidade": 2},
            {"gravidade": 2, "quantidade": 1},
            {"gravidade": 1, "quantidade": 0},
        ]})

    def test_resumo_vazio_inclui_os_tres_niveis(self):
        resultado = self.executar([], "--resumo")
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        self.assertEqual(json.loads(resultado.stdout), {"ativas": 0, "por_gravidade": [
            {"gravidade": nivel, "quantidade": 0} for nivel in (3, 2, 1)
        ]})

    def test_resumo_e_csv_sao_mutuamente_exclusivos(self):
        resultado = self.executar([], "--resumo", "--csv")
        self.assertEqual(resultado.returncode, 2)
        self.assertEqual(resultado.stdout, "")
