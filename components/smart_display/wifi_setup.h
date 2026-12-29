#pragma once
// zh-hant fork: a prebuilt firmware without a passport sets itself up on the glass (wifi_setup.cpp). One fixed .bin
// for every screen: it names itself after its chip (tessera-<last six of the MAC>), lists the networks it hears,
// takes the password on the screen's own keyboard, and keeps the network ESPHome's way (save_wifi_sta). It opens no
// hotspot. The API starts without a key, so Tessera can give it one when a person adds the screen (provisioning,
// ESPHome 2026.11). This header is the part without LVGL or ESPHome: the list of networks as the page shows it.
#include <algorithm>
#include <cstdint>
#include <cstdio>
#include <string>
#include <vector>

namespace wifi_setup {

struct Network {
  std::string ssid;
  int rssi = -127;
  bool locked = true;
};

// One row a network: the strongest of its access points, hidden ones and empty names left out, strongest first.
inline std::vector<Network> rows(const std::vector<Network> &heard, size_t most = 30) {
  std::vector<Network> out;
  for (const auto &n : heard) {
    if (n.ssid.empty()) continue;
    auto same = std::find_if(out.begin(), out.end(), [&](const Network &o) { return o.ssid == n.ssid; });
    if (same == out.end()) out.push_back(n);
    else if (n.rssi > same->rssi) *same = n;
  }
  std::sort(out.begin(), out.end(), [](const Network &a, const Network &b) { return a.rssi > b.rssi; });
  if (out.size() > most) out.resize(most);
  return out;
}

// The screen's own name from its MAC: tessera-a1b2c3, and the friendly one with the same six in capitals.
inline std::string suffix(const uint8_t mac[6], bool upper) {
  char out[7];
  snprintf(out, sizeof(out), upper ? "%02X%02X%02X" : "%02x%02x%02x", mac[3], mac[4], mac[5]);
  return out;
}

#ifdef USE_PASSPORT
// From passport::apply(), before any component starts: this screen has no passport.
void begin();
// Whether the screen runs without a passport (set up on the glass).
bool on_glass();
// Every pass of the main loop: the page, while the screen has no network it can join.
void tick(uint32_t now);
#else
inline bool on_glass() { return false; }
inline void tick(uint32_t) {}
#endif

}  // namespace wifi_setup
