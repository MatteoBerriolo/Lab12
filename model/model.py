import networkx as nx
from database.dao import DAO

class Model:
    # Fattore moltiplicativo del peso in base al tipo di strada (dalla traccia)
    FATTORI_STRADA = {"autostrada": 1, "statale": 1.5, "sterrata": 2}

    def __init__(self):
        """Definire le strutture dati utili"""
        self.G = nx.Graph()
        self._best_path = []
        self._best_cost = float("inf")

    def build_weighted_graph(self, year: int):
        """
        Costruisce il grafo pesato dei magazzini considerando solo le rotte con campo `anno` <= year passato
        come argomento.
        Il peso del grafo è dato dal prodotto "distanza * fattore_strada"
        """
        self.G.clear()  # evita di accumulare archi di calcoli precedenti

        # Dizionario id -> oggetto Magazzino: le rotte contengono solo gli id
        mappa = {m.id: m for m in DAO.get_magazzini()}

        for id1, id2, distanza, tipo in DAO.get_rotte(year):
            peso = distanza * self.FATTORI_STRADA[tipo.lower()]
            self.G.add_edge(mappa[id1], mappa[id2], weight=peso)

    def get_edges_weight_min_max(self):
        """
        Restituisce min e max peso degli archi nel grafo
        :return: il peso minimo degli archi nel grafo
        :return: il peso massimo degli archi nel grafo
        """
        # self.G.edges(data=True) restituisce (nodo1, nodo2, {"weight": ...}) per ogni arco
        pesi = [dati["weight"] for _, _, dati in self.G.edges(data=True)]
        if not pesi:
            return None, None  # il controller gestisce questo caso con un messaggio
        return min(pesi), max(pesi)

    def count_edges_by_threshold(self, soglia):
        """
        Conta il numero di archi con peso < soglia e > soglia
        :param soglia: soglia da considerare nel conteggio degli archi
        :return minori: archi con peso < soglia
        :return maggiori: archi con peso > soglia
        """
        minori = 0
        maggiori = 0
        for _, _, dati in self.G.edges(data=True):
            if dati["weight"] < soglia:
                minori += 1
            elif dati["weight"] > soglia:
                maggiori += 1
        return minori, maggiori

    """Implementare la parte di ricerca del cammino minimo"""

    def get_cammino_minimo(self, soglia):
        """
        Esegue entrambe le tecniche richieste dalla traccia e le confronta.
        :return: (lista di magazzini del cammino, costo totale); ([], 0) se non esiste
        """
        a_path, a_cost = self.get_shortest_path_networkx(soglia)
        b_path, b_cost = self.get_shortest_path_recursive(soglia)

        # Confrontiamo i costi, non i percorsi: a parità di costo i percorsi possono differire
        print("Metodi concordi:", abs(a_cost - b_cost) < 1e-9)

        return a_path, a_cost

    def get_path_edges(self, path):
        """
        Trasforma un cammino (lista di nodi) nella lista di archi con peso, per la stampa.
        :return: lista di tuple (nodo1, nodo2, peso)
        """
        return [(path[i], path[i + 1], self.G[path[i]][path[i + 1]]["weight"])
                for i in range(len(path) - 1)]

    def _filtered_graph(self, soglia):
        """
        Grafo con solo gli archi di peso > soglia (primo vincolo della traccia).
        """
        H = nx.Graph()
        for u, v, dati in self.G.edges(data=True):
            if dati["weight"] > soglia:
                H.add_edge(u, v, weight=dati["weight"])
        return H

    def get_shortest_path_networkx(self, soglia):
        """
        Tecnica 1: metodi NetworkX (Dijkstra).
        Non basta lo shortest_path di ogni coppia: se tra due nodi c'è un arco diretto
        economico, il percorso minimo sarebbe di 1 solo arco e verrebbe scartato, anche
        se esiste un percorso di 2 archi valido. Per questo fissiamo il primo arco (u, w)
        e cerchiamo il percorso più breve da w verso gli altri nodi nel grafo SENZA u:
        così il cammino u -> w -> ... ha sempre almeno 2 archi e non ripassa da u.
        """
        H = self._filtered_graph(soglia)
        best_path, best_cost = [], float("inf")

        for u in H.nodes:
            senza_u = H.subgraph([n for n in H.nodes if n != u])  # vista senza il nodo u
            for w in H.neighbors(u):
                peso_uw = H[u][w]["weight"]
                # distanze e percorsi minimi da w verso tutti i nodi raggiungibili
                distanze, percorsi = nx.single_source_dijkstra(senza_u, w, weight="weight")
                for x, dist in distanze.items():
                    if x == w:
                        continue  # w -> w vorrebbe dire cammino di un solo arco
                    costo = peso_uw + dist
                    if costo < best_cost:
                        best_cost = costo
                        best_path = [u] + percorsi[x]

        if not best_path:
            return [], 0
        return best_path, best_cost

    def get_shortest_path_recursive(self, soglia):
        """
        Tecnica 2: algoritmo ricorsivo. Prova i cammini a partire da ogni nodo.
        """
        H = self._filtered_graph(soglia)
        self._best_path = []
        self._best_cost = float("inf")

        for start in H.nodes:
            self._ricorsione(H, [start], 0)

        if not self._best_path:
            return [], 0
        return self._best_path, self._best_cost

    def _ricorsione(self, H, parziale, costo):
        """
        :param parziale: cammino costruito finora (lista di nodi)
        :param costo: somma dei pesi degli archi di `parziale`
        """
        # POTATURA: i pesi sono positivi, quindi allungare il cammino può solo aumentare
        # il costo. Se siamo già peggiori del migliore trovato, inutile proseguire.
        if costo >= self._best_cost:
            return

        # CASO TERMINALE: almeno 3 nodi (= 2 archi), il cammino è valido.
        # Per lo stesso motivo di prima, estenderlo costerebbe di più: ci fermiamo qui.
        if len(parziale) >= 3:
            self._best_cost = costo
            self._best_path = list(parziale)  # copia: `parziale` verrà modificata dopo
            return

        # CASO RICORSIVO: proviamo ogni vicino non ancora presente nel cammino
        ultimo = parziale[-1]
        for vicino in H.neighbors(ultimo):
            if vicino not in parziale:
                parziale.append(vicino)
                self._ricorsione(H, parziale, costo + H[ultimo][vicino]["weight"])
                parziale.pop()  # backtracking: torna allo stato precedente
