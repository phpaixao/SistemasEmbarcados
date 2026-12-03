# Interface Python - Classificacao de objetos (Arduino Uno + HC-SR04 + TCRT5000)

## Instalar e executar
    python -m pip install -r requirements.txt
    python main.py

Funciona sem Arduino: use o modo **Simulado** (Borracha, Caneta, Caderno, Sem objeto;
"Enviar leitura" ou "Automatico").

## Modo Serial
1. Feche o Monitor Serial da Arduino IDE.
2. Selecione **Serial**, escolha a porta, clique em **Conectar** (9600 baud).
3. Aguarde alguns segundos: o Uno reinicia ao abrir a porta.

## Formatos aceitos (comunicacao.py)
- Firmware atual (texto com rotulos): `Distancia: 35.00 cm | Comprimento: 5.00 cm | Classe: Pequeno | IR: 245`
- CSV proposto: `35.00,5.00,Pequeno,245`
- `Sem eco` -> aviso na tela, sem registro no historico.
Linhas invalidas, classe desconhecida ou ADC fora de 0-1023 sao ignoradas com aviso.

## Arquivos
main.py (inicio) | interface.py (janela) | comunicacao.py (serial/parser) | simulacao.py (dados de teste)

## Exportacao
CSV com separador `;` e UTF-8 com BOM (abre direto no Excel pt-BR). Para `,`, altere `delimiter` em `exportar()`.

## Opcional: firmware em CSV
Substitua o bloco de impressao do `loop()` por:

    Serial.print(distancia, 2); Serial.print(",");
    Serial.print(comprimento, 2); Serial.print(",");
    Serial.print(classificar(comprimento)); Serial.print(",");
    Serial.println(reflexao);
