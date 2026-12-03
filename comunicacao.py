"""Serial e interpretacao das linhas enviadas pelo Arduino."""
import re
import serial
from serial.tools import list_ports

CLASSES = {"Pequeno", "Medio", "Grande", "Sem objeto"}

# Formato atual do firmware:
# "Distancia: 35.00 cm | Comprimento: 5.00 cm | Classe: Pequeno | IR: 245"
_RE_ROTULOS = re.compile(
    r"Distancia:\s*(-?[\d.]+)\s*cm\s*\|\s*Comprimento:\s*(-?[\d.]+)\s*cm\s*\|"
    r"\s*Classe:\s*(.+?)\s*\|\s*IR:\s*(\d+)\s*$"
)


def interpretar(linha):
    """Retorna (dist, comp, classe, adc) ou None para 'Sem eco'.
    Aceita CSV ('35.00,5.00,Pequeno,245') e o texto com rotulos do firmware atual.
    Levanta ValueError se a linha for invalida."""
    linha = linha.strip()
    if linha == "Sem eco":
        return None
    m = _RE_ROTULOS.match(linha)
    if m:
        d, l, classe, ir = m.groups()
    else:
        partes = linha.split(",")
        if len(partes) != 4:
            raise ValueError(f"Linha invalida: {linha!r}")
        d, l, classe, ir = (p.strip() for p in partes)
    d, l, ir = float(d), float(l), int(ir)
    if classe not in CLASSES:
        raise ValueError(f"Classe desconhecida: {classe!r}")
    if not 0 <= ir <= 1023:
        raise ValueError(f"ADC fora da faixa (0-1023): {ir}")
    return d, l, classe, ir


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

    def abrir(self, porta, baud=9600):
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
