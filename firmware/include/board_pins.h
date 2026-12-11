#pragma once
// The only place pins are defined. Mapping from docs/08 §3a (Skema Satu Papan,
// ESP32-WROOM-32 DevKitC clone). Respect the forbidden pins in 08 §3c; if this
// mapping changes, propose the update to 08 §3a through Bryant.
// A future `heltec_v3` env gets its own block here, selected by a build flag.
#include <stdint.h>

namespace pins {

constexpr uint8_t kIr = 27;       // E18-D80NK signal, ir1: INPUT_PULLUP, active LOW
constexpr uint8_t kRainBtn = 0;   // on-board IO0 button, btn1: INPUT_PULLUP, active LOW.
                                  // Strapping pin: never an OUTPUT (08 §3b).
constexpr uint8_t kUsTrig = 26;   // JSN-SR04T TRIG, us1: OUTPUT
constexpr uint8_t kUsEcho = 25;   // JSN-SR04T ECHO, us1: INPUT via the 5 V -> 3.3 V
                                  // divider (08 §4c). Never wire it directly.

}  // namespace pins
