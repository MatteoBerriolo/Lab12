from database.DB_connect import DBConnect
from model.magazzino import Magazzino

class DAO:
    """
    Implementare tutte le funzioni necessarie a interrogare il database.
    """

    @staticmethod
    def get_magazzini():
        """
        Legge tutti i magazzini.
        :return: lista di oggetti Magazzino
        """
        conn = DBConnect.get_connection()
        result = []
        cursor = conn.cursor(dictionary=True)  # ogni riga è un dizionario {colonna: valore}
        # Colonne elencate esplicitamente: se la tabella ne avesse altre, Magazzino(**row) non si romperebbe
        cursor.execute("SELECT id, nome, citta, superficie, capienza, attivo FROM magazzino")
        for row in cursor:
            result.append(Magazzino(**row))
        cursor.close()
        conn.close()  # il pool ha poche connessioni: restituirle sempre
        return result

    @staticmethod
    def get_rotte(anno):
        """
        Legge le rotte aperte fino all'anno indicato (compreso).
        Servono solo i campi necessari al calcolo del peso.
        :param anno: anno limite
        :return: lista di tuple (id_magazzino1, id_magazzino2, distanza, tipo_strada)
        """
        conn = DBConnect.get_connection()
        result = []
        cursor = conn.cursor(dictionary=True)
        # %s = segnaposto del parametro (mai scrivere l'anno nella stringa: SQL injection)
        query = """SELECT id_magazzino1, id_magazzino2, distanza, tipo_strada
                       FROM rotta
                       WHERE anno <= %s"""
        cursor.execute(query, (anno,))  # i parametri vanno passati come tupla: (anno,)
        for row in cursor:
            # float(): MySQL può restituire la distanza come Decimal, che non si moltiplica con 1.5
            result.append((row["id_magazzino1"], row["id_magazzino2"],
                           float(row["distanza"]), row["tipo_strada"]))
        cursor.close()
        conn.close()
        return result
