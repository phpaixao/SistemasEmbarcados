#include <Arduino.h>
#include <Preferences.h>

const int TRIG1 = 4, ECHO1 = 5;
const int TRIG2 = 6, ECHO2 = 7;
const int BOTAO_TARA = 15;              // botao entre GPIO 15 e GND (pull-up interno)
const unsigned long TEMPO_TARA_MS = 1000; // segurar 1 s para calibrar
const int AMOSTRAS_TARA = 9;
const float TARA_MINIMA = 20.0;          // tara abaixo disso indica obstaculo (ex.: mao)
const int JANELA = 5;                    // leituras por sensor no filtro de mediana
const float REFERENCIAL_PADRAO = 40.0;
float REFERENCIAL = REFERENCIAL_PADRAO;  // substituido pelo valor salvo na flash
Preferences prefs;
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
    if (dur == 0) return -1;
    return dur * 0.0343 / 2.0;
}

// Mediana dos n valores (ordena o vetor no lugar).
float mediana(float* v, int n) {
    for (int i = 1; i < n; i++) {
        float x = v[i];
        int j = i - 1;
        while (j >= 0 && v[j] > x) { v[j + 1] = v[j]; j--; }
        v[j + 1] = x;
    }
    return v[n / 2];
}

// Janela deslizante das ultimas leituras de um sensor (-1 = sem eco).
struct Filtro {
    float hist[JANELA];
    int pos = 0;

    Filtro() { for (int i = 0; i < JANELA; i++) hist[i] = -1; }

    // Guarda a leitura e devolve a mediana das leituras validas da janela,
    // ou -1 se menos da metade da janela tiver eco.
    float filtrar(float d) {
        hist[pos] = d;
        pos = (pos + 1) % JANELA;
        float validas[JANELA];
        int n = 0;
        for (int i = 0; i < JANELA; i++)
            if (hist[i] >= 0) validas[n++] = hist[i];
        if (n < JANELA / 2 + 1) return -1;
        return mediana(validas, n);
    }
};

Filtro filtro1, filtro2;

float selecionarDistancia(float d1, float d2) {
    if (d1 < 0) return d2;
    if (d2 < 0) return d1;
    return min(d1, d2);
}

const char* classificar(float comprimento) {
    if (comprimento <= TOLERANCIA) return "Sem objeto";
    if (comprimento <= LIMIAR_PEQUENO) return "Pequeno";
    if (comprimento <= LIMIAR_MEDIO) return "Medio";
    return "Grande";
}

void imprimirDist(const char* nome, float d) {
    Serial.print(nome);
    if (d < 0) Serial.print("---");
    else {
        Serial.print(d, 1);
        Serial.print(" cm");
    }
}

// Mede o fundo vazio (mediana de varias leituras) e salva como novo referencial.
void calibrar() {
    float amostras[AMOSTRAS_TARA];
    int n = 0;
    for (int i = 0; i < AMOSTRAS_TARA; i++) {
        float d1 = medir(TRIG1, ECHO1);
        delay(60);
        float d2 = medir(TRIG2, ECHO2);
        delay(60);
        float d = selecionarDistancia(d1, d2);
        if (d >= 0) amostras[n++] = d;
    }
    if (n < AMOSTRAS_TARA / 2 + 1) {
        Serial.println("Tara falhou: sensores sem eco");
        return;
    }
    float ref = mediana(amostras, n);
    if (ref < TARA_MINIMA) {
        Serial.print("Tara falhou: referencial muito curto (");
        Serial.print(ref, 1);
        Serial.println(" cm), libere a frente dos sensores");
        return;
    }
    REFERENCIAL = ref;
    prefs.putFloat("ref", REFERENCIAL);
    Serial.print("Tara: referencial = ");
    Serial.print(REFERENCIAL, 1);
    Serial.println(" cm");
}

// Dispara a calibracao quando o botao fica pressionado por TEMPO_TARA_MS.
void verificarBotao() {
    static unsigned long inicio = 0;
    static bool disparado = false;
    if (digitalRead(BOTAO_TARA) == LOW) {
        if (inicio == 0) {
            inicio = millis();
            Serial.println("Tara: botao pressionado, segure...");
        }
        if (!disparado && millis() - inicio >= TEMPO_TARA_MS) {
            disparado = true;
            calibrar();
        }
    } else {
        inicio = 0;
        disparado = false;
    }
}

void setup() {
    Serial.begin(115200);
    pinMode(BOTAO_TARA, INPUT_PULLUP);
    prefs.begin("classif", false);
    REFERENCIAL = prefs.getFloat("ref", REFERENCIAL_PADRAO);
    if (REFERENCIAL < TARA_MINIMA) REFERENCIAL = REFERENCIAL_PADRAO;
    pinMode(TRIG1, OUTPUT);
    pinMode(ECHO1, INPUT);
    pinMode(TRIG2, OUTPUT);
    pinMode(ECHO2, INPUT);
    digitalWrite(TRIG1, LOW);
    digitalWrite(TRIG2, LOW);
    delay(500);
    Serial.println("Sistema de classificacao - HC-SR04 x2");
    Serial.print("Tara: referencial = ");
    Serial.print(REFERENCIAL, 1);
    Serial.println(" cm");
}

void loop() {
    verificarBotao();
    float d1 = filtro1.filtrar(medir(TRIG1, ECHO1));
    delay(60);
    float d2 = filtro2.filtrar(medir(TRIG2, ECHO2));
    float distancia = selecionarDistancia(d1, d2);
    imprimirDist("S1: ", d1);
    Serial.print(" | ");
    imprimirDist("S2: ", d2);
    if (distancia >= 0) {
        float comprimento = REFERENCIAL - distancia;
        if (comprimento < 0) comprimento = 0;
        Serial.print(" | Comprimento: ");
        Serial.print(comprimento, 2);
        Serial.print(" cm | Classe: ");
        Serial.println(classificar(comprimento));
    } else {
        Serial.println(" | Medicao invalida");
    }
    delay(60);
}
