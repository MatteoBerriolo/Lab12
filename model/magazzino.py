from dataclasses import dataclass


@dataclass(frozen=True)
class Magazzino:
    """
    Una riga della tabella `magazzino`. I nodi del grafo sono oggetti di questa classe.
    frozen=True li rende "hashable", cioè utilizzabili come nodi di NetworkX.
    """
    id: int
    nome: str
    citta: str
    superficie: float
    capienza: int
    attivo: bool

    def __str__(self):
        # Usato quando la UI scrive f"{magazzino}": mostra solo il nome
        return self.nome