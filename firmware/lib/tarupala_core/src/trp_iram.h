#pragma once
// Code called from an ISR must live in IRAM on the ESP32: the ISR can fire
// while NVS writes have the flash cache disabled. On native builds the
// attribute is empty. This header deliberately avoids Arduino.h.
#if defined(ESP_PLATFORM)
#include <esp_attr.h>
#define TRP_IRAM IRAM_ATTR
#else
#define TRP_IRAM
#endif
