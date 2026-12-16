"""Avvio di llama.cpp per una sessione CyberDesk locale."""
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parent
BASE = "http://127.0.0.1:18261"


def locate(variable, pattern):
    if path := os.getenv(variable):
        return Path(path).expanduser()
    paths = sorted(Path.home().glob(pattern))
    if not paths:
        sys.exit(f"Percorso mancante. Imposta {variable} come indicato nel README.")
    return paths[0]


def main():
    binary = os.getenv("LLAMA_SERVER") or shutil.which("llama-server") or locate(
        "LLAMA_SERVER", "llama/*/build-vulkan/bin/llama-server")
    model = ROOT / "gemma-4-E4B-it-Q4_0.gguf"
    if os.getenv("DESK_GGUF") or not model.is_file():
        model = locate("DESK_GGUF", ".cache/huggingface/hub/models--ggml-org--gemma-4-E4B-it-GGUF/snapshots/*/gemma-4-E4B-it-Q4_0.gguf")
    if not model.is_file():
        sys.exit("File Gemma mancante. Controlla il percorso DESK_GGUF.")
    env = dict(os.environ, DESK_MODEL="cyberdesk", DESK_URL=BASE+"/v1/chat/completions", DESK_LLAMA_CPP="1",
               DESK_READ_TIMEOUT=os.getenv("DESK_READ_TIMEOUT", "240"))
    env.pop("DESK_KEY", None)
    # Lascia la CPU disponibile al client e al server MCP durante la generazione.
    cmd = [str(binary), "-m", str(model), "-a", "cyberdesk", "--host", "127.0.0.1",
           "--port", "18261", "-c", "4096", "-np", "1", "-t", "4", "-ngl", "0",
           "--poll", "0", "--reasoning", "off", "--reasoning-budget", "0"]
    print("Avvio del modello locale…", flush=True)
    with open(ROOT/"llama.log", "w") as log:
        proc = subprocess.Popen(cmd, stdout=log, stderr=log)
        try:
            for _ in range(120):
                if proc.poll() is not None:
                    sys.exit("Avvio fallito. Consulta llama.log e controlla la porta 18261.")
                try:
                    if httpx.get(BASE+"/health", timeout=1, trust_env=False).is_success:
                        break
                except httpx.HTTPError:
                    pass
                time.sleep(1)
            else:
                sys.exit("Modello non pronto. Consulta llama.log.")
            print("CyberDesk · Gemma locale · Invio per uscire")
            print("Esempi: Mostra asset 3 | Apri incidente per alert 1 | Chiudi incidente 1")
            while question := input("Domanda > ").strip():
                subprocess.run([sys.executable, "cli.py", "--chat", question], cwd=ROOT, env=env)
        finally:
            proc.terminate()
            proc.wait()


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("Sessione terminata.")
