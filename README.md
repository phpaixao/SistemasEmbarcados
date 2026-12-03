# Classificador de objetos — ESP32 e interface Python

Projeto da disciplina de Sistemas Embarcados para classificação de objetos por comprimento estimado, com visualização e registro das medições em uma interface gráfica.

## Hardware e funcionamento

- ESP32.
- Dois sensores ultrassônicos HC-SR04 posicionados lado a lado para ampliar a cobertura.
- Sensor infravermelho TCRT5000 (saídas analógica e digital), utilizado apenas para diagnóstico.

O ESP32 seleciona a menor distância válida entre os sensores ultrassônicos e calcula o comprimento estimado: `max(0, REFERENCIAL - distancia)`. Se ambos estiverem sem eco, a medição é inválida. A classificação é feita exclusivamente no ESP32; a interface Python recebe, valida, exibe e registra os resultados.

### Parâmetros iniciais do firmware

| Constante | Valor |
| --- | --- |
| `REFERENCIAL` | 40 cm |
| `TOLERANCIA` | 1 cm |
| `LIMIAR_PEQUENO` | 5 cm |
| `LIMIAR_MEDIO` | 10 cm |

| Comprimento estimado (L) | Classe |
| --- | --- |
| L ≤ 1 cm | Sem objeto |
| 1 < L ≤ 5 cm | Pequeno |
| 5 < L ≤ 10 cm | Medio |
| L > 10 cm | Grande |

Os parâmetros podem ser ajustados no firmware após a calibração física. O infravermelho não interfere na classificação.

## Instalar e executar

Requisitos: Python 3 (testado pelo grupo na versão 3.11.9 para a interface original), Tkinter e PySerial. CSV, datetime e random fazem parte da biblioteca padrão do Python.

Abra a pasta do projeto no VS Code e execute no terminal:

```bash
python -m pip install -r requirements.txt
python main.py
```

Para verificar o Tkinter, execute `python -m tkinter`.

## Modo simulado

Funciona sem conectar o ESP32. Selecione **Simulado**, escolha Borracha, Caneta, Caderno ou Sem objeto e clique em **Enviar leitura** ou habilite **Automatico** (500 ms).

| Objeto | S1 (cm) | S2 (cm) | Comprimento (cm) | Classe |
| --- | ---: | ---: | ---: | --- |
| Borracha | 36 | 40 | 4 | Pequeno |
| Caneta | 32 | 40 | 8 | Medio |
| Caderno | 25 | 26 | 15 | Grande |
| Sem objeto | 40 | 40 | 0 | Sem objeto |

Os valores são fictícios e servem para testar a interface, não representam necessariamente as dimensões reais dos objetos.

## Modo serial

1. Conecte o ESP32 ao computador via USB e carregue o firmware.
2. Feche o Monitor Serial da Arduino IDE ou qualquer programa que esteja utilizando a porta.
3. Execute a interface Python e selecione **Serial**.
4. Atualize a lista de portas, selecione a porta COM correspondente e clique em **Conectar**.
5. Aguarde a recepção das leituras (a placa pode reiniciar ao abrir a porta).

Configuração: **115200 baud**, 8 bits de dados, sem paridade, 1 bit de parada (8N1).

## Protocolo de comunicação (`comunicacao.py`)

O firmware envia mensagens textuais, uma por linha:

```text
S1: 32.0 cm | S2: 40.0 cm | IR: DETECTOU (2400) | Comprimento: 8.00 cm | Classe: Medio
```

- S1 e S2: distâncias em centímetros; `---` indica ausência de eco.
- IR: estado digital (`DETECTOU` ou `livre`) e leitura analógica (0–4095).
- Comprimento: valor calculado pelo ESP32, em centímetros.
- Classe: `Sem objeto`, `Pequeno`, `Medio` ou `Grande`.

Exemplo de medição inválida:

```text
S1:  ---  | S2:  ---  | IR: livre (120) | Medicao invalida
```

Medições inválidas não devem ser registradas no histórico. Linhas fora do protocolo, classes desconhecidas e valores ADC fora da faixa devem ser descartados. O antigo protocolo do Arduino Uno e o CSV serial de quatro campos não são utilizados nesta versão.

## Arquivos

| Arquivo | Responsabilidade |
| --- | --- |
| `main.py` | Inicialização da aplicação |
| `interface.py` | Janela, indicadores, histórico e exportação |
| `comunicacao.py` | Comunicação serial e interpretação das mensagens |
| `simulacao.py` | Dados de teste sem hardware |
| `esp_main.cpp` (ou `.ino`) | Firmware C++ do ESP32 |
| `requirements.txt` | Dependências Python |
| `.gitignore` | Exclusão de caches e arquivos locais do Git |

## Exportação

O histórico pode ser exportado em CSV com separador `;` e codificação UTF-8 com BOM, compatível com Excel pt-BR. Para utilizar `,`, altere `delimiter` em `exportar()`.

Campos: `horario`, `distancia_s1_cm`, `distancia_s2_cm`, `comprimento_cm`, `classe`, `adc`, `estado_ir`.

## Validação e cuidados

A interface original foi testada em modo simulado. A integração da versão adaptada com o ESP32 ainda precisa ser validada com o hardware real. Confira a pinagem e os canais ADC do modelo específico do ESP32. As entradas GPIO operam em 3,3 V: utilize adequação de nível para sinais de 5 V dos sensores, quando necessário.
