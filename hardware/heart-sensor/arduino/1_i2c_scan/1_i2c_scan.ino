/*
  LITTLE LUNGS - STEP 1: is the MAX30100 talking to the Arduino at all?

  Wiring (Arduino UNO):  VIN -> 5V   GND -> GND   SDA -> A4   SCL -> A5   (INT not needed)
  Serial Monitor: 115200 baud.

  Prints every I2C address that answers, once a second.
  Good result:  "found 0x57"  (0x57 is the MAX30100)
  "bus stuck" or nothing found: see the notes printed at the bottom.
*/
#include <Wire.h>

void setup() {
  Serial.begin(115200);
  Wire.begin();
  Wire.setWireTimeout(3000, true);   // give up after 3 ms instead of freezing forever
  Serial.println(F("I2C scanner started"));
}

void loop() {
  int found = 0;
  bool stuck = false;
  for (byte a = 1; a < 127; a++) {
    Wire.clearWireTimeoutFlag();
    Wire.beginTransmission(a);
    byte err = Wire.endTransmission();
    if (Wire.getWireTimeoutFlag()) { stuck = true; break; }
    if (err == 0) {
      Serial.print(F("found 0x")); Serial.println(a, HEX);
      found++;
    }
  }
  if (stuck) {
    Serial.println(F("bus stuck: SDA or SCL is held low or never goes high."));
    Serial.println(F("  -> check SDA on A4 and SCL on A5, and the pull-up fix (4.7k from SDA to 3.3V and SCL to 3.3V)."));
  } else if (!found) {
    Serial.println(F("nothing found: check VIN->5V, GND, SDA->A4, SCL->A5, and the pull-up fix."));
  } else {
    Serial.println(F("--- scan done ---"));
  }
  delay(1000);
}
