const int TRIG1 = 4, ECHO1 = 5;
const int TRIG2 = 6, ECHO2 = 7;
const int IR_D0 = 15;
const int IR_A0 = 8;

// Parametros de classificacao
const float REFERENCIAL = 40.0;
const float LIMIAR_PEQUENO = 5.0;
const float LIMIAR_MEDIO = 10.0;
const float TOLERANCIA = 1.0;

float medir(int trig, int echo) {
    digitalWrite(trig, LOW);
    delayMicroseconds(2);

    digitalWrite(trig, HIGH);
    delayMicroseconds(10);
    digitalWrite(trig, LOW);

    unsigned long dur = pulseIn(echo, HIGH, 30000UL);

    if (dur == 0)
        return -1;

    return dur * 0.0343 / 2.0;
}

// Seleciona a menor distancia valida
float selecionarDistancia(float d1, float d2) {
    if (d1 < 0 && d2 < 0)
        return -1;

    if (d1 < 0)
        return d2;

    if (d2 < 0)
        return d1;

    return min(d1, d2);
}

// Classifica pelo comprimento
const char* classificar(float comprimento) {
    if (comprimento <= TOLERANCIA)
        return "Sem objeto";

    else if (comprimento <= LIMIAR_PEQUENO)
        return "Pequeno";

    else if (comprimento <= LIMIAR_MEDIO)
        return "Medio";

    else
        return "Grande";
}

void imprimirDist(const char* nome, float d) {
    Serial.print(nome);

    if (d < 0)
        Serial.print(" --- ");
    else {
        Serial.print(d, 1);
        Serial.print(" cm");
    }
}

void setup() {
    Serial.begin(115200);

    pinMode(TRIG1, OUTPUT);
    pinMode(ECHO1, INPUT);

    pinMode(TRIG2, OUTPUT);
    pinMode(ECHO2, INPUT);

    pinMode(IR_D0, INPUT);

    digitalWrite(TRIG1, LOW);
    digitalWrite(TRIG2, LOW);

    delay(500);

    Serial.println("HC-SR04 x2 + TCRT5000");
}

void loop() {
    // Aquisicao dos sensores
    float d1 = medir(TRIG1, ECHO1);
    delay(60);

    float d2 = medir(TRIG2, ECHO2);

    bool detectou = digitalRead(IR_D0) == LOW;
    int ir = analogRead(IR_A0);

    // Selecao da distancia
    float distancia = selecionarDistancia(d1, d2);

    // Exibicao das leituras individuais
    imprimirDist("S1: ", d1);
    Serial.print(" | ");
    imprimirDist("S2: ", d2);

    Serial.print(" | IR: ");
    Serial.print(detectou ? "DETECTOU" : "livre");
    Serial.print(" (");
    Serial.print(ir);
    Serial.print(")");

    // Calculo e classificacao
    if (distancia >= 0) {
        float comprimento = REFERENCIAL - distancia;

        if (comprimento < 0)
            comprimento = 0;

        Serial.print(" | Comprimento: ");
        Serial.print(comprimento, 2);
        Serial.print(" cm");

        Serial.print(" | Classe: ");
        Serial.println(classificar(comprimento));
    }
    else {
        Serial.println(" | Medicao invalida");
    }

    delay(60);
}