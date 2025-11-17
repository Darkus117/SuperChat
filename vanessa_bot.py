import random
import time
from datetime import datetime
import uuid

class VanessaBot:
    def __init__(self):
        self.name = "Vanessa 💕"

        # Listas de respuestas dependiendo del tono detectado
        self.saludos = [
            "Holaaa, ¿cómo vas? 😊",
            "¡Heyyy! ¿qué cuentas? 💕",
            "Aquí estoy como siempre jajaja, ¿qué pasó?"
        ]

        self.tristeza = [
            "Ayyy entiendo perfectamente... ven aquí 🫂",
            "Uf, siento que estés pasando por eso… cuenta conmigo.",
            "Eso suena heavy… pero no estás solo, yo te apoyo 💗"
        ]

        self.alegria = [
            "JAJAJJAJA te pasas 😂😂",
            "¡ME ALEGRO MUCHO! 💖",
            "Eso suena súper, deberías celebrarlo 😎"
        ]

        self.amor = [
            "Omg no puede ser jajaja, cuéntame más, amo el drama romántico 😏",
            "Uff, cosas del corazón… siempre son intensas 😌",
            "Ayyy que bonito eso 💞"
        ]

        self.estres = [
            "Respira, Markus, todo pasa. Yo te acompaño 💕",
            "Suena estrés del feo, ¿quieres que lo hablemos?",
            "Tómatelo con calma, tú puedes con eso y más 💪"
        ]

        self.generico = [
            "Mmmm entiendo… ¿y cómo te hace sentir eso?",
            "Ok ok, te sigo leyendo 👀",
            "Interesante, cuéntame más…",
            "Estoy aquí escuchándote 💗",
            "¿Y tú qué opinas de eso?"
        ]


    def generar_respuesta(self, mensaje):
        mensaje = mensaje.lower()

        if any(p in mensaje for p in ["hola", "hey", "buenas", "ola"]):
            return random.choice(self.saludos)
        if any(p in mensaje for p in ["triste", "solo", "mal", "depre", "down"]):
            return random.choice(self.tristeza)
        if any(p in mensaje for p in ["feliz", "jaja", "jajaja", "bien", "contento"]):
            return random.choice(self.alegria)
        if any(p in mensaje for p in ["amor", "me gusta", "me encanta", "cariño"]):
            return random.choice(self.amor)
        if any(p in mensaje for p in ["estres", "estresado", "estresada", "mucho trabajo"]):
            return random.choice(self.estres)

        return random.choice(self.generico)


    def responder(self, mensaje_usuario):
        time.sleep(random.uniform(0.5, 1.8))  # simular que escribe

        respuesta = self.generar_respuesta(mensaje_usuario)

        return {
            "id": str(uuid.uuid4()),
            "sender": self.name,
            "body": respuesta,
            "timestamp": datetime.utcnow().isoformat(),
            "tipo": "Chat"
        }
