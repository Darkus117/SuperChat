class Sujeto:
    def __init__(self):
        self.observadores = []
        self.estado = None

    def agregar(self, observador):
        self.observadores.append(observador)

    def eliminar(self, observador):
        self.observadores.remove(observador)

    def notificar(self):
        for obs in self.observadores:
            obs.actualizar(self.estado)

    def cambiar_estado(self, nuevo_estado):
        self.estado = nuevo_estado
        print(f"Estado cambiado a: {nuevo_estado}")
        self.notificar()


class Observador:
    def actualizar(self, estado):
        print(f"Observador detectó cambio: {estado}")
