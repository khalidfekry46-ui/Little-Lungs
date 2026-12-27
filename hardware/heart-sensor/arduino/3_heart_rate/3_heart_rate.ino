/*
  LITTLE LUNGS - STEP 3: the library's own heart rate and SpO2, once a second, as CSV

  Line format:   t_ms,bpm,spo2      and "beat,<t_ms>" at every detected beat.
  Use this beside a finger pulse oximeter to check accuracy (write the oximeter's number
  down every 10 s, or film both screens).
*/
#include <Wire.h>
#include "MAX30100_PulseOximeter.h"

PulseOximeter pox;
uint32_t last = 0;

void onBeat() {
  Serial.print(F("beat,")); Serial.println(millis());
}

void setup() {
  Serial.begin(115200);
  Serial.println(F("# starting MAX30100..."));
  if (!pox.begin()) {
    Serial.println(F("# FAILED: sensor not found. Run 1_i2c_scan first."));
    while (1) {}
  }
  Wire.setWireTimeout(3000, true);   // after begin(): never freeze if a wire comes loose
  pox.setIRLedCurrent(MAX30100_LED_CURR_7_6MA);
  pox.setOnBeatDetectedCallback(onBeat);
  Serial.println(F("t_ms,bpm,spo2"));
}

void loop() {
  pox.update();                      // must run very often: no delay() anywhere in loop
  if (millis() - last >= 1000) {
    last = millis();
    Serial.print(last); Serial.print(',');
    Serial.print(pox.getHeartRate(), 1); Serial.print(',');
    Serial.println(pox.getSpO2());
  }
}
