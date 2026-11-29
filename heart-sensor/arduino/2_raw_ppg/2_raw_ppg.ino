/*
  LITTLE LUNGS - STEP 2: raw light signal for graphs (MAX30100, oxullo MAX30100lib 1.2.x)

  Sends one line per sample, 100 samples a second:   t_ms,ir,red
  - Tools > Serial Plotter draws the pulse wave live.
  - logger.py (on the laptop) saves the lines to a CSV file for graphs.
  Close the Serial Monitor/Plotter before running logger.py (only one program can use the port).

  Put a fingertip LIGHTLY on the sensor window and keep still. Pressing hard squeezes the
  blood out of the fingertip and the wave gets smaller.
*/
#include <Wire.h>
#include "MAX30100.h"

MAX30100 sensor;

void setup() {
  Serial.begin(115200);
  Wire.begin();
  Wire.setWireTimeout(3000, true);
  if (!sensor.begin()) {
    Serial.println(F("# MAX30100 not found. Run 1_i2c_scan first."));
    while (1) {}
  }
  sensor.setMode(MAX30100_MODE_SPO2_HR);                 // red + infrared
  sensor.setLedsPulseWidth(MAX30100_SPC_PW_1600US_16BITS); // 16-bit readings
  sensor.setSamplingRate(MAX30100_SAMPRATE_100HZ);        // 100 per second
  sensor.setLedsCurrent(MAX30100_LED_CURR_27_1MA, MAX30100_LED_CURR_27_1MA);
  sensor.setHighresModeEnabled(true);
  sensor.resetFifo();
  Serial.println(F("t_ms,ir,red"));
}

void loop() {
  uint16_t ir, red;
  sensor.update();
  while (sensor.getRawValues(&ir, &red)) {
    Serial.print(millis()); Serial.print(',');
    Serial.print(ir);       Serial.print(',');
    Serial.println(red);
  }
}
