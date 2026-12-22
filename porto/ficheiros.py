"""Onde guardar os ficheiros gerados e como abri-los."""

import os
import re
import shutil
import subprocess


def caminho_saida(base):
    """Devolve um caminho gravável e sempre único.

    WinError 5 acontece quando o PDF anterior está aberto no Chrome: o Windows
    bloqueia o ficheiro e o reportlab não o consegue sobrescrever. Evita-se com:
      1. pasta em Documentos (nunca junto ao script, que pode estar protegido);
      2. nome com marca temporal, pelo que nunca colide com um ficheiro aberto.
    """
    from datetime import datetime

    candidatas = [
        os.path.join(os.path.expanduser("~"), "Documents", "Memorias Porto"),
        os.path.join(os.path.expanduser("~"), "Documentos", "Memorias Porto"),
        os.path.join(os.getcwd(), "saida_pdf"),
        os.path.join(os.environ.get("TEMP", "/tmp"), "Memorias Porto"),
    ]
    pasta = None
    for c in candidatas:
        try:
            os.makedirs(c, exist_ok=True)
            teste = os.path.join(c, ".escrita_ok")
            with open(teste, "w") as fh:
                fh.write("x")
            os.remove(teste)
            pasta = c
            break
        except Exception:
            continue
    if pasta is None:
        pasta = os.getcwd()
    carimbo = datetime.now().strftime("%H%M%S")
    return os.path.join(pasta, f"{base}_{carimbo}.pdf")


def guardar_certificado(origem, nome, pasta):
    """Copia o PDF de um transportista para `pasta` com o nome dado e devolve o nome do ficheiro.

    Não substitui um que já exista: quem chama decide o que fazer (FileExistsError).
    """
    limpo = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "", nome).strip(" .")
    if limpo.lower().endswith(".pdf"):
        limpo = limpo[:-4].strip(" .")
    if not limpo:
        raise ValueError("Indica o nome do transportista.")
    ficheiro = limpo + ".pdf"
    destino = os.path.join(pasta, ficheiro)
    if os.path.exists(destino):
        raise FileExistsError(f"Já existe um transportista chamado «{limpo}».")
    os.makedirs(pasta, exist_ok=True)
    shutil.copyfile(origem, destino)
    return ficheiro


def abrir_en_chrome(path):
    """Windows: abre el PDF en Chrome; si no está, usa el visor por defecto."""
    path = os.path.abspath(path)
    rutas = [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        os.path.expanduser(r"~\AppData\Local\Google\Chrome\Application\chrome.exe"),
    ]
    for chrome in rutas:
        if os.path.exists(chrome):
            subprocess.Popen([chrome, path])
            return "chrome"
    try:
        os.startfile(path)
        return "visor"  # Windows
    except AttributeError:
        subprocess.Popen(["xdg-open", path])
        return "visor"
