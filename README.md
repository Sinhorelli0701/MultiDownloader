# MultiDownloader

Downloader de mídia com interface gráfica para Linux, focado em simplicidade e suporte amplo a plataformas. Baixa vídeos, áudios, imagens e itens do Steam Workshop (incluindo Wallpaper Engine) direto para a pasta que você escolher.

---

## Interface

Tema escuro com paleta preta e roxo, construído com CustomTkinter.

- Detecção automática do tipo de conteúdo ao colar o link
- Segmented buttons para escolha do modo de download
- Credenciais Steam salvas com segurança via sistema de keyring do OS
- Log de saída em tempo real
- Pasta de destino configurável e persistente

---

## Plataformas suportadas

| Categoria | Sites |
|---|---|
| **Vídeo / Áudio** | YouTube, Twitch, TikTok, Reddit, Vimeo, SoundCloud, Spotify, Bilibili, Rumble, Kick, Odysee, Dailymotion, Bandcamp, Mixcloud, PeerTube, Streamable, Facebook, e mais |
| **Galerias de imagem** | DeviantArt, ArtStation, Pixiv, Instagram, Twitter/X, Bluesky, Tumblr, Imgur, Flickr, Danbooru, Gelbooru, FurAffinity, Newgrounds, SteamGridDB, e mais |
| **Steam** | Workshop (Wallpaper Engine e outros), Steam Community |
| **Arquivo direto** | Qualquer URL terminando em `.mp4`, `.jpg`, `.zip`, `.exe`, etc. |

---

## Modos de download

- **Vídeo** — yt-dlp com seleção de qualidade (Melhor, 1080p, 720p, 480p, 360p)
- **Áudio** — extração via yt-dlp nos formatos mp3, m4a, opus, wav ou flac
- **Imagens** — gallery-dl para galerias e perfis inteiros
- **Workshop** — steamctl com suporte a login anônimo e autenticado (Steam Guard via UI)

---

## Requisitos

### Python
```
Python 3.10+
```

### Dependências Python
```bash
pip install customtkinter pexpect keyring
```

### Ferramentas externas (devem estar no PATH)
```bash
# yt-dlp
pip install yt-dlp
# ou
wget https://github.com/yt-dlp/yt-dlp/releases/latest/download/yt-dlp -O ~/.local/bin/yt-dlp && chmod +x ~/.local/bin/yt-dlp

# gallery-dl
pip install gallery-dl

# steamctl (para Steam Workshop)
pip install steamctl
```

---

## Como usar

### Interface gráfica
```bash
python3 downloader_gui.py
```
Ou execute o binário compilado diretamente:
```bash
./Downloader
```

### CLI
```bash
python3 downloader.py
```

---

## Steam Workshop / Wallpaper Engine

Para baixar itens do Workshop, o app tenta primeiro login **anônimo** (funciona para a maioria dos itens públicos). Se falhar, abre uma janela de login com suporte a:

- Senha da conta Steam
- Steam Guard (app autenticador ou e-mail)
- Steam Web API Key

As credenciais podem ser salvas com segurança no keyring do sistema (GNOME Keyring / KWallet).

Os arquivos são baixados diretamente na pasta de destino configurada. Para integração com o [wallpaper-engine-kde-plugin](https://github.com/catsout/wallpaper-engine-kde-plugin), configure o destino como:
```
~/.var/app/com.valvesoftware.Steam/.local/share/Steam/steamapps/workshop/content/431960
```

---

## Compilar o executável

```bash
pip install pyinstaller
pyinstaller --onefile --windowed --name Downloader downloader_gui.py
# O binário gerado estará em dist/Downloader
```

---

## Estrutura do projeto

```
MultiDownloader/
├── downloader.py        # Versão CLI
├── downloader_gui.py    # Versão GUI (CustomTkinter)
├── Downloader           # Binário compilado (não versionado)
└── Wallpapers/          # Symlink local para o diretório do Workshop
```

---

## Licença

MIT
