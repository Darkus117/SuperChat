import tkinter as tk
from tkinter import ttk, messagebox

from factory import EmailFactory, SMSFactory, enviar_mensaje
from observer import Sujeto, Observador


class InterfazNotificaciones:

    def __init__(self, root):
        self.root = root
        self.root.title("Mini Sistema de Notificaciones")
        self.root.geometry("550x650")

        # Sujeto del Observer
        self.sistema = Sujeto()
        self.ob1 = Observador()
        self.ob2 = Observador()

        self.sistema.agregar(self.ob1)
        self.sistema.agregar(self.ob2)

        # ---- Título ----
        ttk.Label(root, text="Mini Sistema de Notificaciones",
                  font=("Arial", 16)).pack(pady=10)

        # ─────────────────────────────────────────
        # CAMBIAR ESTADO
        # ─────────────────────────────────────────
        ttk.Label(root, text="Cambiar estado del sistema:").pack()
        self.estado_entry = ttk.Entry(root, width=45)
        self.estado_entry.pack(pady=5)

        ttk.Button(root, text="Actualizar estado",
                   command=self.cambiar_estado).pack(pady=10)

        ttk.Separator(root).pack(fill="x", pady=10)

        # ─────────────────────────────────────────
        # ENVIAR MENSAJE
        # ─────────────────────────────────────────
        ttk.Label(root, text="Mensaje a enviar:").pack()
        self.msg_entry = ttk.Entry(root, width=45)
        self.msg_entry.pack(pady=5)

        ttk.Label(root, text="Tipo de Notificación:").pack(pady=5)

        self.tipo = tk.StringVar(value="Email")

        ttk.Radiobutton(root, text="Email", variable=self.tipo, value="Email").pack()
        ttk.Radiobutton(root, text="SMS", variable=self.tipo, value="SMS").pack()

        ttk.Button(root, text="Enviar Notificación",
                   command=self.enviar_notificacion).pack(pady=10)

        ttk.Separator(root).pack(fill="x", pady=10)

        # ─────────────────────────────────────────
        # CONSOLA DE SALIDA
        # ─────────────────────────────────────────
        ttk.Label(root, text="Salida del sistema:").pack()
        self.salida = tk.Text(root, height=8, width=65, state="disabled")
        self.salida.pack(pady=10)

        # ─────────────────────────────────────────
        # 📥 BANDEJA DE ENTRADA
        # ─────────────────────────────────────────
        ttk.Label(root, text="📥 Bandeja de entrada:").pack()

        self.inbox = tk.Listbox(root, width=65, height=10)
        self.inbox.pack(pady=5)

        # BOTÓN PARA RESPONDER
        ttk.Button(root, text="Responder mensaje",
                   command=self.responder_mensaje).pack(pady=10)

        # Redirigir print → consola visual
        import sys
        sys.stdout = self

    # ------------ Funciones GUI ------------

    def write(self, mensaje):
        self.salida.config(state="normal")
        self.salida.insert("end", mensaje)
        self.salida.see("end")
        self.salida.config(state="disabled")

    def cambiar_estado(self):
        nuevo_estado = self.estado_entry.get()
        if nuevo_estado:
            self.sistema.cambiar_estado(nuevo_estado)
            self.estado_entry.delete(0, tk.END)

    def enviar_notificacion(self, mensaje=None, tipo=None):
        # Si viene desde GUI
        if mensaje is None:
            mensaje = self.msg_entry.get()
            tipo = self.tipo.get()

        if not mensaje:
            return

        # Selección de fábrica
        if tipo == "Email":
            factory = EmailFactory()
        else:
            factory = SMSFactory()

        # Envío usando Factory Method
        enviar_mensaje(factory, mensaje)

        # Guardar en bandeja
        self.inbox.insert("end", f"[{tipo}] {mensaje}")

        if mensaje == self.msg_entry.get():
            self.msg_entry.delete(0, tk.END)

    # ─────────────────────────────────────────
    # FUNCIÓN NUEVA: RESPONDER A UN MENSAJE
    # ─────────────────────────────────────────
    def responder_mensaje(self):
        seleccion = self.inbox.curselection()

        if not seleccion:
            messagebox.showwarning("Advertencia", "Selecciona un mensaje primero.")
            return

        mensaje_original = self.inbox.get(seleccion[0])

        # Determinar si es Email o SMS
        if mensaje_original.startswith("[Email]"):
            tipo = "Email"
        else:
            tipo = "SMS"

        # Crear ventana de respuesta
        ventana = tk.Toplevel(self.root)
        ventana.title("Responder mensaje")
        ventana.geometry("400x300")

        ttk.Label(ventana, text="Mensaje original:", font=("Arial", 10)).pack(pady=5)
        ttk.Label(ventana, text=mensaje_original, wraplength=350).pack(pady=5)

        ttk.Label(ventana, text="Tu respuesta:").pack(pady=5)

        respuesta_entry = tk.Text(ventana, height=5, width=40)
        respuesta_entry.pack(pady=5)

        def enviar_respuesta():
            respuesta = respuesta_entry.get("1.0", "end").strip()
            if not respuesta:
                return

            # Enviar respuesta como mensaje nuevo
            self.enviar_notificacion(
                mensaje=f"RE: {respuesta}",
                tipo=tipo
            )

            ventana.destroy()

        ttk.Button(ventana, text="Enviar respuesta",
                   command=enviar_respuesta).pack(pady=10)


# --------- Iniciar programa ---------

if __name__ == "__main__":
    root = tk.Tk()
    app = InterfazNotificaciones(root)
    root.mainloop()
