const int TRIG1 = 4, ECHO1 = 5;   // HC-SR04 #1
const int TRIG2 = 6, ECHO2 = 7;   // HC-SR04 #2
const int IR_D0 = 15;             // TCRT5000 digital
const int IR_A0 = 8;              // TCRT5000 analógico

float medir(int trig, int echo) {
  digitalWrite(trig, LOW);  delayMicroseconds(2);
  digitalWrite(trig, HIGH); delayMicroseconds(10);
  digitalWrite(trig, LOW);
  unsigned long dur = pulseIn(echo, HIGH, 30000UL);
  if (dur == 0) return -1;
  return dur * 0.0343 / 2.0;
}

void imprimirDist(const char* nome, float d) {
  Serial.print(nome);
  if (d < 0) Serial.print("  ---  ");
  else { Serial.print(d, 1); Serial.print(" cm"); }
}

void setup() {
  Serial.begin(115200);
  pinMode(TRIG1, OUTPUT); pinMode(ECHO1, INPUT);
  pinMode(TRIG2, OUTPUT); pinMode(ECHO2, INPUT);
  pinMode(IR_D0, INPUT);
  digitalWrite(TRIG1, LOW);
  digitalWrite(TRIG2, LOW);
  delay(500);
  Serial.println("HC-SR04 x2 + TCRT5000");
}

void loop() {
  float d1 = medir(TRIG1, ECHO1);
  delay(60);
  float d2 = medir(TRIG2, ECHO2);

  bool detectou = digitalRead(IR_D0) == LOW;  // LOW = refletiu (LED do módulo acende)
  int  ir = analogRead(IR_A0);                // 0 a 4095

  imprimirDist("S1: ", d1);
  Serial.print(" | ");
  imprimirDist("S2: ", d2);
  Serial.print(" | IR: ");
  Serial.print(detectou ? "DETECTOU" : "livre   ");
  Serial.print(" (");
  Serial.print(ir);
  Serial.println(")");

  delay(60);
}