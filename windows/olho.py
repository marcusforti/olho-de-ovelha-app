"""Olho de Ovelha para Windows: a tela fica acesa, mas só o dono mexe.

olho.py vigia      liga o vigia (reinicia sozinho se cair)
olho.py cadastrar  escolhe o PIN, grava o rosto e liga o vigia
olho.py ensaio N   mostra a capa por N segundos e sai, sem precisar de cadastro
"""
import ctypes
import hashlib
import os
import subprocess
import sys
import threading
import time
import tkinter as tk
from ctypes import wintypes as w

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
sys.path.insert(0, RAIZ)
CASA = os.path.expanduser("~/.olho-de-ovelha")
PIN = os.path.join(CASA, "pin.sha256")
PAUSA = os.path.join(CASA, "pausa")
ESPERA = 10
INTERVALO = 1.0
# começa sempre pela Seda; True = fundo escuro, texto claro
ANIMACOES = [("04-seda.mp4", True), ("01-fio.mp4", False), ("02-orbita.mp4", True), ("03-rebanho.mp4", False)]

u32 = ctypes.WinDLL("user32", use_last_error=True)
g32 = ctypes.WinDLL("gdi32")
k32 = ctypes.WinDLL("kernel32", use_last_error=True)
LRESULT = ctypes.c_ssize_t
GANCHO = ctypes.WINFUNCTYPE(LRESULT, ctypes.c_int, w.WPARAM, w.LPARAM)
u32.SetWindowsHookExW.argtypes = [ctypes.c_int, GANCHO, w.HINSTANCE, w.DWORD]
u32.SetWindowsHookExW.restype = w.HHOOK
u32.CallNextHookEx.argtypes = [w.HHOOK, ctypes.c_int, w.WPARAM, w.LPARAM]
u32.CallNextHookEx.restype = LRESULT
u32.UnhookWindowsHookEx.argtypes = [w.HHOOK]
u32.GetDC.argtypes = [w.HWND]
u32.GetDC.restype = w.HDC
u32.ReleaseDC.argtypes = [w.HWND, w.HDC]
u32.GetAncestor.argtypes = [w.HWND, w.UINT]
u32.GetAncestor.restype = w.HWND
u32.GetForegroundWindow.restype = w.HWND
u32.SetForegroundWindow.argtypes = [w.HWND]
u32.SetWindowPos.argtypes = [w.HWND, w.HWND] + [ctypes.c_int] * 4 + [w.UINT]
u32.SetProcessDpiAwarenessContext.argtypes = [ctypes.c_void_p]
k32.GetModuleHandleW.argtypes = [w.LPCWSTR]
k32.GetModuleHandleW.restype = w.HMODULE
k32.CreateMutexW.argtypes = [ctypes.c_void_p, w.BOOL, w.LPCWSTR]
k32.CreateMutexW.restype = w.HANDLE


class CabecaImagem(ctypes.Structure):
    _fields_ = [("tam", w.DWORD), ("larg", w.LONG), ("alt", w.LONG), ("planos", w.WORD), ("bits", w.WORD),
                ("comp", w.DWORD), ("bytes", w.DWORD), ("x", w.LONG), ("y", w.LONG), ("a", w.DWORD), ("b", w.DWORD)]


g32.SetDIBitsToDevice.argtypes = [w.HDC, ctypes.c_int, ctypes.c_int, w.DWORD, w.DWORD, ctypes.c_int, ctypes.c_int,
                                  w.UINT, w.UINT, ctypes.c_void_p, ctypes.c_void_p, w.UINT]


def registrar(s):
    os.makedirs(CASA, exist_ok=True)
    with open(os.path.join(CASA, "registro.log"), "a", encoding="utf-8") as f:
        f.write(time.strftime("%Y-%m-%d %H:%M:%S ") + s + "\n")


def nome():
    try:
        with open(os.path.join(CASA, "nome"), encoding="utf-8-sig") as f:
            return f.read().strip() or "dono"
    except OSError:
        return "dono"


def pausado():
    try:
        with open(PAUSA, encoding="utf-8-sig") as f:
            return float(f.read().strip()) > time.time()
    except (OSError, ValueError):
        return False


def telas():
    achadas = []
    tipo = ctypes.WINFUNCTYPE(w.BOOL, w.HMONITOR, w.HDC, ctypes.POINTER(w.RECT), w.LPARAM)

    def cada(_m, _d, r, _l):
        r = r.contents
        achadas.append((r.left, r.top, r.right - r.left, r.bottom - r.top))
        return True
    u32.EnumDisplayMonitors(None, None, tipo(cada), 0)
    return sorted(achadas, key=lambda t: (t[0], t[1]) != (0, 0))


# ---------- câmera ----------
class Olho(threading.Thread):
    """Abre a webcam, tenta de novo se ela sumir e entrega as assinaturas dos rostos de cada quadro."""

    def __init__(self, ao_ver, ao_quadro=None, solta_na_pausa=True):
        super().__init__(daemon=True)
        self.ao_ver, self.ao_quadro, self.solta = ao_ver, ao_quadro, solta_na_pausa
        self.fim = False

    def run(self):
        import cv2
        import cerebro
        cam, avisou, antes, iguais = None, None, None, 0
        while not self.fim:
            try:
                if self.solta and pausado():
                    if cam:
                        cam.release()
                        cam = None
                        registrar("camera: solta (pausa)")
                    time.sleep(1)
                    continue
                if cam is None:
                    cam = cv2.VideoCapture(0, cv2.CAP_DSHOW)
                    cam.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
                    cam.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
                    ok = cam.isOpened() and cam.read()[0]
                    if ok != avisou:
                        registrar("camera: ligada" if ok else "camera: sem imagem, tentando de novo a cada 3 s")
                        avisou = ok
                    if not ok:
                        cam.release()
                        cam = None
                        time.sleep(3)
                        continue
                time.sleep(0.15 if self.ao_quadro else INTERVALO)
                ok, img = cam.read()
                # câmera desconectada repete o último quadro para sempre: reabre
                iguais = iguais + 1 if ok and antes is not None and (img == antes).all() else 0
                antes = img
                if not ok or iguais >= 3:
                    antes, iguais = None, 0
                    cam.release()
                    cam = None
                    continue
                if iguais:
                    continue
                self.ao_ver(cerebro.rostos(img))
                if self.ao_quadro:
                    self.ao_quadro(img)
            except Exception as e:
                registrar(f"camera: erro {e!r}")
                if cam:
                    cam.release()
                cam = None
                time.sleep(3)
        if cam:
            cam.release()


# ---------- trava de teclado e mouse ----------
class Trava(threading.Thread):
    """Engole teclado e mouse enquanto ligada; os números digitados viram o PIN.
    Entrada injetada por programa (agentes, acesso remoto) passa direto."""

    def __init__(self, ao_enter):
        super().__init__(daemon=True)
        self.ligada, self.digitado, self.ao_enter = False, "", ao_enter
        self.presas = set()

    def tecla(self, n, wp, lp):
        if n == 0:
            vk, _scan, marcas = (w.DWORD * 3).from_address(lp)
            if not marcas & 0x10:
                solta = wp in (0x101, 0x105)
                if self.ligada:
                    # tecla que já estava apertada antes da capa: deixa soltar, senão fica presa
                    if solta:
                        if vk not in self.presas:
                            return u32.CallNextHookEx(None, n, wp, lp)
                        self.presas.discard(vk)
                        return 1
                    self.presas.add(vk)
                    if 0x30 <= vk <= 0x39 or 0x60 <= vk <= 0x69:
                        self.digitado = (self.digitado + str(vk & 0xF))[:32]
                    elif vk == 0x08:
                        self.digitado = self.digitado[:-1]
                    elif vk == 0x1B:
                        self.digitado = ""
                    elif vk == 0x0D:
                        p, self.digitado = self.digitado, ""
                        self.ao_enter(p)
                    return 1
                if solta and vk in self.presas:
                    self.presas.discard(vk)
                    return 1
        return u32.CallNextHookEx(None, n, wp, lp)

    def rato(self, n, wp, lp):
        if n == 0 and self.ligada:
            marcas = (w.DWORD * 4).from_address(lp)[3]
            solta = wp in (0x202, 0x205, 0x208, 0x20C)
            if not marcas & 1 and not solta:
                return 1
        return u32.CallNextHookEx(None, n, wp, lp)

    def run(self):
        ft, fr = GANCHO(self.tecla), GANCHO(self.rato)
        mod = k32.GetModuleHandleW(None)
        ganchos, posto = [], 0
        msg = w.MSG()
        while True:
            # o Windows derruba gancho lento sem avisar: põe de novo a cada 5 s
            if self.ligada and time.time() - posto > 5:
                novos = [u32.SetWindowsHookExW(13, ft, mod, 0), u32.SetWindowsHookExW(14, fr, mod, 0)]
                if not all(novos):
                    registrar(f"trava: gancho falhou ({ctypes.get_last_error()})")
                for g in ganchos:
                    u32.UnhookWindowsHookEx(g)
                ganchos, posto = [g for g in novos if g], time.time()
            elif not self.ligada and ganchos and not self.presas:
                for g in ganchos:
                    u32.UnhookWindowsHookEx(g)
                ganchos, posto = [], 0
            elif not self.ligada and ganchos and time.time() - posto > 8:
                self.presas.clear()
            u32.MsgWaitForMultipleObjects(0, None, False, 100, 0x04FF)
            while u32.PeekMessageW(ctypes.byref(msg), None, 0, 0, 1):
                u32.DispatchMessageW(ctypes.byref(msg))


# ---------- capa ----------
class Capa:
    def __init__(self, raiz, trava):
        self.raiz, self.trava = raiz, trava
        self.janelas, self.video, self.cache = [], None, {}

    @property
    def visivel(self):
        return bool(self.janelas)

    def mostrar(self):
        if self.janelas:
            return
        self.trava.digitado = ""
        self.trava.ligada = True
        self.telas = telas()
        for x, y, larg, alt in self.telas:
            j = tk.Toplevel(self.raiz, bg="#121114", cursor="none")
            j.overrideredirect(True)
            j.geometry(f"{larg}x{alt}+{x}+{y}")
            j.attributes("-topmost", True)
            j.update()
            self.janelas.append((j, j.winfo_id(), larg, alt))
        self.abrir(0)
        self.prender()
        registrar("capa: ligada")
        self.quadro()

    def esconder(self):
        if not self.janelas:
            return
        self.trava.ligada = False
        for j, *_ in self.janelas:
            j.destroy()
        self.janelas, self.cache = [], {}
        if self.video:
            self.video.release()
            self.video = None
        registrar("capa: desligada")

    def prender(self):
        if telas() != self.telas:
            self.esconder()
            return self.mostrar()
        for _, h, *_ in self.janelas:
            u32.SetWindowPos(u32.GetAncestor(h, 2), w.HWND(-1), 0, 0, 0, 0, 0x13)
        frente = u32.GetForegroundWindow()
        meu = u32.GetAncestor(self.janelas[0][1], 2)
        if frente not in [u32.GetAncestor(h, 2) for _, h, *_ in self.janelas]:
            u32.SetForegroundWindow(meu)

    def abrir(self, i):
        import cv2
        if self.video:
            self.video.release()
        self.indice = i % len(ANIMACOES)
        self.video = cv2.VideoCapture(os.path.join(RAIZ, "animacoes", ANIMACOES[self.indice][0]))
        self.fps = self.video.get(cv2.CAP_PROP_FPS) or 30
        self.comeco, self.lidos = time.time(), 0
        self.cache = {}

    def letreiro(self, larg, alt, principal):
        """Texto já desenhado: (y, faixa BGR, transparência) para somar em cada quadro."""
        pontos = len(self.trava.digitado) if principal else 0
        chave = (larg, alt, principal, pontos)
        if chave not in self.cache:
            import numpy as np
            from PIL import Image, ImageDraw, ImageFont
            escuro = ANIMACOES[self.indice][1]
            cor, cor2 = ((249, 248, 247), (197, 195, 203)) if escuro else ((31, 31, 31), (89, 89, 89))
            y0 = int(alt * 0.74)
            im = Image.new("RGBA", (larg, alt - y0), cor + (0,))
            d = ImageDraw.Draw(im)
            e = alt / 1080
            fontes = os.path.join(os.environ["WINDIR"], "Fonts")
            f1 = ImageFont.truetype(os.path.join(fontes, "segoeuib.ttf"), max(28, int(56 * e)))
            f2 = ImageFont.truetype(os.path.join(fontes, "segoeui.ttf"), max(15, int(26 * e)))
            d.text((larg / 2, 40 * e), f"Olha pra câmera, {nome()}!", cor + (255,), f1, "mm")
            d.text((larg / 2, 105 * e), "A tela abre sozinha. O “bééé” é opcional.", cor2 + (255,), f2, "mm")
            if principal:
                t = "●" * pontos + "   Enter" if pontos else "PIN de emergência: digite e aperte Enter"
                f3 = ImageFont.truetype(os.path.join(fontes, "seguisym.ttf" if pontos else "segoeui.ttf"), max(13, int(20 * e)))
                d.text((larg / 2, 195 * e), t, cor2 + (255,), f3, "mm")
            a = np.asarray(im).astype(np.uint16)
            linhas = np.flatnonzero(a[..., 3].any(1))
            a = a[linhas[0]:linhas[-1] + 1]
            alfa = a[..., 3:4]
            self.cache = {c: v for c, v in self.cache.items() if c[:3] != chave[:3]}
            self.cache[chave] = (y0 + linhas[0], a[..., 2::-1] * alfa, 255 - alfa)
        return self.cache[chave]

    def quadro(self):
        import cv2
        import numpy as np
        if not self.janelas:
            return
        alvo = int((time.time() - self.comeco) * self.fps)
        acabou = False
        while self.lidos < alvo and not acabou:
            acabou = not self.video.grab()
            self.lidos += 1
        ok, img = (False, None) if acabou else self.video.retrieve() if self.lidos else self.video.read()
        if acabou:
            self.abrir(self.indice + 1)
        if ok:
            for n, (_, h, larg, alt) in enumerate(self.janelas):
                e = max(larg / img.shape[1], alt / img.shape[0])
                nl, na = max(larg, round(img.shape[1] * e)), max(alt, round(img.shape[0] * e))
                q = cv2.resize(img, (nl, na), interpolation=cv2.INTER_AREA if e < 1 else cv2.INTER_LINEAR)
                x, y = (nl - larg) // 2, (na - alt) // 2
                q = q[y:y + alt, x:x + larg]
                ty, texto, resto = self.letreiro(larg, alt, n == 0)
                faixa = q[ty:ty + len(texto)]
                faixa[:] = (faixa * resto + texto) // 255
                q = np.ascontiguousarray(cv2.cvtColor(q, cv2.COLOR_BGR2BGRA))
                cab = CabecaImagem(40, larg, -alt, 1, 32, 0, 0, 0, 0, 0, 0)
                dc = u32.GetDC(h)
                g32.SetDIBitsToDevice(dc, 0, 0, larg, alt, 0, 0, 0, alt, q.ctypes.data, ctypes.byref(cab), 0)
                u32.ReleaseDC(h, dc)
        self.raiz.after(max(5, int(1000 * (self.comeco + (self.lidos + 1) / self.fps - time.time()))), self.quadro)


# ---------- vigia ----------
class Vigia:
    def __init__(self, ensaio=0):
        self.raiz = tk.Tk()
        self.raiz.withdraw()
        self.ensaio = time.time() + ensaio if ensaio else 0
        self.visto = time.time()
        self.pin = None
        self.trava = Trava(lambda p: setattr(self, "pin", p))
        self.trava.start()
        self.capa = Capa(self.raiz, self.trava)
        self.nota = ""
        import numpy as np
        rosto = os.path.join(CASA, "rosto.npy")
        self.meu = np.load(rosto) if os.path.exists(rosto) else None
        Olho(self.viu).start()
        # a tela não apaga nem o Windows dorme sozinho enquanto o vigia roda
        k32.SetThreadExecutionState(0x80000003)
        self.tique()

    def viu(self, achados):
        import cerebro
        if self.ensaio:
            registrar(f"ensaio: {len(achados)} rosto(s)")
        elif self.meu is not None and achados:
            if max(float((self.meu @ v).max()) for v in achados) >= cerebro.LIMIAR:
                self.visto = time.time()

    def tique(self):
        try:
            self.conferir()
        except Exception as e:
            registrar(f"vigia: erro {e!r}")
        self.raiz.after(300, self.tique)

    def conferir(self):
        if self.pin is not None:
            p, self.pin = self.pin, None
            self.conferir_pin(p)
        if self.ensaio:
            if time.time() > self.ensaio:
                self.capa.esconder()
                self.raiz.after(500, self.raiz.destroy)
                self.ensaio = float("inf")
            elif self.ensaio != float("inf"):
                self.capa.mostrar() if not self.capa.visivel else self.capa.prender()
            return
        if pausado():
            self.visto = time.time()
        # sem rosto ou sem PIN não trava: ninguém conseguiria abrir
        if self.meu is None or not os.path.exists(PIN) or time.time() - self.visto <= ESPERA:
            self.capa.esconder()
        elif not self.capa.visivel:
            self.capa.mostrar()
        else:
            self.capa.prender()

    def conferir_pin(self, p):
        try:
            with open(PIN) as f:
                certo = f.read().strip()
        except OSError:
            return
        if hashlib.sha256(p.encode()).hexdigest() == certo:
            with open(PAUSA, "w") as f:
                f.write(str(int(time.time() + 30 * 60)))
            registrar("pin certo: pausa de 30 min")
        else:
            registrar("pin errado")


def guardiao():
    global mutex
    mutex = k32.CreateMutexW(None, False, "OlhoDeOvelhaVigia")
    if ctypes.get_last_error() == 183:
        return
    while True:
        p = subprocess.Popen([sys.executable, os.path.abspath(__file__), "filho"])
        p.wait()
        registrar(f"vigia caiu ({p.returncode}): reiniciando")
        time.sleep(3)


# ---------- cadastro ----------
def cadastrar():
    import cerebro
    import cv2
    import numpy as np
    subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", os.path.join(AQUI, "desligar.ps1")], creationflags=0x08000000)
    r = tk.Tk()
    r.title("Olho de Ovelha: cadastro")
    r.configure(bg="#f9f8f7", padx=28, pady=22)
    r.resizable(False, False)
    fonte = ("Segoe UI", 11)
    aviso = tk.StringVar(value="1. Escolha um PIN só com números (4 ou mais). Ele abre a tela se a câmera falhar.")
    tk.Label(r, textvariable=aviso, bg="#f9f8f7", font=fonte, wraplength=430, justify="left").pack(anchor="w")
    bloco = tk.Frame(r, bg="#f9f8f7")
    bloco.pack(anchor="w", pady=12)
    campos = []
    for i, t in enumerate(("PIN", "Repita o PIN")):
        tk.Label(bloco, text=t, bg="#f9f8f7", font=fonte).grid(row=i, column=0, sticky="w", padx=(0, 12), pady=3)
        c = tk.Entry(bloco, show="●", font=fonte, width=18)
        c.grid(row=i, column=1)
        campos.append(c)
    campos[0].focus()
    botao = tk.Button(r, text="Continuar", font=fonte, padx=14)
    botao.pack(anchor="w")
    foto = tk.Label(r, bg="#f9f8f7")
    guardados, estado = [], {"n": -1, "png": None}

    def ver(achados):
        estado["n"] = len(achados)
        if len(achados) == 1 and len(guardados) < cerebro.AMOSTRAS:
            guardados.append(achados[0])

    def imagem(img):
        estado["png"] = cv2.imencode(".ppm", cv2.flip(cv2.resize(img, (320, 240)), 1))[1].tobytes()

    def comecar(_=None):
        a, b = (c.get() for c in campos)
        if not (a.isascii() and a.isdigit() and len(a) >= 4):
            return aviso.set("O PIN precisa ter só números, 4 ou mais.")
        if a != b:
            return aviso.set("Os dois PINs não batem. Digite de novo.")
        botao.pack_forget()
        bloco.pack_forget()
        foto.pack(pady=12)
        aviso.set("2. Abrindo a câmera…")
        olho = Olho(ver, imagem, solta_na_pausa=False)
        olho.start()

        def andar():
            if estado["png"]:
                foto.img = tk.PhotoImage(data=estado["png"])
                foto.configure(image=foto.img)
            if len(guardados) >= cerebro.AMOSTRAS:
                olho.fim = True
                olho.join(5)
                os.makedirs(CASA, exist_ok=True)
                np.save(os.path.join(CASA, "rosto.npy"), np.array(guardados))
                with open(PIN, "w") as f:
                    f.write(hashlib.sha256(a.encode()).hexdigest())
                if os.path.exists(PAUSA):
                    os.remove(PAUSA)
                registrar("cadastro: pronto")
                subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", os.path.join(AQUI, "ligar.ps1")], creationflags=0x08000000)
                aviso.set("Pronto! O Olho de Ovelha está ligado. Saia da frente da câmera por 10 segundos para ver a capa.")
                return
            if estado["n"] == 1:
                aviso.set(f"2. Olhe para a câmera e mexa a cabeça devagar. Gravando {len(guardados)} de {cerebro.AMOSTRAS}")
            elif estado["n"] >= 0:
                aviso.set("2. Fique sozinho na frente da câmera, olhando para ela.")
            r.after(200, andar)
        andar()

    botao.configure(command=comecar)
    r.bind("<Return>", lambda e: comecar() if botao.winfo_ismapped() else None)
    r.mainloop()


if __name__ == "__main__":
    u32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
    modo = sys.argv[1] if len(sys.argv) > 1 else "vigia"
    if modo == "cadastrar":
        cadastrar()
    elif modo == "ensaio":
        Vigia(ensaio=float(sys.argv[2])).raiz.mainloop()
    elif modo == "filho":
        Vigia().raiz.mainloop()
    else:
        guardiao()
