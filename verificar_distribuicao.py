"""Reproduz o pacote, valida a CLI extraída e mede dados sintéticos."""
import csv
import hashlib
import io
import json
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile
from time import perf_counter
from urllib.parse import urlparse, parse_qs
from zipfile import ZipFile
from empacotar import empacotar, FILES


def verificar():
    with tempfile.TemporaryDirectory() as pasta:
        root = Path(pasta)
        a, b = root / "a.zip", root / "b.zip"
        digest = empacotar(a)
        assert digest == empacotar(b) and a.read_bytes() == b.read_bytes()
        extraido = root / "extraido"
        with ZipFile(a) as archive:
            assert archive.testzip() is None and set(archive.namelist()) == set(FILES)
            archive.extractall(extraido)
        print(f"ZIP: {a.stat().st_size} bytes SHA256 {digest}", flush=True)
        subprocess.run([sys.executable, "-m", "unittest", "discover", "-q"],
                       cwd=extraido, check=True)
        example = extraido / "exemplo.json"
        original = hashlib.sha256(example.read_bytes()).hexdigest()
        command = [sys.executable, str(extraido / "app.py")]
        dados = json.loads(example.read_bytes())
        detail = json.loads(subprocess.check_output(command + [str(example)]))
        assert detail["ativas"] == 1
        row = detail["ocorrencias"][0]
        url = urlparse(row["google_maps"])
        assert (url.scheme, url.netloc, url.path) == ("https", "www.google.com", "/maps/search/")
        assert parse_qs(url.query)["query"] == [row["local"]]
        summary = json.loads(subprocess.check_output(command + [str(example), "--resumo"]))
        assert summary == {"ativas": 1, "por_gravidade": [
            {"gravidade": 3, "quantidade": 0}, {"gravidade": 2, "quantidade": 1},
            {"gravidade": 1, "quantidade": 0}]}
        csv_text = subprocess.check_output(command + [str(example), "--csv"]).decode()
        assert len(list(csv.DictReader(io.StringIO(csv_text), delimiter=";"))) == 1
        assert json.loads(subprocess.check_output(command + ["-", "--tipo", "OBRA"],
                                                  input=example.read_bytes())) == detail
        assert json.loads(subprocess.check_output(command + [str(example), "--data", "2026-11-11"]))["ativas"] == 1
        assert hashlib.sha256(example.read_bytes()).hexdigest() == original
        print(f"SHA256 entrada intacta: {original}", flush=True)
        for n in (10, 100, 1000, 5000):
            dados["ocorrencias"] = [{"local": f"Via fictícia {i}", "tipo": "obra",
                                    "inicio": "2026-11-14", "fim": "2026-11-14", "gravidade": 2}
                                   for i in range(n)]
            payload = json.dumps(dados).encode()
            assert len(payload) <= 1_000_000
            durations = []
            for _ in range(5):
                start = perf_counter()
                result = subprocess.check_output(command + ["-", "--resumo"], input=payload)
                durations.append((perf_counter() - start) * 1000)
                assert json.loads(result)["ativas"] == n
            print(f"{n} registros / {len(payload)} bytes: mediana {statistics.median(durations):.2f} ms")


if __name__ == "__main__":
    verificar()
