from factory import EmailFactory, SMSFactory, enviar_mensaje
from observer import Sujeto, Observador

# Sujeto que enviará notificaciones
sistema = Sujeto()

# Observadores (por ejemplo, usuarios)
usuario1 = Observador()
usuario2 = Observador()

sistema.agregar(usuario1)
sistema.agregar(usuario2)

# Cambiar estado (Observer)
sistema.cambiar_estado("Nueva versión disponible")

# Usar fábricas (Factory Method)
email_factory = EmailFactory()
sms_factory = SMSFactory()

enviar_mensaje(email_factory, "Actualización disponible")
enviar_mensaje(sms_factory, "Actualización disponible")
