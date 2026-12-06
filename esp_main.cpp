#include <Arduino.h>

const int TRIG1 = 4, ECHO1 = 5;
const int TRIG2 = 6, ECHO2 = 7;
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
    if (dur == 0) return -1;
    return dur * 0.0343 / 2.0;
}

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

void setup() {
    Serial.begin(115200);
    pinMode(TRIG1, OUTPUT);
    pinMode(ECHO1, INPUT);
    pinMode(TRIG2, OUTPUT);
    pinMode(ECHO2, INPUT);
    digitalWrite(TRIG1, LOW);
    digitalWrite(TRIG2, LOW);
    delay(500);
    Serial.println("Sistema de classificacao - HC-SR04 x2");
}

void loop() {
    float d1 = medir(TRIG1, ECHO1);
    delay(60);
    float d2 = medir(TRIG2, ECHO2);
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
