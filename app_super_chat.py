#!/usr/bin/env python3


import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import threading
import sqlite3
import uuid
import os
from datetime import datetime
import random
import time
from PIL import Image, ImageTk
from abc import ABC, abstractmethod

# ---------------------------
# CONFIG / DB PATH
# ---------------------------
DB_PATH = "superchat.db"

# ---------------------------
# FACTORY: Notificaciones (simuladas)
# ---------------------------
class Notificacion(ABC):
    @abstractmethod
    def enviar(self, mensaje, destinatario=None):
        pass

class Email(Notificacion):
    def enviar(self, mensaje, destinatario=None):
        return f"[Email simulado] a {destinatario or 'destinatario'}: {mensaje}"

class SMS(Notificacion):
    def enviar(self, mensaje, destinatario=None):
        return f"[SMS simulado] a {destinatario or 'destinatario'}: {mensaje}"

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
    resultado = noti.enviar(mensaje, destinatario)
    print(resultado)
    return resultado

# ---------------------------
# OBSERVER PATTERN
# ---------------------------
class Observador:
    def __init__(self, nombre):
        self.nombre = nombre
        self.id = str(uuid.uuid4())
        self.inbox = []

    def actualizar(self, estado):
        # reacción simple: se guarda en inbox (puede adaptarse)
        print(f"[{self.nombre}] Observador detectó estado: {estado}")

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
# VANESSA BOT (IA AMIGA)
# ---------------------------
class VanessaBot:
    def __init__(self):
        self.name = "Vanessa 💖"
        # personalidad: cariñosa, informal
        self.saludos = ["Holaaa, ¿cómo vas? 😊", "¡Hey! ¿qué cuentas? 💕", "Aquí estoy, cuéntame"]
        self.tristeza = ["Ayyy, ven aquí 🫂", "Lo siento mucho… estoy contigo 💗", "Uf, duele eso... ¿quieres hablar?"]
        self.alegria = ["JAJA me hiciste reír 😂", "Qué buenoooo 😍", "Celebrémoslo 🎉"]
        self.amor = ["Jajaja cuéntame más del drama romántico 😏", "Ayyy qué bonito 💞"]
        self.estres = ["Respira, uno a la vez 💪", "Te acompaño, lo resolverás"]
        self.generico = ["Mmm, cuéntame más...", "Te escucho 💗", "¿Y eso cómo te hace sentir?"]

    def generar_respuesta(self, mensaje):
        m = mensaje.lower()
        if any(w in m for w in ["hola", "hey", "holaa", "holaaa", "buenas"]):
            return random.choice(self.saludos)
        if any(w in m for w in ["triste", "mal", "solo", "depre", "deprimido"]):
            return random.choice(self.tristeza)
        if any(w in m for w in ["feliz", "bien", "contento", "alegre", "genial"]):
            return random.choice(self.alegria)
        if any(w in m for w in ["amor", "me gusta", "me encanta", "te amo"]):
            return random.choice(self.amor)
        if any(w in m for w in ["estres", "estresado", "estresada", "trabajo"]):
            return random.choice(self.estres)
        return random.choice(self.generico)

    def responder(self, mensaje_usuario, delay_min=0.6, delay_max=1.6):
        # Simula que está escribiendo
        time.sleep(random.uniform(delay_min, delay_max))
        return {
            "id": str(uuid.uuid4()),
            "sender": self.name,
            "body": self.generar_respuesta(mensaje_usuario),
            "timestamp": datetime.utcnow().isoformat(),
            "tipo": "Chat"
        }

# ---------------------------
# PERSISTENCIA (SQLite)
# ---------------------------
def init_db():
    create_new = not os.path.exists(DB_PATH)
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    # conversaciones: solo metadata
    c.execute('''
        CREATE TABLE IF NOT EXISTS conversations (
            id TEXT PRIMARY KEY,
            title TEXT,
            fixed INTEGER DEFAULT 0,
            avatar TEXT
        )
    ''')
    c.execute('''
        CREATE TABLE IF NOT EXISTS messages (
            id TEXT PRIMARY KEY,
            conv_id TEXT,
            tipo TEXT,
            sender TEXT,
            body TEXT,
            timestamp TEXT,
            read INTEGER DEFAULT 0,
            replied INTEGER DEFAULT 0
        )
    ''')
    conn.commit()
    conn.close()

def save_conversation(conv_id, title, fixed=False, avatar=None):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''
        INSERT OR REPLACE INTO conversations (id, title, fixed, avatar)
        VALUES (?, ?, ?, ?)
    ''', (conv_id, title, int(bool(fixed)), avatar))
    conn.commit()
    conn.close()

def load_conversations():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT id, title, fixed, avatar FROM conversations")
    rows = c.fetchall()
    conn.close()
    convs = {}
    for r in rows:
        convs[r[0]] = {"title": r[1], "fixed": bool(r[2]), "avatar": r[3]}
    return convs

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
    messages = []
    for r in rows:
        messages.append({
            "id": r[0],
            "tipo": r[1],
            "sender": r[2],
            "body": r[3],
            "timestamp": r[4],
            "read": bool(r[5]),
            "replied": bool(r[6])
        })
    return messages

def delete_conv_and_messages(conv_id):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("DELETE FROM messages WHERE conv_id = ?", (conv_id,))
    c.execute("DELETE FROM conversations WHERE id = ?", (conv_id,))
    conn.commit()
    conn.close()

# ---------------------------
# UTIL: dialog simple
# ---------------------------
def simple_input_dialog(parent, title, prompt):
    dialog = tk.Toplevel(parent)
    dialog.title(title)
    dialog.geometry("360x140")
    dialog.transient(parent)
    dialog.grab_set()
    ttk.Label(dialog, text=prompt).pack(padx=8, pady=8)
    entry = ttk.Entry(dialog)
    entry.pack(padx=8, pady=4, fill="x")
    result = {"value": None}
    def ok():
        result["value"] = entry.get().strip()
        dialog.destroy()
    ttk.Button(dialog, text="OK", command=ok).pack(pady=8)
    parent.wait_window(dialog)
    return result["value"]

# ---------------------------
# UI: Aplicación principal
# ---------------------------
class SuperChatApp:
    def __init__(self, root):
        init_db()
        self.root = root
        self.root.title("SuperChat — Vanessa integrada")
        self.root.geometry("1100x700")
        self.root.minsize(900,600)

        # estilos / tema
        self.set_dark_theme()

        # Core
        self.sujeto = Sujeto()
        self.observers_map = {}  # id->Observador
        self.vanessa_bot = VanessaBot()

        # conversations loaded from DB + in-memory
        self.conversaciones = load_conversations()  # conv_id -> meta
        self.ordered_conv_ids = []

        # if Vanessa conversation not exists, create it (fixed)
        self.ensure_vanessa_conv()

        # UI assets
        self.avatars = {}  # conv_id -> PhotoImage
        self.load_avatar_images()

        # Build UI
        self.build_ui()

        # load messages cache and select vanessa
        self.refresh_conv_list()
        self.select_conv(self.vanessa_conv_id)

    # ---------------------------
    # Theming
    # ---------------------------
    def set_dark_theme(self):
        self.bg = "#0f1720"
        self.panel_bg = "#0b1220"
        self.fg = "#e6eef6"
        self.accent = "#2ea3ff"
        self.style = ttk.Style()
        self.style.theme_use("clam")
        self.style.configure("TFrame", background=self.panel_bg)
        self.style.configure("TLabel", background=self.panel_bg, foreground=self.fg)
        self.style.configure("TButton", background=self.panel_bg, foreground=self.fg)
        self.style.configure("TEntry", fieldbackground="#1b2430", foreground=self.fg)
        self.root.configure(bg=self.bg)

    # ---------------------------
    # Ensure Vanessa conversation exists and is fixed
    # ---------------------------
    def ensure_vanessa_conv(self):
        # find by title "Vanessa 💖" or create
        found = None
        for cid, m in self.conversaciones.items():
            if m.get("title") == self.vanessa_bot.name:
                found = cid
                break
        if found:
            self.vanessa_conv_id = found
            # mark Vanessa as fixed in DB (if not)
            save_conversation(self.vanessa_conv_id, self.vanessa_bot.name, fixed=True, avatar="vanessa.png")
            self.conversaciones[self.vanessa_conv_id]["fixed"] = True
            self.conversaciones[self.vanessa_conv_id]["avatar"] = "vanessa.png"
            return

        # create conv
        self.vanessa_conv_id = str(uuid.uuid4())
        self.conversaciones[self.vanessa_conv_id] = {"title": self.vanessa_bot.name, "fixed": True, "avatar": "vanessa.png"}
        save_conversation(self.vanessa_conv_id, self.vanessa_bot.name, fixed=True, avatar="vanessa.png")
        # welcome message from Vanessa
        now = datetime.utcnow().isoformat()
        msg = {
            "id": str(uuid.uuid4()),
            "conv_id": self.vanessa_conv_id,
            "tipo": "Chat",
            "sender": self.vanessa_bot.name,
            "body": "Holaaa 💕 soy Vanessa, me tienes anclada siempre. ¿Qué quieres contarme hoy?",
            "timestamp": now,
            "read": False
        }
        save_message(msg)

    # ---------------------------
    # Avatar loader
    # ---------------------------
    def load_avatar_images(self):
        # try load vanessa
        for cid, meta in list(self.conversaciones.items()):
            avatar_file = meta.get("avatar")
            if avatar_file and os.path.exists(avatar_file):
                try:
                    img = Image.open(avatar_file).resize((42,42))
                    self.avatars[cid] = ImageTk.PhotoImage(img)
                except Exception as e:
                    self.avatars[cid] = None
            else:
                self.avatars[cid] = None

    # ---------------------------
    # Build UI
    # ---------------------------
    def build_ui(self):
        main = ttk.Frame(self.root)
        main.pack(fill="both", expand=True, padx=8, pady=8)

        left = ttk.Frame(main, width=260)
        left.pack(side="left", fill="y")

        center = ttk.Frame(main)
        center.pack(side="left", fill="both", expand=True, padx=8)

        right = ttk.Frame(main, width=260)
        right.pack(side="right", fill="y")

        # LEFT: bandeja (conversaciones)
        ttk.Label(left, text="Bandeja", font=("Arial", 14)).pack(anchor="w", padx=8, pady=6)
        self.conv_listbox = tk.Listbox(left, width=35, height=30, bg="#071018", fg=self.fg, bd=0, highlightthickness=0)
        self.conv_listbox.pack(padx=6, pady=4, fill="y")
        self.conv_listbox.bind("<<ListboxSelect>>", self.on_conv_select)

        btn_frame = ttk.Frame(left)
        btn_frame.pack(fill="x", padx=6, pady=4)
        ttk.Button(btn_frame, text="Nueva conversación", command=self.new_conversation).pack(side="left", fill="x", expand=True)
        ttk.Button(btn_frame, text="Borrar", command=self.delete_conversation).pack(side="left", padx=4)

        ttk.Button(left, text="Importar Avatar (conv)", command=self.import_avatar_for_selected).pack(padx=6, pady=6, fill="x")

        # CENTER: chat area
        header = ttk.Frame(center)
        header.pack(fill="x")
        self.chat_title_label = ttk.Label(header, text="Seleccione conversación", font=("Arial", 16))
        self.chat_title_label.pack(anchor="w", pady=6)

        self.chat_canvas = tk.Text(center, state="disabled", wrap="word", bg="#071826", fg=self.fg, padx=10, pady=10, bd=0)
        self.chat_canvas.pack(fill="both", expand=True)

        # tags for styling
        self.chat_canvas.tag_configure("meta", foreground="#9fb3c8", font=("Arial", 9))
        self.chat_canvas.tag_configure("recv", lmargin1=10, lmargin2=10, rmargin=120, spacing3=6, background="#0f2430", spacing1=2)
        self.chat_canvas.tag_configure("sent", lmargin1=120, lmargin2=10, rmargin=10, spacing3=6, background="#12321a", spacing1=2, foreground="#eaffea")
        self.chat_canvas.tag_configure("typing", foreground="#cfcfcf", font=("Arial", 9, "italic"))

        # entry + controls
        bottom = ttk.Frame(center)
        bottom.pack(fill="x", pady=6)
        self.msg_entry = ttk.Entry(bottom)
        self.msg_entry.pack(side="left", fill="x", expand=True, padx=6)
        self.msg_entry.bind("<Return>", lambda e: self.send_message())

        self.tipo_var = tk.StringVar(value="Chat")
        ttk.Radiobutton(bottom, text="Chat", variable=self.tipo_var, value="Chat").pack(side="left")
        ttk.Radiobutton(bottom, text="Email", variable=self.tipo_var, value="Email").pack(side="left")
        ttk.Radiobutton(bottom, text="SMS", variable=self.tipo_var, value="SMS").pack(side="left")

        ttk.Button(bottom, text="Enviar", command=self.send_message).pack(side="left", padx=6)
        ttk.Button(bottom, text="Responder seleccionado", command=self.reply_selected).pack(side="left", padx=6)

        # RIGHT: observers / actions
        ttk.Label(right, text="Usuarios / Observadores", font=("Arial", 12)).pack(anchor="w", padx=8, pady=6)
        self.obs_listbox = tk.Listbox(right, width=36, height=12, bg="#071018", fg=self.fg, bd=0, highlightthickness=0)
        self.obs_listbox.pack(padx=6, pady=4)

        obs_btns = ttk.Frame(right)
        obs_btns.pack(fill="x", padx=6)
        ttk.Button(obs_btns, text="Agregar usuario", command=self.add_observer).pack(fill="x")
        ttk.Button(obs_btns, text="Eliminar usuario", command=self.remove_observer).pack(fill="x", pady=4)

        ttk.Separator(right).pack(fill="x", pady=8)
        ttk.Button(right, text="Cambiar estado (notificar)", command=self.change_state).pack(fill="x", padx=6, pady=4)
        ttk.Button(right, text="Modo claro/oscuro", command=self.toggle_theme).pack(fill="x", padx=6, pady=4)
        ttk.Button(right, text="Exportar conversación", command=self.export_conv).pack(fill="x", padx=6, pady=4)

        # bind right-click context on chat text
        self.chat_canvas.bind("<Button-3>", self.chat_context_menu)

        # load observers from nothing (start empty)
        self.refresh_observers_ui()

    # ---------------------------
    # conversation helpers
    # ---------------------------
    def refresh_conv_list(self):
        # load from DB to be safe
        self.conversaciones = load_conversations()
        # ensure Vanessa present
        if self.vanessa_conv_id not in self.conversaciones:
            # fallback create
            self.conversaciones[self.vanessa_conv_id] = {"title": self.vanessa_bot.name, "fixed": True, "avatar": "vanessa.png"}
            save_conversation(self.vanessa_conv_id, self.vanessa_bot.name, fixed=True, avatar="vanessa.png")

        # order: fixed first
        convs = list(self.conversaciones.items())
        convs.sort(key=lambda x: (0 if x[1].get("fixed") else 1, x[1]["title"]))
        self.ordered_conv_ids = []
        self.conv_listbox.delete(0, "end")
        for cid, meta in convs:
            self.ordered_conv_ids.append(cid)
            unread = sum(1 for m in load_messages_for_conv(cid) if not m["read"])
            title = meta["title"] + (f" ({unread})" if unread else "")
            self.conv_listbox.insert("end", title)
        # load avatars mapping
        self.load_avatar_images()

    def on_conv_select(self, event):
        sel = self.conv_listbox.curselection()
        if not sel:
            return
        idx = sel[0]
        cid = self.ordered_conv_ids[idx]
        self.select_conv(cid)

    def select_conv(self, conv_id):
        self.active_conv = conv_id
        meta = self.conversaciones.get(conv_id, {})
        title = meta.get("title", "Conversación")
        self.chat_title_label.config(text=title)
        self.render_chat(conv_id)

    def new_conversation(self):
        title = simple_input_dialog(self.root, "Nueva conversación", "Nombre de la conversación:")
        if not title:
            return
        conv_id = str(uuid.uuid4())
        self.conversaciones[conv_id] = {"title": title, "fixed": False}
        save_conversation(conv_id, title, fixed=False, avatar=None)
        # create welcome message
        now = datetime.utcnow().isoformat()
        msg = {"id": str(uuid.uuid4()), "conv_id": conv_id, "tipo": "Chat", "sender": "Sistema", "body": f"Conversación '{title}' creada.", "timestamp": now, "read": False}
        save_message(msg)
        self.refresh_conv_list()

    def delete_conversation(self):
        sel = self.conv_listbox.curselection()
        if not sel:
            return
        idx = sel[0]
        cid = self.ordered_conv_ids[idx]
        if cid == self.vanessa_conv_id:
            messagebox.showwarning("Prohibido", "No puedes eliminar la conversación anclada de Vanessa.")
            return
        if messagebox.askyesno("Confirmar", "Eliminar conversación y mensajes?"):
            delete_conv_and_messages(cid)
            # also remove file avatar mapping if any
            self.refresh_conv_list()
            self.chat_canvas.config(state="normal")
            self.chat_canvas.delete("1.0","end")
            self.chat_canvas.config(state="disabled")

    def import_avatar_for_selected(self):
        sel = self.conv_listbox.curselection()
        if not sel:
            messagebox.showwarning("Seleccionar", "Selecciona una conversación primero.")
            return
        idx = sel[0]
        cid = self.ordered_conv_ids[idx]
        filename = filedialog.askopenfilename(title="Seleccionar avatar", filetypes=[("PNG/JPG","*.png;*.jpg;*.jpeg")])
        if not filename:
            return
        # copy or reference file - we save filename into DB
        save_conversation(cid, self.conversaciones[cid]['title'], fixed=self.conversaciones[cid].get('fixed', False), avatar=filename)
        self.refresh_conv_list()

    # ---------------------------
    # render chat
    # ---------------------------
    def render_chat(self, conv_id):
        msgs = load_messages_for_conv(conv_id)
        self.chat_canvas.config(state="normal")
        self.chat_canvas.delete("1.0", "end")

        for m in msgs:
            ts = datetime.fromisoformat(m["timestamp"]).strftime("%Y-%m-%d %H:%M")
            is_vanessa = (m["sender"] == self.vanessa_bot.name)
            # meta line
            if is_vanessa:
                # avatar if available
                avatar = self.avatars.get(conv_id)
                if avatar:
                    try:
                        self.chat_canvas.image_create("end", image=avatar)
                        self.chat_canvas.insert("end", " ")
                    except Exception:
                        pass
                self.chat_canvas.insert("end", f"{m['sender']} · {ts}\n", ("meta",))
                self.chat_canvas.insert("end", m["body"] + "\n\n", ("recv",))
            else:
                # other sender
                self.chat_canvas.insert("end", f"{m['sender']} · {ts}\n", ("meta",))
                # align sent vs recv by tag (simplified)
                if m["sender"] == "Tú":
                    self.chat_canvas.insert("end", m["body"] + "\n\n", ("sent",))
                else:
                    self.chat_canvas.insert("end", m["body"] + "\n\n", ("recv",))

        self.chat_canvas.config(state="disabled")
        # mark read
        self.mark_read(conv_id)
        # refresh conv list (unread counts)
        self.refresh_conv_list()

    def mark_read(self, conv_id):
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute("UPDATE messages SET read = 1 WHERE conv_id = ?", (conv_id,))
        conn.commit()
        conn.close()

    # ---------------------------
    # sending messages and Vanessa logic
    # ---------------------------
    def send_message(self, text_override=None, tipo_override=None):
        text = text_override if text_override is not None else self.msg_entry.get().strip()
        tipo = tipo_override if tipo_override is not None else self.tipo_var.get()
        if not text or not hasattr(self, "active_conv") or self.active_conv is None:
            return

        # Decide sender label "Tú" for messages typed in the app
        sender_label = "Tú"
        msg = {
            "id": str(uuid.uuid4()),
            "conv_id": self.active_conv,
            "tipo": tipo,
            "sender": sender_label,
            "body": text,
            "timestamp": datetime.utcnow().isoformat(),
            "read": True,
            "replied": False
        }
        save_message(msg)
        if text_override is None:
            self.msg_entry.delete(0, "end")
        self.render_chat(self.active_conv)

        # If tipo is Email or SMS, use Factory
        if tipo == "Email":
            enviar_mensaje(EmailFactory(), text, destinatario="dest@example.com")
        elif tipo == "SMS":
            enviar_mensaje(SMSFactory(), text, destinatario="+1234567890")

        # Notify observers about message in this conversation
        # We'll notify with a short description
        self.sujeto.notificar(f"Nuevo mensaje en '{self.conversaciones[self.active_conv]['title']}'")

        # Show popup notification
        self.show_popup(f"Enviado: {text[:40]}", tipo)

        # If current conv is Vanessa -> she replies AND is also an observer (option C)
        if self.active_conv == self.vanessa_conv_id:
            # show typing indicator
            self.show_typing_indicator(self.vanessa_conv_id)
            def responder():
                resp = self.vanessa_bot.responder(text)
                resp["conv_id"] = self.vanessa_conv_id
                save_message(resp)
                # if we are still in Vanessa conv, re-render
                self.render_chat(self.vanessa_conv_id)
                self.show_popup("Vanessa respondió", "Chat")
            threading.Thread(target=responder, daemon=True).start()

    def show_typing_indicator(self, conv_id, duration=1200):
        # insert a temporary "Vanessa está escribiendo..."
        self.chat_canvas.config(state="normal")
        pos = self.chat_canvas.index("end")
        self.chat_canvas.insert("end", f"{self.vanessa_bot.name} está escribiendo...\n", ("typing",))
        self.chat_canvas.config(state="disabled")
        def remover():
            time.sleep(duration/1000.0)
            self.chat_canvas.config(state="normal")
            # remove last occurrence of typing line (approximation)
            content = self.chat_canvas.get("1.0", "end")
            idx = content.rfind(f"{self.vanessa_bot.name} está escribiendo...\n")
            if idx != -1:
                # convert idx (char index) to text index and delete that line
                # crude approach: delete last 2 lines
                try:
                    end = self.chat_canvas.index("end-1c")
                    # delete last 2 lines
                    self.chat_canvas.delete(f"{end} linestart -2 lines", "end")
                except Exception:
                    pass
            self.chat_canvas.config(state="disabled")
        threading.Thread(target=remover, daemon=True).start()

    # ---------------------------
    # Reply / select text
    # ---------------------------
    def reply_selected(self):
        # require user to select text in chat_canvas
        try:
            sel = self.chat_canvas.get("sel.first", "sel.last")
        except tk.TclError:
            messagebox.showwarning("Seleccionar", "Selecciona el texto del mensaje que quieres responder (clic y arrastra).")
            return
        # open modal
        win = tk.Toplevel(self.root)
        win.title("Responder")
        win.geometry("420x300")
        ttk.Label(win, text="Original:").pack(anchor="w", padx=8, pady=4)
        txt_orig = tk.Text(win, height=4, width=50)
        txt_orig.pack(padx=8)
        txt_orig.insert("1.0", sel)
        txt_orig.config(state="disabled")
        ttk.Label(win, text="Respuesta:").pack(anchor="w", padx=8, pady=4)
        txt_resp = tk.Text(win, height=6, width=50)
        txt_resp.pack(padx=8)
        def send_resp():
            resp = txt_resp.get("1.0", "end").strip()
            if not resp:
                return
            tipo = self.tipo_var.get()
            # send as normal message into active conv
            self.send_message(text_override="RE: " + resp, tipo_override=tipo)
            win.destroy()
        ttk.Button(win, text="Enviar respuesta", command=send_resp).pack(pady=8)

    # ---------------------------
    # Observers management (usuarios)
    # ---------------------------
    def add_observer(self):
        nombre = simple_input_dialog(self.root, "Agregar usuario", "Nombre del usuario:")
        if not nombre:
            return
        obs = Observador(nombre)
        self.sujeto.agregar(obs)
        self.observers_map[obs.id] = obs
        self.refresh_observers_ui()
        # also create a conversation for this observer
        conv_id = str(uuid.uuid4())
        title = f"Chat - {nombre}"
        save_conversation(conv_id, title, fixed=False, avatar=None)
        msg = {"id": str(uuid.uuid4()), "conv_id": conv_id, "tipo": "Chat", "sender": "Sistema", "body": f"Bienvenido {nombre}", "timestamp": datetime.utcnow().isoformat(), "read": False}
        save_message(msg)
        self.refresh_conv_list()

    def remove_observer(self):
        sel = self.obs_listbox.curselection()
        if not sel:
            return
        idx = sel[0]
        label = self.obs_listbox.get(idx)
        # label format "Name [id6]"
        if "[" in label and "]" in label:
            shortid = label.split("[")[-1].strip("]")
            for oid, obs in list(self.observers_map.items()):
                if oid.startswith(shortid):
                    self.sujeto.eliminar(obs)
                    del self.observers_map[oid]
                    self.refresh_observers_ui()
                    messagebox.showinfo("Eliminado", f"Usuario {obs.nombre} eliminado.")
                    return
        messagebox.showwarning("No encontrado", "No se pudo identificar el usuario.")

    def refresh_observers_ui(self):
        self.obs_listbox.delete(0, "end")
        for oid, obs in self.observers_map.items():
            self.obs_listbox.insert("end", f"{obs.nombre} [{oid[:6]}]")

    # ---------------------------
    # State change (notificar)
    # ---------------------------
    def change_state(self):
        nuevo = simple_input_dialog(self.root, "Cambiar estado", "Nuevo estado del sistema:")
        if not nuevo:
            return
        # notify subject
        self.sujeto.notificar(nuevo)
        # Vanessa is also an observer in option C -> we should call her actualizar method too (simulate)
        # but we already added Vanessa as conversation; also save a system message in her chat so she can comment
        # create a system message to Vanessa's chat
        now = datetime.utcnow().isoformat()
        sys_msg = {"id": str(uuid.uuid4()), "conv_id": self.vanessa_conv_id, "tipo": "System", "sender": "Sistema", "body": f"Estado cambiado: {nuevo}", "timestamp": now, "read": False}
        save_message(sys_msg)
        # Vanessa as observer may reply to it
        def vanessa_react():
            resp = self.vanessa_bot.responder(nuevo)
            resp["conv_id"] = self.vanessa_conv_id
            save_message(resp)
            self.render_chat(self.vanessa_conv_id)
            self.show_popup("Vanessa comentó el estado", "Sistema")
        threading.Thread(target=vanessa_react, daemon=True).start()
        messagebox.showinfo("Notificado", "Observadores notificados y Vanessa comentará en su chat.")

    # ---------------------------
    # Popup notification (small top-right)
    # ---------------------------
    def show_popup(self, text, tipo="Info", duration=2200):
        def _show():
            popup = tk.Toplevel(self.root)
            popup.overrideredirect(True)
            popup.attributes("-topmost", True)
            popup.configure(bg="#071224")
            # position at top-right relative to main window
            x = self.root.winfo_x() + self.root.winfo_width() - 320
            y = self.root.winfo_y() + 40
            popup.geometry(f"300x70+{x}+{y}")
            lbl_type = tk.Label(popup, text=f"{tipo}", bg="#071224", fg=self.fg, font=("Arial",10,"bold"))
            lbl_type.pack(anchor="w", padx=10, pady=4)
            lbl_msg = tk.Label(popup, text=text, bg="#071224", fg=self.fg, wraplength=280, justify="left")
            lbl_msg.pack(anchor="w", padx=10)
            popup.after(duration, popup.destroy)
            popup.mainloop()
        threading.Thread(target=_show, daemon=True).start()

    # ---------------------------
    # Context menu on chat
    # ---------------------------
    def chat_context_menu(self, event):
        menu = tk.Menu(self.root, tearoff=0)
        menu.add_command(label="Responder seleccionado", command=self.reply_selected)
        menu.add_command(label="Copiar", command=self.copy_selected_chat)
        menu.post(event.x_root, event.y_root)

    def copy_selected_chat(self):
        try:
            sel = self.chat_canvas.get("sel.first", "sel.last")
            self.root.clipboard_clear()
            self.root.clipboard_append(sel)
            messagebox.showinfo("Copiado", "Texto copiado al portapapeles.")
        except tk.TclError:
            messagebox.showwarning("Seleccionar", "Selecciona texto primero.")

    # ---------------------------
    # Theme toggle
    # ---------------------------
    def toggle_theme(self):
        if self.bg == "#0f1720":
            # light
            self.bg = "#f5f7fb"; self.panel_bg = "#f0f3f8"; self.fg = "#0b1220"
            self.chat_canvas.config(bg="#ffffff", fg=self.fg)
            self.root.configure(bg=self.bg)
        else:
            self.set_dark_theme()
            self.chat_canvas.config(bg="#071826", fg=self.fg)
            self.root.configure(bg=self.bg)

    # ---------------------------
    # Export conversation simple (text)
    # ---------------------------
    def export_conv(self):
        if not hasattr(self, "active_conv") or not self.active_conv:
            messagebox.showwarning("Seleccionar", "Selecciona una conversación primero.")
            return
        msgs = load_messages_for_conv(self.active_conv)
        if not msgs:
            messagebox.showinfo("Sin mensajes", "No hay mensajes para exportar.")
            return
        path = filedialog.asksaveasfilename(defaultextension=".txt", filetypes=[("Text files","*.txt")])
        if not path:
            return
        with open(path, "w", encoding="utf-8") as f:
            for m in msgs:
                ts = datetime.fromisoformat(m["timestamp"]).strftime("%Y-%m-%d %H:%M")
                f.write(f"[{m['sender']}] {ts}\n{m['body']}\n\n")
        messagebox.showinfo("Exportado", f"Conversación exportada a {path}.")

# ---------------------------
# App start helper
# ---------------------------
def main():
    root = tk.Tk()
    app = SuperChatApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()
