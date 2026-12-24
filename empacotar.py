"""Gera ZIP fonte reproduzível, sem incorporar dados do operador."""
import argparse
import hashlib
from pathlib import Path
from zipfile import ZIP_STORED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parent
VERSION = "1.0.0"
FILES = (
    "LICENSE", "README.md", "CHANGELOG.md", "app.py", "relatorio_csv.py",
    "exemplo.json", "docs/ENGENHARIA_REVERSA.md", "docs/PRIVACIDADE_LOCALIZACAO.md",
    ".github/workflows/tests.yml", ".gitignore",
    "empacotar.py", "verificar_distribuicao.py",
    "test_address_validation.py", "test_app.py", "test_inactive_records.py",
    "test_nova_funcao.py", "test_occurrence_bounds.py", "test_regressoes.py",
    "test_resumo.py", "test_saida_csv.py", "test_stdin.py",
    "test_texto_unicode.py", "test_tipos_cli.py", "test_privacidade.py",
)


def empacotar(destino):
    with ZipFile(destino, "x", compression=ZIP_STORED) as archive:
        for name in sorted(FILES):
            path = ROOT / name
            if path.is_symlink() or not path.is_file():
                raise ValueError(f"Fonte inválida no manifesto: {name}")
            info = ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, path.read_bytes())
    return hashlib.sha256(Path(destino).read_bytes()).hexdigest()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destino", nargs="?", default=f"mapa-ocorrencias-transito-{VERSION}.zip")
    args = parser.parse_args()
    print(empacotar(args.destino))
