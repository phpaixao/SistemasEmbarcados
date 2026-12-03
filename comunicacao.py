"""Serial e interpretacao das linhas enviadas pelo Arduino."""
import re
import serial
from serial.tools import list_ports

CLASSES = {"Pequeno", "Medio", "Grande", "Sem objeto"}

# Formato atual do firmware:
# "Distancia: 35.00 cm | Comprimento: 5.00 cm | Classe: Pequeno | IR: 245"
_RE_ROTULOS = re.compile(
    r"S1:\s*(---|[\d.]+\s*cm)\s*\|\s*"
    r"S2:\s*(---|[\d.]+\s*cm)\s*\|\s*"
    r"IR:\s*(DETECTOU|livre)\s*\((\d+)\)\s*\|\s*"
    r"Comprimento:\s*([\d.]+)\s*cm\s*\|\s*"
    r"Classe:\s*(.+?)\s*$"
)


def interpretar(linha):
    linha = linha.strip()
    if linha.endswith("Medicao invalida"):
        return None
    m = _RE_ROTULOS.fullmatch(linha)
    if not m:
        raise ValueError(f"Linha invalida: {linha!r}")
    
    d1, d2, estado_ir, ir, comp, classe = m.groups()
    d1 = -1.0 if d1 == "---" else float(d1.replace("cm", "").strip())
    d2 = -1.0 if d2 == "---" else float(d2.replace("cm", "").strip())
    comp = float(comp)
    ir = int(ir)

    if classe not in CLASSES:
        raise ValueError(f"Classe desconhecida: {classe!r}")
    if not 0 <= ir <= 4095:
        raise ValueError(f"ADC fora da faixa (0-4095): {ir}")
    return d1, d2, comp, classe, ir, estado_ir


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
        self.conexao = serial.Serial(porta, baud, timeout=0)  # SerialException em caso de falha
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
