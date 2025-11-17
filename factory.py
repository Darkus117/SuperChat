from abc import ABC, abstractmethod

# Producto abstracto
class Notificacion(ABC):
    @abstractmethod
    def enviar(self, mensaje):
        pass

# Productos concretos
class Email(Notificacion):
    def enviar(self, mensaje):
        print(f"Enviando correo: {mensaje}")

class SMS(Notificacion):
    def enviar(self, mensaje):
        print(f"Enviando SMS: {mensaje}")

# Creador abstracto
class NotificacionFactory(ABC):
    @abstractmethod
    def crear_notificacion(self):
        pass

# Creadores concretos
class EmailFactory(NotificacionFactory):
    def crear_notificacion(self):
        return Email()

class SMSFactory(NotificacionFactory):
    def crear_notificacion(self):
        return SMS()

# Función de uso
def enviar_mensaje(factory: NotificacionFactory, mensaje):
    notificacion = factory.crear_notificacion()
    notificacion.enviar(mensaje)
