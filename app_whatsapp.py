#!/usr/bin/env python3
"""
app_whatsapp.py
Mini sistema estilo WhatsApp/Messenger con:
- Factory Method (Email/SMS)
- Observer (usuarios con bandeja)
- UI Tkinter con burbujas, bandeja, responder, popups
- Persistencia SQLite (messages.db)
"""

import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from datetime import datetime
import threading
import uuid
import os

# ---------------------------
# Core: Factory Method
# ---------------------------
from abc import ABC, abstractmethod

class Notificacion(ABC):
    @abstractmethod
    def enviar(self, mensaje, destinatario=None):
        pass

class Email(Notificacion):
    def enviar(self, mensaje, destinatario=None):
        # Simular envío (en app real aquí invocarías API)
        return f"Email enviado a {destinatario or 'destinatario'}: {mensaje}"

class SMS(Notificacion):
    def enviar(self, mensaje, destinatario=None):
        return f"SMS enviado a {destinatario or 'destinatario'}: {mensaje}"

class NotificacionFactory(ABC):
    @abstractmethod
    def crear_notificacion(self) -> Notificacion:
        pass

class EmailFactory(NotificacionFactory):
    def crear_notificacion(self) -> Notificacion:
        return Email()

class SMSFactory(NotificacionFactory):
    def crear_notificacion(self) -> Notificacion:
        return SMS()

def enviar_mensaje(factory: NotificacionFactory, mensaje, destinatario=None):
    noti = factory.crear_notificacion()
    result = noti.enviar(mensaje, destinatario)
    print(result)
    return result

# ---------------------------
# Core: Observer
# ---------------------------
class Observador:
    def __init__(self, nombre):
        self.nombre = nombre
        self.id = str(uuid.uuid4())
        # cada observador tiene su 'inbox' lógico (lista de message ids)
        self.inbox = []

    def actualizar(self, estado):
        # reacción simple; en UI mostraremos la actualización
        print(f"[{self.nombre}] Observador detectó cambio: {estado}")

class Sujeto:
    def __init__(self):
        self.observadores = []

    def agregar(self, observador: Observador):
        self.observadores.append(observador)

    def eliminar(self, observador: Observador):
        self.observadores = [o for o in self.observadores if o.id != observador.id]

    def notificar(self, estado):
        for o in self.observadores:
            o.actualizar(estado)


# ---------------------------
# Persistence: SQLite helper
# ---------------------------
DB_PATH = "messages.db"

def init_db():
    create = not os.path.exists(DB_PATH)
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS messages (
            id TEXT PRIMARY KEY,
            conv_id TEXT,
            tipo TEXT,
            sender TEXT,
            body TEXT,
            timestamp TEXT,
            read INTEGER,
            replied INTEGER
        )
    ''')
    conn.commit()
    conn.close()

def save_message(msg):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''
        INSERT OR REPLACE INTO messages (id, conv_id, tipo, sender, body, timestamp, read, replied)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    ''', (msg['id'], msg['conv_id'], msg['tipo'], msg['sender'], msg['body'], msg['timestamp'], int(msg.get('read',0)), int(msg.get('replied',0))))
    conn.commit()
    conn.close()

def load_messages_for_conv(conv_id):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''
        SELECT id, tipo, sender, body, timestamp, read, replied FROM messages
        WHERE conv_id = ?
        ORDER BY timestamp ASC
    ''', (conv_id,))
    rows = c.fetchall()
    conn.close()
    msgs = []
    for r in rows:
        msgs.append({
            'id': r[0], 'tipo': r[1], 'sender': r[2],
            'body': r[3], 'timestamp': r[4], 'read': bool(r[5]), 'replied': bool(r[6])
        })
    return msgs

# ---------------------------
# UI: App
# ---------------------------

class ChatApp:
    def __init__(self, root):
        init_db()
        self.root = root
        self.root.title("MiniChat — estilo WhatsApp")
        self.root.geometry("1000x600")
        self.style = ttk.Style(self.root)
        self.set_dark_theme()

        # Core objects
        self.sujeto = Sujeto()
        # conversaciones: dict conv_id -> metadata (title, participants)
        self.conversaciones = {}
        # active conversation id
        self.active_conv = None

        # seed: crear una conversación por defecto
        self.create_sample_conversations()

        # layout: left list (conversations), center chat, right observers
        self.build_ui()

        # load first conv
        if self.conversaciones:
            first = list(self.conversaciones.keys())[0]
            self.select_conversation(first)

    # ---------------------------
    # Theme
    # ---------------------------
    def set_dark_theme(self):
        # simple dark colors
        self.bg = "#0f1720"
        self.panel_bg = "#0b1220"
        self.fg = "#e6eef6"
        self.accent = "#2ea3ff"
        self.root.configure(bg=self.bg)
        self.style.theme_use('clam')
        self.style.configure("TFrame", background=self.panel_bg)
        self.style.configure("TLabel", background=self.panel_bg, foreground=self.fg)
        self.style.configure("TButton", background=self.panel_bg, foreground=self.fg)
        self.style.configure("TEntry", fieldbackground="#1b2430", foreground=self.fg)

    # ---------------------------
    # Sample data / conv creation
    # ---------------------------
    def create_sample_conversations(self):
        # create two sample convs
        for title in ["Proyecto Alpha", "Soporte Técnico"]:
            conv_id = str(uuid.uuid4())
            self.conversaciones[conv_id] = {"title": title, "participants": ["Sistema", "Usuario"]}
            # add two sample messages
            now = datetime.utcnow().isoformat()
            m1 = {'id': str(uuid.uuid4()), 'conv_id': conv_id, 'tipo':'Email', 'sender':'Sistema', 'body':f"Bienvenido a {title}", 'timestamp': now, 'read': True, 'replied': False}
            save_message(m1)

    def build_ui(self):
        # main frames
        main = ttk.Frame(self.root)
        main.pack(fill="both", expand=True, padx=10, pady=10)

        left = ttk.Frame(main, width=250)
        left.pack(side="left", fill="y")

        center = ttk.Frame(main)
        center.pack(side="left", fill="both", expand=True, padx=8)

        right = ttk.Frame(main, width=250)
        right.pack(side="right", fill="y")

        # ------- LEFT: conversations list -------
        ttk.Label(left, text="Bandeja").pack(pady=6)
        self.conv_listbox = tk.Listbox(left, height=25, width=40, bg="#07101a", fg=self.fg, highlightthickness=0, bd=0)
        self.conv_listbox.pack(padx=6, pady=4)
        self.conv_listbox.bind("<<ListboxSelect>>", self.on_conv_select)

        ttk.Button(left, text="Nueva conversación", command=self.new_conversation).pack(pady=6)
        ttk.Button(left, text="Borrar conversación", command=self.delete_conversation).pack(pady=2)

        self.refresh_conv_list()

        # ------- CENTER: chat view -------
        header = ttk.Frame(center)
        header.pack(fill="x")
        self.conv_title_label = ttk.Label(header, text="Selecciona una conversación", font=("Arial", 14))
        self.conv_title_label.pack(anchor="w", pady=4)

        # chat canvas / text
        self.chat_text = tk.Text(center, state="disabled", wrap="word", bg="#07131a", fg=self.fg, padx=10, pady=10, bd=0)
        self.chat_text.pack(fill="both", expand=True, pady=6)
        # tags for bubbles
        self.chat_text.tag_configure("recv", lmargin1=10, lmargin2=10, rmargin=50, spacing3=6, background="#1f2b33", relief="ridge")
        self.chat_text.tag_configure("sent", lmargin1=50, lmargin2=10, rmargin=10, spacing3=6, background="#013220", relief="ridge", foreground="#dfffe0")
        self.chat_text.tag_configure("meta", foreground="#9fb3c8", font=("Arial",8), spacing1=1)

        # entry + controls
        bottom = ttk.Frame(center)
        bottom.pack(fill="x", pady=6)
        self.msg_entry = ttk.Entry(bottom)
        self.msg_entry.pack(side="left", fill="x", expand=True, padx=6)
        self.msg_entry.bind("<Return>", lambda e: self.send_message_from_entry())

        self.tipo_var = tk.StringVar(value="Email")
        ttk.Radiobutton(bottom, text="Email", variable=self.tipo_var, value="Email").pack(side="left")
        ttk.Radiobutton(bottom, text="SMS", variable=self.tipo_var, value="SMS").pack(side="left")

        ttk.Button(bottom, text="Enviar", command=self.send_message_from_entry).pack(side="left", padx=6)
        ttk.Button(bottom, text="Responder seleccionado", command=self.reply_selected_message).pack(side="left", padx=6)

        # ------- RIGHT: Observers / controls -------
        ttk.Label(right, text="Usuarios (Observadores)").pack(pady=4)
        self.obs_listbox = tk.Listbox(right, height=10, width=38, bg="#07101a", fg=self.fg, highlightthickness=0, bd=0)
        self.obs_listbox.pack(padx=6, pady=4)

        obs_controls = ttk.Frame(right)
        obs_controls.pack(pady=6)
        ttk.Button(obs_controls, text="Agregar usuario", command=self.add_observer).pack(fill="x")
        ttk.Button(obs_controls, text="Eliminar seleccionado", command=self.remove_observer).pack(fill="x", pady=4)

        ttk.Separator(right).pack(fill="x", pady=8)
        ttk.Label(right, text="Acciones").pack(pady=4)
        ttk.Button(right, text="Cambiar estado (notificar)", command=self.trigger_state_change).pack(fill="x", padx=8)

        ttk.Button(right, text="Limpiar bandeja visual", command=self.clear_chat_view).pack(fill="x", padx=8, pady=6)
        ttk.Button(right, text="Modo claro/oscuro", command=self.toggle_theme).pack(fill="x", padx=8, pady=6)

        # context menu for chat_text to mark selected as read / reply
        self.chat_text.bind("<Button-3>", self.show_chat_context_menu)

        # internals
        self.messages_cache = {}  # conv_id -> list of messages
        self.load_all_caches()

        # notification popup lock
        self.popup_lock = threading.Lock()

    # ---------------------------
    # Conversations helpers
    # ---------------------------
    def refresh_conv_list(self):
        self.conv_listbox.delete(0, "end")
        for conv_id, meta in self.conversaciones.items():
            # show title and an unread count
            unread = sum(1 for m in load_messages_for_conv(conv_id) if not m['read'])
            title = meta['title'] + (f" ({unread})" if unread else "")
            self.conv_listbox.insert("end", title)

    def conv_id_by_index(self, idx):
        try:
            return list(self.conversaciones.keys())[idx]
        except IndexError:
            return None

    def on_conv_select(self, event):
        sel = self.conv_listbox.curselection()
        if not sel:
            return
        conv_id = self.conv_id_by_index(sel[0])
        self.select_conversation(conv_id)

    def select_conversation(self, conv_id):
        self.active_conv = conv_id
        title = self.conversaciones[conv_id]['title']
        self.conv_title_label.config(text=title)
        self.render_chat(conv_id)

    def new_conversation(self):
        title = simple_input_dialog(self.root, "Nueva conversación", "Nombre de la conversación:")
        if not title:
            return
        conv_id = str(uuid.uuid4())
        self.conversaciones[conv_id] = {"title": title, "participants": ["Sistema", "Usuario"]}
        # create welcome message
        now = datetime.utcnow().isoformat()
        msg = {'id': str(uuid.uuid4()), 'conv_id': conv_id, 'tipo':'Email', 'sender':'Sistema', 'body':f"Conversación {title} creada", 'timestamp': now, 'read': False, 'replied': False}
        save_message(msg)
        self.load_all_caches()
        self.refresh_conv_list()
        # select new
        idx = list(self.conversaciones.keys()).index(conv_id)
        self.conv_listbox.select_clear(0, "end")
        self.conv_listbox.select_set(idx)
        self.select_conversation(conv_id)

    def delete_conversation(self):
        sel = self.conv_listbox.curselection()
        if not sel:
            return
        conv_id = self.conv_id_by_index(sel[0])
        if messagebox.askyesno("Confirmar", "Eliminar conversación y mensajes?"):
            # delete messages from DB
            conn = sqlite3.connect(DB_PATH)
            c = conn.cursor()
            c.execute("DELETE FROM messages WHERE conv_id = ?", (conv_id,))
            conn.commit()
            conn.close()
            # delete conv meta
            del self.conversaciones[conv_id]
            self.load_all_caches()
            self.refresh_conv_list()
            self.chat_text.config(state="normal")
            self.chat_text.delete("1.0","end")
            self.chat_text.config(state="disabled")

    # ---------------------------
    # Observers management
    # ---------------------------
    def add_observer(self):
        nombre = simple_input_dialog(self.root, "Agregar usuario", "Nombre del usuario:")
        if not nombre:
            return
        obs = Observador(nombre)
        self.sujeto.agregar(obs)
        # also add to UI list
        self.obs_listbox.insert("end", f"{nombre} [{obs.id[:6]}]")
        # store mapping conv to observer inbox (for demo, create a conv per observer)
        conv_id = str(uuid.uuid4())
        self.conversaciones[conv_id] = {"title": f"Chat - {nombre}", "participants":[nombre]}
        # create welcome
        msg = {'id': str(uuid.uuid4()), 'conv_id': conv_id, 'tipo':'Email', 'sender':'Sistema', 'body':f"Hola {nombre} — chat creado", 'timestamp': datetime.utcnow().isoformat(), 'read': False, 'replied': False}
        save_message(msg)
        obs.inbox.append(msg['id'])
        self.load_all_caches()
        self.refresh_conv_list()

    def remove_observer(self):
        sel = self.obs_listbox.curselection()
        if not sel:
            return
        idx = sel[0]
        label = self.obs_listbox.get(idx)
        # find by id
        shortid = label.split("[")[-1].strip("]")
        for o in list(self.sujeto.observadores):
            if o.id.startswith(shortid):
                self.sujeto.eliminar(o)
                self.obs_listbox.delete(idx)
                messagebox.showinfo("Eliminado", f"Usuario {o.nombre} eliminado.")
                return
        messagebox.showwarning("No encontrado", "No se pudo eliminar el usuario.")

    # ---------------------------
    # Chat rendering and sending
    # ---------------------------
    def load_all_caches(self):
        self.messages_cache.clear()
        for conv_id in list(self.conversaciones.keys()):
            self.messages_cache[conv_id] = load_messages_for_conv(conv_id)

    def render_chat(self, conv_id):
        msgs = load_messages_for_conv(conv_id)
        self.chat_text.config(state="normal")
        self.chat_text.delete("1.0","end")
        for m in msgs:
            ts = datetime.fromisoformat(m['timestamp']).strftime("%Y-%m-%d %H:%M")
            # decide tag by sender (Sistema and others as recv)
            if m['sender'] == "Usuario":
                tag = "sent"
                align = "right"
            else:
                tag = "recv"
                align = "left"
            # message bubble: first meta line, then body
            self.chat_text.insert("end", f"{m['sender']} · {ts}\n", ("meta",))
            self.chat_text.insert("end", m['body'] + "\n\n", (tag,))
        self.chat_text.config(state="disabled")

        # mark messages as read (update DB)
        self.mark_messages_read(conv_id)
        self.refresh_conv_list()

    def clear_chat_view(self):
        self.chat_text.config(state="normal")
        self.chat_text.delete("1.0","end")
        self.chat_text.config(state="disabled")

    def mark_messages_read(self, conv_id):
        msgs = load_messages_for_conv(conv_id)
        changed = False
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        for m in msgs:
            if not m['read']:
                c.execute("UPDATE messages SET read = 1 WHERE id = ?", (m['id'],))
                changed = True
        if changed:
            conn.commit()
        conn.close()

    def send_message_from_entry(self):
        text = self.msg_entry.get().strip()
        if not text or not self.active_conv:
            return
        tipo = self.tipo_var.get()
        # send via factory
        factory = EmailFactory() if tipo == "Email" else SMSFactory()
        enviar_mensaje(factory, text, destinatario="usuario@example.com")
        # save message
        msg = {
            'id': str(uuid.uuid4()),
            'conv_id': self.active_conv,
            'tipo': tipo,
            'sender': 'Usuario',
            'body': text,
            'timestamp': datetime.utcnow().isoformat(),
            'read': False,
            'replied': False
        }
        save_message(msg)
        # add to chat view
        self.render_chat(self.active_conv)
        self.msg_entry.delete(0, 'end')
        # notify observers (state change demo)
        self.sujeto.notificar(f"Mensaje enviado en '{self.conversaciones[self.active_conv]['title']}'")

        # show popup notification for other users
        self.show_popup(f"Enviado: {text[:40]}", tipo)

    # ---------------------------
    # Reply selected message
    # ---------------------------
    def reply_selected_message(self):
        # find current selection in chat_text via indexes (we'll request user to select a line)
        try:
            # get current selection if any (user selects text)
            sel = self.chat_text.get("sel.first", "sel.last")
        except tk.TclError:
            messagebox.showwarning("Seleccionar", "Selecciona el mensaje en la vista (clic y arrastra sobre el texto del mensaje).")
            return

        # We will open modal with sel as original
        self.open_reply_window(original=sel)

    def open_reply_window(self, original):
        win = tk.Toplevel(self.root)
        win.title("Responder")
        win.geometry("420x300")
        ttk.Label(win, text="Original:").pack(anchor="w", padx=8, pady=4)
        txt_orig = tk.Text(win, height=4, width=50)
        txt_orig.pack(padx=8)
        txt_orig.insert("1.0", original)
        txt_orig.config(state="disabled")

        ttk.Label(win, text="Respuesta:").pack(anchor="w", padx=8, pady=4)
        txt_resp = tk.Text(win, height=6, width=50)
        txt_resp.pack(padx=8)

        def send_resp():
            resp = txt_resp.get("1.0", "end").strip()
            if not resp:
                return
            tipo = self.tipo_var.get()
            factory = EmailFactory() if tipo == "Email" else SMSFactory()
            enviar_mensaje(factory, resp, destinatario="usuario@example.com")
            # save as new message (prefix RE:)
            msg = {
                'id': str(uuid.uuid4()),
                'conv_id': self.active_conv,
                'tipo': tipo,
                'sender': 'Usuario',
                'body': "RE: " + resp,
                'timestamp': datetime.utcnow().isoformat(),
                'read': False,
                'replied': True
            }
            save_message(msg)
            self.render_chat(self.active_conv)
            win.destroy()
            self.show_popup("Respuesta enviada", tipo)

        ttk.Button(win, text="Enviar respuesta", command=send_resp).pack(pady=8)

    # ---------------------------
    # Popups (notification)
    # ---------------------------
    def show_popup(self, text, tipo="Email", duration=2500):
        # small Toplevel that self-destroys
        def _show():
            with self.popup_lock:
                popup = tk.Toplevel(self.root)
                popup.overrideredirect(True)
                popup.attributes("-topmost", True)
                popup.configure(bg="#0b1220")
                # position at top-right
                x = self.root.winfo_x() + self.root.winfo_width() - 320
                y = self.root.winfo_y() + 30
                popup.geometry(f"300x70+{x}+{y}")
                # content
                lbl_type = tk.Label(popup, text=f"{tipo} · Notificación", bg="#0b1220", fg=self.fg, font=("Arial",10,"bold"))
                lbl_type.pack(anchor="w", padx=10, pady=4)
                lbl_msg = tk.Label(popup, text=text, bg="#0b1220", fg=self.fg, wraplength=280, justify="left")
                lbl_msg.pack(anchor="w", padx=10)
                # auto destroy
                popup.after(duration, popup.destroy)
                popup.mainloop()
        # run in thread to not block UI
        threading.Thread(target=_show, daemon=True).start()

    # ---------------------------
    # Misc
    # ---------------------------
    def trigger_state_change(self):
        estado = simple_input_dialog(self.root, "Cambiar estado", "Nuevo estado:")
        if not estado:
            return
        self.sujeto.notificar(estado)
        messagebox.showinfo("Notificado", "Todos los observadores fueron notificados.")
        self.show_popup(f"Estado: {estado}", "Sistema")

    def toggle_theme(self):
        # simple toggle: swap background colors with lighter scheme
        if self.bg == "#0f1720":
            # light
            self.bg = "#f5f7fb"; self.panel_bg = "#f0f3f8"; self.fg = "#0b1220"
            self.chat_text.config(bg="#ffffff", fg=self.fg)
            self.root.configure(bg=self.bg)
        else:
            self.set_dark_theme()
            self.chat_text.config(bg="#07131a", fg=self.fg)
            self.root.configure(bg=self.bg)

    def show_chat_context_menu(self, event):
        menu = tk.Menu(self.root, tearoff=0)
        menu.add_command(label="Responder", command=self.reply_selected_message)
        menu.add_command(label="Copiar", command=lambda: self.root.clipboard_append(self.chat_text.get("sel.first", "sel.last")) if self.chat_text.tag_ranges("sel") else None)
        menu.post(event.x_root, event.y_root)

# ---------------------------
# Utilities
# ---------------------------

def simple_input_dialog(parent, title, prompt):
    dialog = tk.Toplevel(parent)
    dialog.title(title)
    dialog.geometry("350x140")
    dialog.transient(parent)
    dialog.grab_set()
    ttk.Label(dialog, text=prompt).pack(padx=8, pady=8)
    entry = ttk.Entry(dialog)
    entry.pack(padx=8, pady=4, fill="x")
    result = {'value': None}
    def ok():
        result['value'] = entry.get().strip()
        dialog.destroy()
    ttk.Button(dialog, text="OK", command=ok).pack(pady=8)
    parent.wait_window(dialog)
    return result['value']

# ---------------------------
# Run
# ---------------------------

if __name__ == "__main__":
    root = tk.Tk()
    app = ChatApp(root)
    root.mainloop()
