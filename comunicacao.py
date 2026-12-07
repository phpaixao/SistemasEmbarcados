"""Serial e interpretacao das linhas enviadas pelo ESP32."""
import re
import serial
from serial.tools import list_ports

CLASSES = {"Pequeno", "Medio", "Grande", "Sem objeto"}
_DIST = r"(---|[0-9]+(?:\.[0-9]+)?\s*cm)"
_RE_ROTULOS = re.compile(
    rf"S1:\s*{_DIST}\s*\|\s*S2:\s*{_DIST}\s*\|\s*"
    r"Comprimento:\s*([0-9]+(?:\.[0-9]+)?)\s*cm\s*\|\s*Classe:\s*(.+?)\s*$"
)


def interpretar(linha):
    """Retorna (d1, d2, comp, classe), ou None se ambos falharem."""
    linha = linha.strip()
    if re.fullmatch(r"S1:\s*---\s*\|\s*S2:\s*---\s*\|\s*Medicao invalida", linha):
        return None
    m = _RE_ROTULOS.fullmatch(linha)
    if not m:
        raise ValueError(f"Linha invalida: {linha!r}")
    d1, d2, comp, classe = m.groups()
    d1 = -1.0 if d1 == "---" else float(d1.replace("cm", "").strip())
    d2 = -1.0 if d2 == "---" else float(d2.replace("cm", "").strip())
    if d1 < 0 and d2 < 0:
        raise ValueError("Ambos os sensores sem eco")
    if classe not in CLASSES:
        raise ValueError(f"Classe desconhecida: {classe!r}")
    return d1, d2, float(comp), classe


def listar_portas():
    return [p.device for p in list_ports.comports()]


class LeitorSerial:
    """Leitura nao bloqueante: acumula bytes e devolve apenas linhas completas."""

    def __init__(self):
        self.conexao = None
        self._buffer = b""

    @property
    def aberta(self):
        return self.conexao is not None and self.conexao.is_open

    def abrir(self, porta, baud=115200):
        self.fechar()
        # DTR/RTS desligados antes de abrir: no ESP32-S3 (USB nativa) esses sinais
        # controlam reset e modo de gravacao, e a interface nao deve mexer neles.
        self.conexao = serial.Serial()
        self.conexao.port = porta
        self.conexao.baudrate = baud
        self.conexao.timeout = 0
        self.conexao.dtr = False
        self.conexao.rts = False
        self.conexao.open()  # SerialException em caso de falha
        self._buffer = b""

    def fechar(self):
        if self.conexao is not None:
            try:
                self.conexao.close()
            except serial.SerialException:
                pass
        self.conexao = None
        self._buffer = b""

    def ler_linhas(self):
        """Pode levantar serial.SerialException (ex.: cabo desconectado)."""
        if not self.aberta:
            return []
        n = self.conexao.in_waiting
        if n:
            self._buffer += self.conexao.read(n)
        *linhas, self._buffer = self._buffer.split(b"\n")
        return [l.decode("utf-8", errors="replace").strip() for l in linhas if l.strip()]
