import subprocess
import sys
import os
import re
import urllib.request
import urllib.parse


# --- Detecção de site ---

GALERIA_SITES = [
    "steamgriddb.com",
    "deviantart.com",
    "pixiv.net",
    "artstation.com",
    "imgur.com",
    "flickr.com",
    "instagram.com",
    "pinterest.com",
    "danbooru.donmai.us",
    "gelbooru.com",
    "rule34.xxx",
    "tumblr.com",
    "twitter.com", "x.com",
    "bsky.app",
    "weibo.com",
    "furaffinity.net",
    "newgrounds.com",
]

VIDEO_SITES = [
    "youtube.com", "youtu.be",
    "twitch.tv",
    "soundcloud.com",
    "spotify.com",
    "vimeo.com",
    "dailymotion.com",
    "facebook.com", "fb.watch",
    "tiktok.com",
    "reddit.com",
    "bilibili.com",
    "niconico.jp", "nicovideo.jp",
    "bandcamp.com",
    "odysee.com",
    "rumble.com",
    "kick.com",
    "mixcloud.com",
    "peertube",
    "streamable.com",
    "pornhub.com",
    "xvideos.com",
    "xhamster.com",
    "steam.tv",
    "store.steampowered.com",
]

EXTENSOES_DIRETAS = (
    ".mp4", ".mp3", ".avi", ".mkv", ".mov", ".flv", ".webm",
    ".wav", ".flac", ".ogg", ".m4a", ".aac",
    ".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp", ".svg",
    ".pdf", ".zip", ".rar", ".7z", ".tar", ".gz",
    ".exe", ".dmg", ".deb", ".rpm", ".apk",
)

def extrair_workshop_id(url):
    """Extrai o ID do item de Workshop de uma URL steamcommunity.com/sharedfiles/filedetails."""
    m = re.search(r"[?&]id=(\d+)", url)
    return m.group(1) if m else None


def eh_url_workshop(url):
    parsed = urllib.parse.urlparse(url)
    host = parsed.netloc.lower().lstrip("www.")
    return "steamcommunity.com" in host and "sharedfiles" in parsed.path


def detectar_tipo_site(url):
    if eh_url_workshop(url):
        return "workshop"
    host = urllib.parse.urlparse(url).netloc.lower().lstrip("www.")
    for dominio in GALERIA_SITES:
        if dominio in host:
            return "galeria"
    for dominio in VIDEO_SITES:
        if dominio in host:
            return "video"
    if "steamcommunity.com" in host:
        return "steam_generico"
    caminho = urllib.parse.urlparse(url).path.lower()
    if any(caminho.endswith(ext) for ext in EXTENSOES_DIRETAS):
        return "direto"
    return "generico"


# --- Helpers de menu ---

def limpar_tela():
    os.system("clear" if os.name == "posix" else "cls")


def escolher_qualidade_video():
    print("\nQualidade do vídeo:")
    print("  1) Melhor qualidade disponível")
    print("  2) 1080p")
    print("  3) 720p")
    print("  4) 480p")
    print("  5) 360p")
    opcao = input("Escolha (1-5) [padrão: 1]: ").strip() or "1"
    qualidades = {
        "1": "bestvideo+bestaudio/best",
        "2": "bestvideo[height<=1080]+bestaudio/best[height<=1080]",
        "3": "bestvideo[height<=720]+bestaudio/best[height<=720]",
        "4": "bestvideo[height<=480]+bestaudio/best[height<=480]",
        "5": "bestvideo[height<=360]+bestaudio/best[height<=360]",
    }
    return qualidades.get(opcao, qualidades["1"])


def escolher_formato_audio():
    print("\nFormato do áudio:")
    print("  1) mp3")
    print("  2) m4a")
    print("  3) opus")
    print("  4) wav")
    print("  5) flac")
    opcao = input("Escolha (1-5) [padrão: 1]: ").strip() or "1"
    formatos = {"1": "mp3", "2": "m4a", "3": "opus", "4": "wav", "5": "flac"}
    return formatos.get(opcao, "mp3")


# --- Funções de download ---

def baixar_workshop(url):
    """Baixa um item do Steam Workshop usando steamctl."""
    workshop_id = extrair_workshop_id(url)
    if not workshop_id:
        print("\n✗ Não foi possível extrair o ID do item de Workshop.")
        return False

    pasta = os.path.join(os.path.expanduser("~"), "Downloads", workshop_id)
    os.makedirs(pasta, exist_ok=True)

    print(f"\n  ID do Workshop: {workshop_id}")
    print(f"  Destino: {pasta}")
    print("\n" + "-" * 54)
    print("  Nota: steamctl tentará login anônimo primeiro.")
    print("  Se falhar, você precisará de login com sua conta Steam.")
    print("-" * 54 + "\n")

    # Tenta anônimo primeiro (funciona para a maioria dos itens públicos)
    cmd = [
        "steamctl", "--anonymous",
        "workshop", "download",
        "--output", pasta,
        workshop_id,
    ]
    resultado = subprocess.run(cmd)

    if resultado.returncode == 0:
        print(f"\n✓ Wallpaper/item baixado em: {pasta}")
        return True

    # Se falhou, tenta com login
    print("\nLogin anônimo falhou. É necessário login com conta Steam.")
    usuario = input("Usuário Steam (ou Enter para cancelar): ").strip()
    if not usuario:
        print("Download cancelado.")
        return False

    cmd_login = [
        "steamctl", "--user", usuario,
        "workshop", "download",
        "--output", pasta,
        workshop_id,
    ]
    resultado2 = subprocess.run(cmd_login)
    if resultado2.returncode == 0:
        print(f"\n✓ Item baixado em: {pasta}")
        return True

    print("\n✗ Falha no download. Verifique suas credenciais ou tente novamente.")
    return False


def baixar_ytdlp(url, modo):
    pasta = os.path.join(os.path.expanduser("~"), "Downloads")
    os.makedirs(pasta, exist_ok=True)
    template = os.path.join(pasta, "%(title)s.%(ext)s")

    if modo == "audio":
        fmt = escolher_formato_audio()
        cmd = [
            "yt-dlp",
            "--extract-audio", "--audio-format", fmt, "--audio-quality", "0",
            "--output", template, "--no-playlist", url,
        ]
    else:
        qual = escolher_qualidade_video()
        cmd = [
            "yt-dlp",
            "--format", qual, "--merge-output-format", "mp4",
            "--output", template, "--no-playlist", url,
        ]

    print(f"\nBaixando para: {pasta}\n" + "-" * 54)
    ok = subprocess.run(cmd).returncode == 0
    print("\n✓ Concluído!" if ok else "\n✗ Falha. Verifique o link.")
    return ok


def baixar_gallery_dl(url):
    pasta = os.path.join(os.path.expanduser("~"), "Downloads")
    os.makedirs(pasta, exist_ok=True)
    cmd = ["gallery-dl", "--dest", pasta, url]
    print(f"\nBaixando imagens para: {pasta}\n" + "-" * 54)
    ok = subprocess.run(cmd).returncode == 0
    print("\n✓ Concluído!" if ok else "\n✗ Falha. Verifique o link.")
    return ok


def baixar_direto(url):
    pasta = os.path.join(os.path.expanduser("~"), "Downloads")
    os.makedirs(pasta, exist_ok=True)
    nome_arquivo = os.path.basename(urllib.parse.urlparse(url).path) or "download"
    destino = os.path.join(pasta, nome_arquivo)

    print(f"\nBaixando arquivo para: {destino}\n" + "-" * 54)
    try:
        headers = {"User-Agent": "Mozilla/5.0"}
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req) as resp:
            total = int(resp.headers.get("Content-Length", 0))
            baixado = 0
            with open(destino, "wb") as f:
                while True:
                    bloco = resp.read(65536)
                    if not bloco:
                        break
                    f.write(bloco)
                    baixado += len(bloco)
                    if total:
                        pct = baixado * 100 // total
                        print(f"\r  {pct}% ({baixado // 1024} KB)", end="", flush=True)
        print(f"\n✓ Salvo em: {destino}")
        return True
    except Exception as e:
        print(f"\n✗ Erro: {e}")
        return False


def tentar_tudo(url):
    print("\nTentando com yt-dlp...")
    cmd = ["yt-dlp", "--output",
           os.path.join(os.path.expanduser("~"), "Downloads", "%(title)s.%(ext)s"),
           "--no-playlist", url]
    if subprocess.run(cmd).returncode == 0:
        print("\n✓ Concluído!")
        return True

    print("\nyt-dlp falhou. Tentando com gallery-dl...")
    if subprocess.run(["gallery-dl", "--dest",
                       os.path.join(os.path.expanduser("~"), "Downloads"), url]).returncode == 0:
        print("\n✓ Concluído!")
        return True

    print("\nAmbas falharam. Tentando download direto...")
    return baixar_direto(url)


# --- Processamento por tipo ---

def processar(url):
    tipo = detectar_tipo_site(url)

    if tipo == "workshop":
        print("  → Steam Workshop / Wallpaper Engine detectado.")
        print("\nO que deseja fazer?")
        print("  1) Baixar item do Workshop (arquivos originais)")
        print("  2) Baixar vídeo de preview (yt-dlp)")
        escolha = input("Escolha (1-2) [padrão: 1]: ").strip() or "1"
        if escolha == "2":
            baixar_ytdlp(url, "video")
        else:
            baixar_workshop(url)

    elif tipo == "steam_generico":
        print("  → Steam Community detectado.")
        print("\nO que deseja baixar?")
        print("  1) Vídeo/broadcast (yt-dlp)")
        print("  2) Imagens (gallery-dl)")
        print("  3) Tentar tudo automaticamente")
        escolha = input("Escolha (1-3) [padrão: 1]: ").strip() or "1"
        if escolha == "2":
            baixar_gallery_dl(url)
        elif escolha == "3":
            tentar_tudo(url)
        else:
            baixar_ytdlp(url, "video")

    elif tipo == "galeria":
        print("  → Site de galeria/imagem detectado.")
        print("\nO que deseja baixar?")
        print("  1) Imagens (gallery-dl)")
        print("  2) Vídeo/áudio (yt-dlp)")
        escolha = input("Escolha (1-2) [padrão: 1]: ").strip() or "1"
        if escolha == "2":
            modo = "audio" if input("\nÁudio ou vídeo? (a/v) [padrão: v]: ").strip().lower() == "a" else "video"
            baixar_ytdlp(url, modo)
        else:
            baixar_gallery_dl(url)

    elif tipo == "direto":
        print("  → Link direto para arquivo detectado.")
        print("\nO que deseja fazer?")
        print("  1) Baixar arquivo diretamente")
        print("  2) Tentar com yt-dlp")
        escolha = input("Escolha (1-2) [padrão: 1]: ").strip() or "1"
        if escolha == "2":
            baixar_ytdlp(url, "video")
        else:
            baixar_direto(url)

    elif tipo == "video":
        print("  → Site de vídeo/áudio reconhecido.")
        print("\nO que deseja baixar?")
        print("  1) Áudio")
        print("  2) Vídeo")
        print("  3) Imagens (gallery-dl)")
        print("  4) Tentar tudo automaticamente")
        escolha = input("Escolha (1-4): ").strip()
        if escolha == "1":
            baixar_ytdlp(url, "audio")
        elif escolha == "3":
            baixar_gallery_dl(url)
        elif escolha == "4":
            tentar_tudo(url)
        else:
            baixar_ytdlp(url, "video")

    else:
        print("  → Site desconhecido.")
        print("\nO que deseja baixar?")
        print("  1) Áudio")
        print("  2) Vídeo")
        print("  3) Imagens (gallery-dl)")
        print("  4) Tentar tudo automaticamente")
        escolha = input("Escolha (1-4): ").strip()
        if escolha == "1":
            baixar_ytdlp(url, "audio")
        elif escolha == "3":
            baixar_gallery_dl(url)
        elif escolha == "4":
            tentar_tudo(url)
        else:
            baixar_ytdlp(url, "video")


def validar_url(url):
    return bool(re.match(r"https?://\S+", url.strip()))


def main():
    limpar_tela()
    print("=" * 54)
    print("            DOWNLOADER DE MÍDIA")
    print("=" * 54)
    print("  YouTube · Twitch · SoundCloud · Reddit · TikTok")
    print("  Steam Workshop · Wallpaper Engine · SteamGridDB")
    print("  DeviantArt · ArtStation · Pixiv · Instagram · ...")
    print("=" * 54)

    while True:
        url = input("\nCole o link (ou 'sair'): ").strip()

        if url.lower() in ("sair", "exit", "q"):
            print("Até mais!")
            sys.exit(0)

        if not validar_url(url):
            print("Link inválido. Deve começar com http:// ou https://")
            continue

        processar(url)

        continuar = input("\nBaixar outro? (s/n) [padrão: s]: ").strip().lower()
        if continuar in ("n", "nao", "não", "no"):
            print("Até mais!")
            break


if __name__ == "__main__":
    main()
