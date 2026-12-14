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

    def test_resumo_nao_depende_do_limite_de_url_detalhada(self):
        reg = {"local": "🧪" * 200, "tipo": "Obra fictícia", "gravidade": 3,
               "inicio": "2026-11-01", "fim": "2026-11-15"}

        resumo = self.executar([reg], "--resumo")
        self.assertEqual(resumo.returncode, 0, resumo.stderr)
        self.assertEqual(json.loads(resumo.stdout), {"ativas": 1, "por_gravidade": [
            {"gravidade": 3, "quantidade": 1},
            {"gravidade": 2, "quantidade": 0},
            {"gravidade": 1, "quantidade": 0},
        ]})

        # Os relatórios detalhados continuam exigindo uma URL representável.
        for opcoes in ((), ("--csv",)):
            with self.subTest(opcoes=opcoes):
                detalhe = self.executar([reg], *opcoes)
                self.assertEqual(detalhe.returncode, 2)
                self.assertEqual(detalhe.stdout, "")
                self.assertIn("limite do Google Maps", detalhe.stderr)

    def test_resumo_ainda_valida_locais_nao_exportados(self):
        reg = {"local": 123, "tipo": "Obra fictícia", "gravidade": 1,
               "inicio": "2026-11-01", "fim": "2026-11-14"}
        resultado = self.executar([reg], "--resumo")
        self.assertEqual(resultado.returncode, 2)
        self.assertEqual(resultado.stdout, "")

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

    def test_data_de_consulta_no_resumo_sem_editar_entrada(self):
        base = {"local": "Rua fictícia", "tipo": "Obra fictícia",
                "inicio": "2026-11-13", "fim": "2026-11-14", "gravidade": 3}
        resultado = self.executar([base], "--resumo", "--data", "2026-11-14")
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        self.assertEqual(json.loads(resultado.stdout), {"ativas": 1, "por_gravidade": [
            {"gravidade": 3, "quantidade": 1},
            {"gravidade": 2, "quantidade": 0},
            {"gravidade": 1, "quantidade": 0},
        ]})
        for filtros, dia in (({}, "2026-02-30"), ({"data": "inválida"}, "2026-11-14")):
            invalido = self.executar([base], "--resumo", "--data", dia, **filtros)
            self.assertEqual(invalido.returncode, 2)
            self.assertEqual(invalido.stdout, "")
