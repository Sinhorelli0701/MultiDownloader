import customtkinter as ctk
import threading
import subprocess
import os
import re
import json
import urllib.parse
import urllib.request
import keyring
import pexpect

# ── Paleta ───────────────────────────────────────────────
BG_APP      = "#080810"
BG_CARD     = "#0e0820"
BG_FIELD    = "#150b2a"
BORDER      = "#2b1758"
BTN_MAIN    = "#5b21b6"
BTN_HOVER   = "#6d28d9"
ACCENT      = "#7c3aed"
HIGHLIGHT   = "#a78bfa"
TXT_MAIN    = "#ede9fe"
TXT_SUB     = "#9d8fba"
TXT_DIM     = "#584c78"
C_GREEN     = "#10b981"
C_RED       = "#f87171"
C_ORANGE    = "#fb923c"
C_BLUE      = "#60a5fa"

# ── Credenciais Steam ────────────────────────────────────
CONFIG_PATH = os.path.join(os.path.expanduser("~"), ".config", "downloader_gui.json")
KEYRING_APP = "downloader_gui"


def carregar_config():
    try:
        with open(CONFIG_PATH) as f:
            return json.load(f)
    except Exception:
        return {}


def salvar_config(dados):
    os.makedirs(os.path.dirname(CONFIG_PATH), exist_ok=True)
    with open(CONFIG_PATH, "w") as f:
        json.dump(dados, f)


def salvar_credenciais_steam(usuario, senha, apikey):
    keyring.set_password(KEYRING_APP, f"steam_senha_{usuario}", senha)
    keyring.set_password(KEYRING_APP, "steam_apikey", apikey)


def carregar_senha_steam(usuario):
    return keyring.get_password(KEYRING_APP, f"steam_senha_{usuario}") or ""


def carregar_apikey_steam():
    return keyring.get_password(KEYRING_APP, "steam_apikey") or ""


def apagar_credenciais_steam(usuario):
    for chave in (f"steam_senha_{usuario}", "steam_apikey"):
        try:
            keyring.delete_password(KEYRING_APP, chave)
        except Exception:
            pass


# ── Detecção de site ─────────────────────────────────────
GALERIA_SITES = [
    "steamgriddb.com", "deviantart.com", "pixiv.net", "artstation.com",
    "imgur.com", "flickr.com", "instagram.com", "pinterest.com",
    "danbooru.donmai.us", "gelbooru.com", "rule34.xxx", "tumblr.com",
    "twitter.com", "x.com", "bsky.app", "weibo.com", "furaffinity.net", "newgrounds.com",
]

VIDEO_SITES = [
    "youtube.com", "youtu.be", "twitch.tv", "soundcloud.com", "spotify.com",
    "vimeo.com", "dailymotion.com", "facebook.com", "fb.watch", "tiktok.com",
    "reddit.com", "bilibili.com", "niconico.jp", "nicovideo.jp", "bandcamp.com",
    "odysee.com", "rumble.com", "kick.com", "mixcloud.com", "peertube",
    "streamable.com", "pornhub.com", "xvideos.com", "xhamster.com",
    "steam.tv", "store.steampowered.com",
]

EXTENSOES_DIRETAS = (
    ".mp4", ".mp3", ".avi", ".mkv", ".mov", ".flv", ".webm",
    ".wav", ".flac", ".ogg", ".m4a", ".aac",
    ".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp",
    ".pdf", ".zip", ".rar", ".7z", ".exe", ".apk",
)

TIPO_INFO = {
    "workshop":       ("Steam Workshop / Wallpaper Engine", HIGHLIGHT),
    "steam_generico": ("Steam Community",                   C_BLUE),
    "video":          ("Site de vídeo / áudio",             C_GREEN),
    "galeria":        ("Galeria de imagens",                C_ORANGE),
    "direto":         ("Arquivo direto",                    "#c084fc"),
    "generico":       ("Site desconhecido",                 TXT_DIM),
}


def extrair_workshop_id(url):
    m = re.search(r"[?&]id=(\d+)", url)
    return m.group(1) if m else None


def eh_url_workshop(url):
    parsed = urllib.parse.urlparse(url)
    host = parsed.netloc.lower().lstrip("www.")
    return "steamcommunity.com" in host and "sharedfiles" in parsed.path


def detectar_tipo(url):
    if eh_url_workshop(url):
        return "workshop"
    host = urllib.parse.urlparse(url).netloc.lower().lstrip("www.")
    for d in GALERIA_SITES:
        if d in host:
            return "galeria"
    for d in VIDEO_SITES:
        if d in host:
            return "video"
    if "steamcommunity.com" in host:
        return "steam_generico"
    if any(urllib.parse.urlparse(url).path.lower().endswith(e) for e in EXTENSOES_DIRETAS):
        return "direto"
    return "generico"


# ── Janela de login Steam ────────────────────────────────
class JanelaLoginSteam(ctk.CTkToplevel):
    def __init__(self, parent, config):
        super().__init__(parent)
        self.title("Login Steam — MultiDownloader")
        self.geometry("420x570")
        self.resizable(False, False)
        self.configure(fg_color=BG_APP)
        self.grab_set()
        self.resultado = None

        usuario_salvo  = config.get("steam_usuario", "")
        senha_salva    = carregar_senha_steam(usuario_salvo) if usuario_salvo else ""
        apikey_salva   = carregar_apikey_steam()
        tem_creds      = bool(usuario_salvo and senha_salva and apikey_salva)

        # Cabeçalho
        hdr = ctk.CTkFrame(self, fg_color=BG_CARD, corner_radius=0)
        hdr.pack(fill="x")
        ctk.CTkLabel(hdr, text="🔐  Login Steam",
                     font=ctk.CTkFont(size=18, weight="bold"),
                     text_color=HIGHLIGHT).pack(pady=(18, 4))
        msg = (f"Credenciais salvas para '{usuario_salvo}'" if tem_creds
               else "Necessário para itens do Workshop.")
        ctk.CTkLabel(hdr, text=msg,
                     text_color=C_GREEN if tem_creds else TXT_SUB,
                     font=ctk.CTkFont(size=11)).pack(pady=(0, 14))

        # Formulário
        form = ctk.CTkFrame(self, fg_color="transparent")
        form.pack(fill="x", padx=28, pady=(16, 0))

        def campo(label_text, show=None, placeholder=""):
            ctk.CTkLabel(form, text=label_text, anchor="w",
                         text_color=TXT_SUB, font=ctk.CTkFont(size=12)).pack(fill="x")
            e = ctk.CTkEntry(form, height=38, show=show or "",
                             placeholder_text=placeholder,
                             fg_color=BG_FIELD, border_color=BORDER,
                             text_color=TXT_MAIN, corner_radius=8)
            e.pack(fill="x", pady=(3, 12))
            return e

        self.entry_usuario = campo("Usuário Steam")
        if usuario_salvo:
            self.entry_usuario.insert(0, usuario_salvo)
        self.entry_usuario.bind("<FocusOut>", self._ao_sair_usuario)

        self.entry_senha = campo("Senha", show="●")
        if senha_salva:
            self.entry_senha.insert(0, senha_salva)

        ctk.CTkLabel(form, text="Steam Guard  (deixe vazio se não usar)", anchor="w",
                     text_color=TXT_SUB, font=ctk.CTkFont(size=12)).pack(fill="x")
        ctk.CTkLabel(form, text="  Código muda a cada 30 s — sempre digite na hora.",
                     text_color=C_ORANGE, font=ctk.CTkFont(size=10), anchor="w").pack(fill="x")
        self.entry_guard = ctk.CTkEntry(form, height=38, placeholder_text="Ex: AB12C",
                                        fg_color=BG_FIELD, border_color=BORDER,
                                        text_color=TXT_MAIN, corner_radius=8)
        self.entry_guard.pack(fill="x", pady=(3, 12))

        row_api = ctk.CTkFrame(form, fg_color="transparent")
        row_api.pack(fill="x")
        ctk.CTkLabel(row_api, text="Steam Web API Key",
                     text_color=TXT_SUB, font=ctk.CTkFont(size=12)).pack(side="left")
        ctk.CTkLabel(row_api, text="   steamcommunity.com/dev/apikey",
                     text_color=ACCENT, font=ctk.CTkFont(size=10)).pack(side="left")
        self.entry_apikey = ctk.CTkEntry(form, height=38,
                                         placeholder_text="Cole sua API Key aqui",
                                         fg_color=BG_FIELD, border_color=BORDER,
                                         text_color=TXT_MAIN, corner_radius=8)
        self.entry_apikey.pack(fill="x", pady=(3, 0))
        if apikey_salva:
            self.entry_apikey.insert(0, apikey_salva)

        # Rodapé
        btm = ctk.CTkFrame(self, fg_color="transparent")
        btm.pack(fill="x", padx=28, pady=(12, 0))
        self.var_lembrar = ctk.BooleanVar(value=tem_creds or bool(usuario_salvo))
        ctk.CTkCheckBox(btm, text="Lembrar credenciais", variable=self.var_lembrar,
                        fg_color=ACCENT, hover_color=BTN_HOVER,
                        text_color=TXT_SUB).pack(side="left")
        if tem_creds:
            ctk.CTkButton(btm, text="Esquecer", width=84, height=30,
                          fg_color="#7f1d1d", hover_color="#991b1b",
                          text_color=TXT_MAIN, corner_radius=8,
                          command=lambda: self._esquecer(usuario_salvo)).pack(side="right")

        self.label_erro = ctk.CTkLabel(self, text="", text_color=C_RED,
                                        font=ctk.CTkFont(size=11))
        self.label_erro.pack(pady=(8, 0))

        ctk.CTkButton(self, text="Entrar  &  Baixar", height=44,
                      font=ctk.CTkFont(size=13, weight="bold"),
                      fg_color=BTN_MAIN, hover_color=BTN_HOVER,
                      text_color=TXT_MAIN, corner_radius=10,
                      command=self._confirmar).pack(fill="x", padx=28, pady=(10, 22))

        for e in (self.entry_usuario, self.entry_senha, self.entry_guard, self.entry_apikey):
            e.bind("<Return>", lambda _: self._confirmar())

    def _ao_sair_usuario(self, _=None):
        usuario = self.entry_usuario.get().strip()
        if usuario:
            senha = carregar_senha_steam(usuario)
            if senha:
                self.entry_senha.delete(0, "end")
                self.entry_senha.insert(0, senha)

    def _esquecer(self, usuario):
        apagar_credenciais_steam(usuario)
        self.entry_senha.delete(0, "end")
        self.entry_apikey.delete(0, "end")
        self.var_lembrar.set(False)
        self.label_erro.configure(text="Credenciais apagadas.", text_color=C_GREEN)

    def _confirmar(self):
        usuario = self.entry_usuario.get().strip()
        senha   = self.entry_senha.get()
        guard   = self.entry_guard.get().strip()
        apikey  = self.entry_apikey.get().strip()
        if not usuario or not senha:
            self.label_erro.configure(text="Preencha usuário e senha.")
            return
        if not apikey:
            self.label_erro.configure(text="A API Key é obrigatória. Veja o link acima.")
            return
        self.resultado = (usuario, senha, guard, apikey, self.var_lembrar.get())
        self.destroy()


# ── App principal ─────────────────────────────────────────
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("MultiDownloader")
        self.geometry("780x730")
        self.resizable(False, False)
        self.configure(fg_color=BG_APP)
        self._tipo_atual = None
        self._config = carregar_config()
        self._construir_ui()

    # ── Helpers de layout ─────────────────────────────────

    def _card(self, parent, **kw):
        return ctk.CTkFrame(parent, fg_color=BG_CARD, corner_radius=12,
                            border_width=1, border_color=BORDER, **kw)

    def _secao(self, parent, texto):
        ctk.CTkLabel(parent, text=texto, text_color=TXT_DIM,
                     font=ctk.CTkFont(size=10, weight="bold")).pack(
                         anchor="w", padx=4, pady=(10, 2))

    # ── Construção da UI ──────────────────────────────────

    def _construir_ui(self):
        # Cabeçalho
        hdr = ctk.CTkFrame(self, fg_color=BG_CARD, corner_radius=0)
        hdr.pack(fill="x")

        inner = ctk.CTkFrame(hdr, fg_color="transparent")
        inner.pack(pady=(18, 16), padx=28, anchor="w")

        ctk.CTkLabel(inner, text="⬇",
                     font=ctk.CTkFont(size=34), text_color=HIGHLIGHT).pack(side="left", padx=(0, 14))

        col = ctk.CTkFrame(inner, fg_color="transparent")
        col.pack(side="left")
        ctk.CTkLabel(col, text="MultiDownloader",
                     font=ctk.CTkFont(size=23, weight="bold"),
                     text_color=TXT_MAIN).pack(anchor="w")
        ctk.CTkLabel(col,
                     text="YouTube · Twitch · Steam Workshop · SoundCloud · DeviantArt · Pixiv · e muito mais",
                     font=ctk.CTkFont(size=10), text_color=TXT_DIM).pack(anchor="w")

        # Linha separadora
        sep = ctk.CTkFrame(self, height=2, fg_color=BORDER, corner_radius=0)
        sep.pack(fill="x")
        sep.pack_propagate(False)

        # Container principal
        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=22, pady=10)

        # ── Card URL ──────────────────────────────────────
        self._secao(body, "URL DO CONTEÚDO")
        card_url = self._card(body)
        card_url.pack(fill="x", pady=(0, 6))

        row_url = ctk.CTkFrame(card_url, fg_color="transparent")
        row_url.pack(fill="x", padx=14, pady=(14, 6))

        self.entry_url = ctk.CTkEntry(
            row_url,
            placeholder_text="Cole ou digite o link aqui...",
            height=44, font=ctk.CTkFont(size=13),
            fg_color=BG_FIELD, border_color=BORDER, corner_radius=8,
            text_color=TXT_MAIN, placeholder_text_color=TXT_DIM,
        )
        self.entry_url.pack(side="left", fill="x", expand=True, padx=(0, 8))
        self.entry_url.bind("<KeyRelease>", self._ao_digitar)

        ctk.CTkButton(
            row_url, text="Colar", width=76, height=44,
            fg_color=BORDER, hover_color="#3d2070",
            text_color=HIGHLIGHT, corner_radius=8,
            font=ctk.CTkFont(size=12, weight="bold"),
            command=self._colar,
        ).pack(side="left")

        self.label_tipo = ctk.CTkLabel(
            card_url, text="",
            font=ctk.CTkFont(size=11, weight="bold"), height=20,
        )
        self.label_tipo.pack(anchor="w", padx=16, pady=(0, 12))

        # ── Card Modo ─────────────────────────────────────
        self._secao(body, "MODO DE DOWNLOAD")
        card_modo = self._card(body)
        card_modo.pack(fill="x", pady=(0, 6))

        seg_row = ctk.CTkFrame(card_modo, fg_color="transparent")
        seg_row.pack(fill="x", padx=14, pady=(14, 10))

        ctk.CTkLabel(seg_row, text="Baixar como:",
                     text_color=TXT_SUB, font=ctk.CTkFont(size=12)).pack(side="left", padx=(0, 12))

        self.seg_modo = ctk.CTkSegmentedButton(
            seg_row,
            values=["Vídeo", "Áudio", "Imagens", "Workshop"],
            command=self._ao_mudar_modo,
            fg_color=BG_FIELD,
            selected_color=ACCENT,
            selected_hover_color=BTN_HOVER,
            unselected_color=BG_FIELD,
            unselected_hover_color=BORDER,
            text_color=TXT_MAIN,
            font=ctk.CTkFont(size=12),
        )
        self.seg_modo.set("Vídeo")
        self.seg_modo.pack(side="left", fill="x", expand=True)

        # Qualidade + Formato
        qf_row = ctk.CTkFrame(card_modo, fg_color="transparent")
        qf_row.pack(fill="x", padx=14, pady=(0, 14))

        self._lbl_qual = ctk.CTkLabel(qf_row, text="Qualidade:",
                                       text_color=TXT_SUB, font=ctk.CTkFont(size=12))
        self._lbl_qual.pack(side="left", padx=(0, 8))
        self.combo_qualidade = ctk.CTkComboBox(
            qf_row, width=210,
            values=["Melhor disponível", "1080p", "720p", "480p", "360p"],
            fg_color=BG_FIELD, border_color=BORDER,
            button_color=ACCENT, button_hover_color=BTN_HOVER,
            text_color=TXT_MAIN,
            dropdown_fg_color=BG_CARD, dropdown_text_color=TXT_MAIN,
            dropdown_hover_color=BORDER,
        )
        self.combo_qualidade.set("Melhor disponível")
        self.combo_qualidade.pack(side="left", padx=(0, 24))

        self._lbl_fmt = ctk.CTkLabel(qf_row, text="Formato áudio:",
                                      text_color=TXT_DIM, font=ctk.CTkFont(size=12))
        self._lbl_fmt.pack(side="left", padx=(0, 8))
        self.combo_formato = ctk.CTkComboBox(
            qf_row, width=120,
            values=["mp3", "m4a", "opus", "wav", "flac"],
            fg_color=BG_FIELD, border_color=BORDER,
            button_color=BORDER, button_hover_color=BTN_HOVER,
            text_color=TXT_DIM,
            dropdown_fg_color=BG_CARD, dropdown_text_color=TXT_MAIN,
            dropdown_hover_color=BORDER,
            state="disabled",
        )
        self.combo_formato.set("mp3")
        self.combo_formato.pack(side="left")

        # ── Card Destino ──────────────────────────────────
        self._secao(body, "PASTA DE DESTINO")
        card_dest = self._card(body)
        card_dest.pack(fill="x", pady=(0, 10))

        dest_row = ctk.CTkFrame(card_dest, fg_color="transparent")
        dest_row.pack(fill="x", padx=14, pady=12)

        ctk.CTkLabel(dest_row, text="📁", font=ctk.CTkFont(size=16),
                     text_color=TXT_DIM).pack(side="left", padx=(0, 8))
        self.entry_pasta = ctk.CTkEntry(
            dest_row, height=38,
            fg_color=BG_FIELD, border_color=BORDER, corner_radius=8,
            text_color=TXT_MAIN,
        )
        self.entry_pasta.pack(side="left", fill="x", expand=True, padx=(0, 8))
        pasta_salva = self._config.get(
            "pasta_destino", os.path.join(os.path.expanduser("~"), "Downloads"))
        self.entry_pasta.insert(0, pasta_salva)

        ctk.CTkButton(
            dest_row, text="Procurar", width=88, height=38,
            fg_color=BORDER, hover_color="#3d2070",
            text_color=HIGHLIGHT, corner_radius=8,
            font=ctk.CTkFont(size=12),
            command=self._escolher_pasta,
        ).pack(side="left")

        # ── Botão principal ───────────────────────────────
        self.btn_baixar = ctk.CTkButton(
            body, text="⬇   BAIXAR", height=52,
            font=ctk.CTkFont(size=15, weight="bold"),
            fg_color=BTN_MAIN, hover_color=BTN_HOVER,
            text_color=TXT_MAIN, corner_radius=10,
            state="disabled",
            command=self._iniciar_download,
        )
        self.btn_baixar.pack(fill="x", pady=(0, 10))

        # ── Card Log ──────────────────────────────────────
        self._secao(body, "SAÍDA")
        card_log = self._card(body)
        card_log.pack(fill="both", expand=True, pady=(0, 6))

        self.texto_log = ctk.CTkTextbox(
            card_log, height=150,
            font=ctk.CTkFont(family="monospace", size=11),
            fg_color=BG_FIELD, text_color=TXT_MAIN,
            border_width=0, corner_radius=8,
        )
        self.texto_log.pack(fill="both", expand=True, padx=10, pady=10)
        self.texto_log.configure(state="disabled")

        # ── Barra de progresso ────────────────────────────
        self.barra = ctk.CTkProgressBar(
            self, height=5, corner_radius=3,
            fg_color=BG_CARD, progress_color=ACCENT,
        )
        self.barra.pack(fill="x", padx=22, pady=(0, 14))
        self.barra.set(0)

    # ── Eventos ───────────────────────────────────────────

    def _ao_digitar(self, _=None):
        url = self.entry_url.get().strip()
        if re.match(r"https?://\S+", url):
            tipo = detectar_tipo(url)
            self._tipo_atual = tipo
            label, cor = TIPO_INFO.get(tipo, ("Desconhecido", TXT_DIM))
            self.label_tipo.configure(text=f"  ●  {label}", text_color=cor)
            self._ajustar_modo_padrao(tipo)
            self.btn_baixar.configure(state="normal")
        else:
            self.label_tipo.configure(text="")
            self.btn_baixar.configure(state="disabled")
            self._tipo_atual = None

    def _ajustar_modo_padrao(self, tipo):
        if tipo == "workshop":
            self.seg_modo.set("Workshop")
        elif tipo == "galeria":
            self.seg_modo.set("Imagens")
        else:
            self.seg_modo.set("Vídeo")
        self._ao_mudar_modo(None)

    def _ao_mudar_modo(self, _=None):
        modo = self.seg_modo.get()
        is_video = modo == "Vídeo"
        is_audio = modo == "Áudio"

        self._lbl_qual.configure(text_color=TXT_SUB if is_video else TXT_DIM)
        self.combo_qualidade.configure(state="normal" if is_video else "disabled")

        self._lbl_fmt.configure(text_color=TXT_SUB if is_audio else TXT_DIM)
        self.combo_formato.configure(
            state="normal" if is_audio else "disabled",
            button_color=ACCENT if is_audio else BORDER,
            text_color=TXT_MAIN if is_audio else TXT_DIM,
        )

    def _colar(self):
        try:
            texto = self.clipboard_get()
            self.entry_url.delete(0, "end")
            self.entry_url.insert(0, texto)
            self._ao_digitar()
        except Exception:
            pass

    def _escolher_pasta(self):
        from tkinter import filedialog
        pasta = filedialog.askdirectory(initialdir=self.entry_pasta.get())
        if pasta:
            self.entry_pasta.delete(0, "end")
            self.entry_pasta.insert(0, pasta)
            self._config["pasta_destino"] = pasta
            salvar_config(self._config)

    # ── Download ──────────────────────────────────────────

    def _log(self, texto):
        self.after(0, self._log_main, texto)

    def _log_main(self, texto):
        self.texto_log.configure(state="normal")
        self.texto_log.insert("end", texto + "\n")
        self.texto_log.see("end")
        self.texto_log.configure(state="disabled")

    def _iniciar_download(self):
        url  = self.entry_url.get().strip()
        mapa = {"Vídeo": "video", "Áudio": "audio", "Imagens": "imagens", "Workshop": "workshop"}
        modo = mapa.get(self.seg_modo.get(), "video")
        pasta = self.entry_pasta.get().strip() or os.path.join(os.path.expanduser("~"), "Downloads")

        if pasta != self._config.get("pasta_destino"):
            self._config["pasta_destino"] = pasta
            salvar_config(self._config)

        if modo == "workshop":
            self._iniciar_workshop(url, pasta)
            return

        self._comecar_barra()
        threading.Thread(target=self._executar, args=(url, modo, pasta, None), daemon=True).start()

    def _iniciar_workshop(self, url, pasta):
        wid = extrair_workshop_id(url)
        if not wid:
            self._log_main("✗ ID do Workshop não encontrado na URL.")
            return

        usuario_salvo = self._config.get("steam_usuario", "")
        senha_salva   = carregar_senha_steam(usuario_salvo) if usuario_salvo else ""
        apikey_salva  = carregar_apikey_steam()
        tem_creds     = bool(usuario_salvo and senha_salva and apikey_salva)

        self._comecar_barra()
        self._log_main(f"ID do Workshop: {wid}")

        if tem_creds:
            self._log_main(f"Usando credenciais salvas para '{usuario_salvo}'...\n")
            threading.Thread(
                target=self._baixar_workshop_com_login,
                args=(wid, pasta, usuario_salvo, senha_salva, "", apikey_salva),
                daemon=True,
            ).start()
        else:
            self._log_main("Tentando login anônimo...\n")

            def tentar_anonimo():
                destino = os.path.join(pasta, wid)
                os.makedirs(destino, exist_ok=True)
                cmd = ["steamctl", "--anonymous", "workshop", "download", "--output", destino, wid]
                ok = self._rodar_cmd(cmd) == 0
                if ok:
                    self._log("✓ Download concluído!")
                    self.after(0, self._finalizar)
                else:
                    self._log("Login anônimo falhou. Abrindo janela de login Steam...")
                    self.after(0, lambda: self._abrir_login_steam(url, pasta, wid))

            threading.Thread(target=tentar_anonimo, daemon=True).start()

    def _abrir_login_steam(self, url, pasta, wid):
        self._finalizar()
        janela = JanelaLoginSteam(self, self._config)
        self.wait_window(janela)

        if janela.resultado is None:
            self._log_main("Login cancelado.")
            return

        usuario, senha, guard, apikey, lembrar = janela.resultado

        if lembrar:
            self._config["steam_usuario"] = usuario
            salvar_config(self._config)
            salvar_credenciais_steam(usuario, senha, apikey)
        else:
            antigo = self._config.pop("steam_usuario", usuario)
            salvar_config(self._config)
            apagar_credenciais_steam(antigo)

        self._comecar_barra()
        threading.Thread(
            target=self._baixar_workshop_com_login,
            args=(wid, pasta, usuario, senha, guard, apikey),
            daemon=True,
        ).start()

    def _baixar_workshop_com_login(self, wid, pasta, usuario, senha, guard, apikey):
        destino = os.path.join(pasta, wid)
        os.makedirs(destino, exist_ok=True)
        self._log("Configurando API Key...")
        subprocess.run(["steamctl", "webapi", "set-key", apikey], capture_output=True, text=True)
        self._log(f"Fazendo login como '{usuario}'...")

        try:
            child = pexpect.spawn(
                "steamctl",
                ["--user", usuario, "--password", senha,
                 "workshop", "download", "--output", destino, wid],
                timeout=300, encoding="utf-8",
            )
            guard_enviado = False

            while True:
                idx = child.expect([
                    r"Enter 2FA code: ",
                    r"Enter email code: ",
                    r"Incorrect code\. Enter .*: ",
                    r"\n",
                    pexpect.EOF,
                    pexpect.TIMEOUT,
                ], timeout=300)

                texto = ((child.before or "") + (child.after if isinstance(child.after, str) else "")).strip()

                if idx in (0, 1):
                    tipo = "app autenticador" if idx == 0 else "e-mail"
                    self._log(f"Steam Guard pediu código ({tipo})...")
                    if not guard_enviado:
                        guard_enviado = True
                        if guard:
                            codigo = guard
                        elif idx == 0:
                            codigo = self._pedir_guard_na_ui(
                                "Código do app autenticador Steam\n(6 dígitos, muda a cada 30 s):")
                        else:
                            codigo = self._pedir_guard_na_ui("Código enviado para seu e-mail Steam:")
                        child.sendline(codigo or "")

                elif idx == 2:
                    self._log("Código incorreto. Pedindo novo código...")
                    guard_enviado = False
                    child.sendline(self._pedir_guard_na_ui("Código incorreto. Digite novamente:") or "")

                elif idx == 3:
                    if texto:
                        self._log(texto)

                elif idx == 4:
                    for linha in (child.before or "").strip().splitlines():
                        if linha.strip():
                            self._log(linha.strip())
                    break

                elif idx == 5:
                    self._log("✗ Tempo esgotado (300 s).")
                    child.close(force=True)
                    self.after(0, self._finalizar)
                    return

            child.close()
            ok = child.exitstatus == 0
            self._log("\n✓ Download concluído!" if ok else "\n✗ Falha. Verifique usuário/senha/Guard.")

        except Exception as e:
            self._log(f"✗ Erro: {e}")

        self.after(0, self._finalizar)

    def _pedir_guard_na_ui(self, mensagem="Digite o código do Steam Guard:"):
        resultado = [None]
        evento = threading.Event()

        def abrir():
            janela = ctk.CTkToplevel(self)
            janela.title("Steam Guard")
            janela.geometry("360x230")
            janela.resizable(False, False)
            janela.configure(fg_color=BG_APP)
            janela.grab_set()
            janela.lift()
            janela.focus_force()

            ctk.CTkLabel(janela, text="🔒  Steam Guard",
                         font=ctk.CTkFont(size=16, weight="bold"),
                         text_color=HIGHLIGHT).pack(pady=(22, 4))
            ctk.CTkLabel(janela, text=mensagem,
                         font=ctk.CTkFont(size=12), text_color=TXT_SUB).pack(pady=(0, 12))

            entry = ctk.CTkEntry(janela, height=44, font=ctk.CTkFont(size=16),
                                 justify="center", placeholder_text="Ex: AB12C",
                                 fg_color=BG_FIELD, border_color=BORDER,
                                 text_color=TXT_MAIN, corner_radius=8)
            entry.pack(fill="x", padx=30)
            entry.focus()

            def confirmar():
                resultado[0] = entry.get().strip()
                janela.destroy()
                evento.set()

            entry.bind("<Return>", lambda _: confirmar())
            ctk.CTkButton(janela, text="Confirmar", height=40,
                          font=ctk.CTkFont(size=13, weight="bold"),
                          fg_color=BTN_MAIN, hover_color=BTN_HOVER,
                          text_color=TXT_MAIN, corner_radius=8,
                          command=confirmar).pack(fill="x", padx=30, pady=(12, 0))

        self.after(0, abrir)
        evento.wait(timeout=120)
        return resultado[0] or ""

    def _executar(self, url, modo, pasta, _):
        os.makedirs(pasta, exist_ok=True)
        self._log(f"URL: {url}")
        self._log(f"Modo: {modo}  |  Destino: {pasta}\n")
        try:
            if modo == "audio":
                self._baixar_ytdlp(url, pasta, "audio")
            elif modo == "imagens":
                self._baixar_gallery_dl(url, pasta)
            else:
                self._baixar_ytdlp(url, pasta, "video")
        except Exception as e:
            self._log(f"✗ Erro inesperado: {e}")
        self.after(0, self._finalizar)

    def _rodar_cmd(self, cmd):
        proc = subprocess.Popen(
            cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)
        for linha in proc.stdout:
            self._log(linha.rstrip())
        proc.wait()
        return proc.returncode

    def _baixar_ytdlp(self, url, pasta, modo):
        template = os.path.join(pasta, "%(title)s.%(ext)s")
        if modo == "audio":
            fmt = self.combo_formato.get()
            cmd = ["yt-dlp", "--extract-audio", "--audio-format", fmt,
                   "--audio-quality", "0", "--output", template, "--no-playlist", url]
        else:
            mapa = {
                "Melhor disponível": "bestvideo+bestaudio/best",
                "1080p": "bestvideo[height<=1080]+bestaudio/best[height<=1080]",
                "720p":  "bestvideo[height<=720]+bestaudio/best[height<=720]",
                "480p":  "bestvideo[height<=480]+bestaudio/best[height<=480]",
                "360p":  "bestvideo[height<=360]+bestaudio/best[height<=360]",
            }
            qual = mapa.get(self.combo_qualidade.get(), "bestvideo+bestaudio/best")
            cmd = ["yt-dlp", "--format", qual, "--merge-output-format", "mp4",
                   "--output", template, "--no-playlist", url]
        ok = self._rodar_cmd(cmd) == 0
        self._log("\n✓ Concluído!" if ok else "\n✗ Falha no download.")

    def _baixar_gallery_dl(self, url, pasta):
        ok = self._rodar_cmd(["gallery-dl", "--dest", pasta, url]) == 0
        self._log("\n✓ Concluído!" if ok else "\n✗ Falha no download.")

    def _comecar_barra(self):
        self.btn_baixar.configure(state="disabled", text="Baixando...")
        self.barra.set(0)
        self.barra.configure(mode="indeterminate")
        self.barra.start()
        self.texto_log.configure(state="normal")
        self.texto_log.delete("1.0", "end")
        self.texto_log.configure(state="disabled")

    def _finalizar(self):
        self.barra.stop()
        self.barra.configure(mode="determinate")
        self.barra.set(1)
        self.btn_baixar.configure(state="normal", text="⬇   BAIXAR")


if __name__ == "__main__":
    app = App()
    app.mainloop()
