# Sistema embarcado para classificação de objetos por tamanho

Projeto da disciplina de Sistemas Embarcados — ECT/UFRN.

O ESP32 utiliza dois sensores ultrassônicos HC-SR04 lado a lado para ampliar a cobertura. O microcontrolador calcula o comprimento estimado e classifica os objetos. A interface Python apenas apresenta e registra os resultados reais. O TCRT5000 foi retirado da versão final.

## Hardware e firmware

| Sensor | TRIG | ECHO |
|---|---:|---:|
| HC-SR04 1 | GPIO 4 | GPIO 5 |
| HC-SR04 2 | GPIO 6 | GPIO 7 |

A pinagem corresponde ao firmware do grupo e deve ser conferida com o modelo específico de ESP32. Os GPIOs 6 e 7 podem estar reservados à memória flash em modelos clássicos. Utilize terra comum e adequação de nível lógico nos sinais ECHO de 5 V para proteger as entradas de 3,3 V do ESP32.

O firmware `esp_main.cpp` utiliza o framework Arduino para ESP32. Configure a placa correta no ambiente de compilação. Na Arduino IDE, se necessário, utilize o código em um sketch `.ino`.

O comprimento estimado é `max(0, REFERENCIAL - menor_distancia_valida)`. O referencial inicial é 40 cm, ajustável no firmware. A medição pressupõe o objeto apoiado junto ao fundo e alinhado ao eixo de medição.

| Comprimento | Classe |
|---|---|
| Até 1 cm | Sem objeto |
| Acima de 1 até 5 cm | Pequeno |
| Acima de 5 até 10 cm | Medio |
| Acima de 10 cm | Grande |

Os disparos são separados por pelo menos 60 ms. O timeout de eco é 30 ms. Um sensor sem eco é ignorado se o outro fornecer uma leitura; se ambos falharem, a medição é inválida.

## Comunicação serial

115200 baud, 8N1, uma mensagem textual por linha:

```text
S1: 32.0 cm | S2: 40.0 cm | Comprimento: 8.00 cm | Classe: Medio
S1: --- | S2: 32.0 cm | Comprimento: 8.00 cm | Classe: Medio
S1: --- | S2: --- | Medicao invalida
```

Mensagens inválidas não entram no histórico. O Python não recalcula a classe recebida.

## Instalação e execução

Requisitos: Python 3, Tkinter e PySerial. Na pasta da interface:

```bash
python -m pip install -r requirements.txt
python main.py
```

### Modo simulado

Selecione Simulado e escolha Borracha, Caneta, Caderno ou Sem objeto. Clique em Enviar leitura ou habilite Automático (500 ms). Os valores são fictícios e as classes são predefinidas para testar a interface.

### Modo serial

Conecte o ESP32 por USB, feche o Monitor Serial da IDE, selecione Serial, atualize a lista de portas, escolha a porta correta e clique em Conectar. A interface exibe S1, S2, comprimento e classe. Use Desconectar antes de abrir outro monitor serial.

### Histórico

A tabela registra horário, S1, S2, comprimento e classe. Limpar apaga o histórico da sessão. Exportar CSV salva os dados com separador ponto e vírgula e codificação UTF-8 com BOM.

## Arquivos

- `esp_main.cpp`: aquisição e classificação no ESP32.
- `main.py`: inicialização da aplicação.
- `interface.py`: interface gráfica e histórico.
- `comunicacao.py`: comunicação serial e interpretação das mensagens.
- `simulacao.py`: cenários fictícios de teste.
- `requirements.txt`: dependências Python.
- `README.md`: documentação.

A calibração do referencial e dos limiares deve ser conferida na montagem física. A integração final deve ser validada com o ESP32 conectado.
