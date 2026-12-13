import tkinter as tk
from tkinter import ttk
import threading
import random

from pases import generar_pase


MATRIX_CHARACTERS = (
    "ｱｲｳｴｵｶｷｸｹｺｻｼｽｾｿﾀﾁﾂﾃﾄﾅﾆﾇﾈﾉﾊﾋﾌﾍﾎﾏﾐﾑﾒﾔﾕﾖﾗﾘﾙﾚﾛﾜﾝ"
    "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
)


class MatrixBackground:
    FONT_SIZE = 14
    TRAIL_LENGTH = 12
    SPEED_MS = 70

    def __init__(self, root):
        self.root = root
        self.canvas = tk.Canvas(root, bg="#000000", highlightthickness=0)
        self.canvas.place(x=0, y=0, relwidth=1, relheight=1)
        self.width = 0
        self.height = 0
        self.drops = []
        self.canvas.bind("<Configure>", self._resize)
        self._job = self.root.after(self.SPEED_MS, self._update)

    def _resize(self, event):
        self.width = event.width
        self.height = event.height
        columns = max(1, self.width // self.FONT_SIZE)
        if len(self.drops) != columns:
            self.drops = [
                random.randint(-self.height // self.FONT_SIZE, 0)
                for _ in range(columns)
            ]

    def _update(self):
        self.canvas.delete("rain")
        for column, head_row in enumerate(self.drops):
            x = column * self.FONT_SIZE + self.FONT_SIZE // 2
            for trail_index in range(self.TRAIL_LENGTH):
                y = (head_row - trail_index) * self.FONT_SIZE
                if 0 <= y <= self.height:
                    color = "#d5ffd5" if trail_index == 0 else (
                        "#00ff00" if trail_index < 4 else "#008000"
                    )
                    self.canvas.create_text(
                        x,
                        y,
                        text=random.choice(MATRIX_CHARACTERS),
                        fill=color,
                        font=("Consolas", self.FONT_SIZE, "bold" if trail_index == 0 else "normal"),
                        tags="rain",
                    )

            head_row += random.choice((1, 1, 1, 2))
            if head_row * self.FONT_SIZE > self.height and random.random() > 0.96:
                head_row = random.randint(-self.height // self.FONT_SIZE, 0)
            self.drops[column] = head_row

        self._job = self.root.after(self.SPEED_MS, self._update)


class ToolTip:

    def __init__(self, widget, text, delay=500):
        self.widget = widget
        self.text = text
        self.delay = delay
        self.tip = None
        self._job = None
        widget.bind("<Enter>", self._schedule, add="+")
        widget.bind("<Leave>", self._hide, add="+")
        widget.bind("<ButtonPress>", self._hide, add="+")

    def _schedule(self, _event=None):
        self._cancel()
        self._job = self.widget.after(self.delay, self._show)

    def _cancel(self):
        if self._job is not None:
            self.widget.after_cancel(self._job)
            self._job = None

    def _show(self):
        if self.tip is not None:
            return
        x = self.widget.winfo_rootx() + 12
        y = self.widget.winfo_rooty() + self.widget.winfo_height() + 6
        self.tip = tk.Toplevel(self.widget)
        self.tip.wm_overrideredirect(True)
        self.tip.wm_geometry(f"+{x}+{y}")
        tk.Label(
            self.tip,
            text=self.text,
            justify="left",
            background="#ffffe0",
            relief="solid",
            borderwidth=1,
            padx=6,
            pady=3,
        ).pack()

    def _hide(self, _event=None):
        self._cancel()
        if self.tip is not None:
            self.tip.destroy()
            self.tip = None


THEME_BG = "#000000"
THEME_FG = "#1a1a1a"
THEME_ACCENT = "#2a7de1"
THEME_ACCENT_FG = "#ffffff"
THEME_FIELD_BG = "#ffffff"
THEME_FONT = ("Times New Roman", 10)


def apply_theme(root):
    root.configure(bg=THEME_BG)
    root.option_add("*background", THEME_BG)
    root.option_add("*foreground", THEME_FG)
    root.option_add("*font", THEME_FONT)
    root.option_add("*Entry.background", THEME_FIELD_BG)
    root.option_add("*Text.background", THEME_FIELD_BG)
    root.option_add("*Listbox.background", THEME_FIELD_BG)
    root.option_add("*Button.background", THEME_ACCENT)
    root.option_add("*Button.foreground", THEME_ACCENT_FG)
    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except tk.TclError:
        pass
    style.configure(".", background=THEME_BG, foreground=THEME_FG, fieldbackground=THEME_FIELD_BG, font=THEME_FONT)


class Application:
    def __init__(self, root):
        self.root = root
        root.title("TOP SECRET")
        root.geometry("540x430")
        root.resizable(False, False)
        root.update_idletasks()
        root.geometry(
            f"+{(root.winfo_screenwidth() - 540) // 2}"
            f"+{(root.winfo_screenheight() - 430) // 2}"
        )
        apply_theme(root)
        self.matrix_background = MatrixBackground(root)

        self.w_titulo = tk.Label(root, text="APLICACION SECRETA DE PASES", fg="#ffffff", font=("Comic Sans MS", 20, "bold underline"))
        self.w_titulo.place(x=20, y=20, width=480, height=30)

        self.label3 = tk.Label(root, text="INGRESA CEDULA", fg="#90ee90", bg="#000000", font=("papyrus", 10, "bold"))
        self.label3.place(x=40, y=90, width=440, height=30)
        ToolTip(self.label3, "ingresa cedula")

        self.entry_cedula = tk.Entry(root, font=("papyrus", 11), justify="center")
        self.entry_cedula.place(x=40, y=125, width=440, height=30)

        self.label4 = tk.Label(root, text="INGRESA CLAVE", fg="#90ee90", bg="#000000", font=("papyrus", 10, "bold"))
        self.label4.place(x=40, y=170, width=440, height=30)
        ToolTip(self.label4, "ingresa clave")

        self.entry_clave = tk.Entry(root, font=("papyrus", 11), justify="center", show="*")
        self.entry_clave.place(x=40, y=205, width=440, height=30)

        self.status = tk.Label(
            root,
            text="",
            fg="#ffffff",
            bg="#000000",
            font=("comic sans ms", 10),
            justify="center",
            wraplength=440,
        )
        self.status.place(x=40, y=245, width=440, height=60)

        self.button2 = tk.Button(root, text="DESCARGAR PASE", command=self.on_button2, bg="#ff0000", font=("comic sans ms", 20, "bold"))
        self.button2.place(x=150, y=315, width=250, height=60)
        self.entry_cedula.bind("<Return>", lambda _event: self.on_button2())
        self.entry_clave.bind("<Return>", lambda _event: self.on_button2())

    def on_button2(self):
        cedula = self.entry_cedula.get().strip()
        clave = self.entry_clave.get()
        if not cedula or not clave:
            self.status.configure(text="Ingresa la cedula y la clave.", fg="#ff6666")
            return

        self.button2.configure(state="disabled", text="PROCESANDO...")
        self.status.configure(text="Iniciando sesion y generando el pase...", fg="#ffffff")
        threading.Thread(
            target=self._generar_en_segundo_plano,
            args=(cedula, clave),
            daemon=True,
        ).start()

    def _generar_en_segundo_plano(self, cedula, clave):
        exito, mensaje, _ruta = generar_pase(
            cedula,
            clave,
            archivo_salida="carnet.pdf",
            ruta_foto="foto.jpg",
        )
        self.root.after(0, lambda: self._mostrar_resultado(exito, mensaje))

    def _mostrar_resultado(self, exito, mensaje):
        self.button2.configure(state="normal", text="DESCARGAR PASE")
        self.entry_clave.delete(0, tk.END)
        self.status.configure(
            text=mensaje,
            fg="#66ff66" if exito else "#ff6666",
        )


if __name__ == "__main__":
    root = tk.Tk()
    app = Application(root)
    root.mainloop()
