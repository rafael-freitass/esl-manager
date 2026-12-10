def format_price(value: int | float) -> str:
    # Inteiros não passam por float, preservando também valores muito grandes.
    text = f"{value:,}.00" if type(value) is int else f"{value:,.2f}"
    return "R$ " + text.translate(str.maketrans(",.", ".,"))


class LabelView:
    def __init__(self, root, codigo: str):
        # Importação tardia permite testar a apresentação sem Tkinter instalado.
        from tkinter import ttk

        self.root = root
        root.title("ESL Simulator")
        root.resizable(False, False)
        frame = ttk.Frame(root, padding=20)
        frame.grid()
        self.code_label = ttk.Label(frame, font=("Arial", 10))
        self.code_label.grid(sticky="e")
        self.name = ttk.Label(frame, width=30, wraplength=380,
                              font=("Arial", 18, "bold"), anchor="center")
        self.name.grid(pady=(18, 8))
        self.price = ttk.Label(frame, font=("Arial", 38, "bold"), anchor="center")
        self.price.grid(pady=8)
        self.barcode = ttk.Label(frame, font=("Arial", 11))
        self.barcode.grid(pady=(0, 20))
        editor = ttk.Frame(frame)
        editor.grid(sticky="ew")
        ttk.Label(editor, text="Código:").grid(row=0, column=0)
        self.code_entry = ttk.Entry(editor, width=20)
        self.code_entry.grid(row=0, column=1, padx=8)
        self.code_button = ttk.Button(editor, text="Aplicar código")
        self.code_button.grid(row=0, column=2)
        self.error = ttk.Label(frame, wraplength=380, foreground="firebrick")
        self.error.grid(sticky="w", pady=(8, 0))
        self.set_code(codigo)

    def render(self, *, waiting: bool, product) -> None:
        if waiting:
            name, price, barcode = "Aguardando atualização", "", ""
        elif product is None:
            name, price, barcode = "Sem produto associado", "", ""
        else:
            name, price, barcode = product.nome, format_price(product.preco), product.codigo_barras
        self.name.configure(text=name)
        self.price.configure(text=price)
        self.barcode.configure(text=barcode)

    def set_code(self, codigo):
        self.code_label.configure(text=codigo or "Defina o código da etiqueta")
        self.root.title(f"ESL Simulator — {codigo}" if codigo else "ESL Simulator")
        self.code_entry.delete(0, 'end')
        self.code_entry.insert(0, codigo or '')

    def set_code_callback(self, callback):
        self.code_button.configure(command=lambda: callback(self.code_entry.get()))
        self.code_entry.bind('<Return>', lambda event: callback(self.code_entry.get()))

    def show_error(self, text):
        self.error.configure(text=text)
