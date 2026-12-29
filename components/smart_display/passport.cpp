// A prebuilt firmware takes its passport (passport.h) at its start: the generated setup() has made ESPHome's components
// with the build's placeholders, and apply() puts this screen's own values in their place before any of them starts.
// Its tests: tests/test_passport.cpp and tests/test_passport.py (the block it reads).
#include "passport.h"

#ifdef USE_PASSPORT
#include "passport_apply.h"

#include <esp_flash.h>
#include <esp_random.h>

#include "esphome/core/application.h"
#include "esphome/core/helpers.h"
#include "esphome/core/log.h"
#include "screen_text.h"
#include "wifi_setup.h"

namespace passport {
namespace {
constexpr const char *TAG = "passport";
// zh-hant fork: the language of a screen set up on the glass, which has no passport to say one.
constexpr const char *GLASS_LANGUAGE = "zh-Hant";

#ifdef USE_WIFI_AP
// A screen set up on the glass opens no hotspot (its password would be the same on every screen of this firmware). The
// hotspot is in the build for screens with a passport, and ESPHome has no call that takes it away again, so the flag
// that says there is one is reached here the one way C++ allows for a member it keeps to itself: through the address
// taken in an explicit instantiation, where access is not checked.
template<typename Tag, typename Tag::type Member> struct Reach {
  friend typename Tag::type grab(Tag) { return Member; }
};
struct HasAp {
  using type = bool esphome::wifi::WiFiComponent::*;
  friend type grab(HasAp);
};
template struct Reach<HasAp, &esphome::wifi::WiFiComponent::has_ap_>;
#endif

Passport read() {
  auto *block = new uint8_t[SIZE];
  Passport found;
  if (esp_flash_read(nullptr, block, ADDRESS, SIZE) == ESP_OK) found = parse(block, SIZE);
  memset(block, 0, SIZE);
  delete[] block;
  return found;
}

// What the components point into for as long as the screen runs.
Passport &kept() {
  static Passport passport = read();
  return passport;
}
}  // namespace

const Passport &the() { return kept(); }

bool speaks(const char *code) {
  static const std::string language = [] {
    screen_text::choose(kept().language.c_str());
    return std::string(screen_text::LANGUAGE);
  }();
  return language == code;
}

void apply(esphome::wifi::WiFiComponent *wifi, esphome::api::APIServer *api, esphome::ESPHomeOTAComponent *ota) {
  Passport &own = kept();
  if (!own.valid) {
    // zh-hant fork: no passport is one fixed firmware set up on the glass (wifi_setup.h). The update keys stay ones
    // nobody knows; the API starts without a key (or with the one Tessera gave it before, which ESPHome kept), so
    // Tessera can give it one when a person adds the screen.
    esp_fill_random(own.api_key, sizeof(own.api_key));
    char password[2 * 16 + 1];
    uint8_t random[16];
    esp_fill_random(random, sizeof(random));
    for (size_t i = 0; i < sizeof(random); ++i) snprintf(password + 2 * i, 3, "%02x", random[i]);
    own.ota_password = password;
    ota->set_noise_psk(own.api_key);
    ota->set_auth_password(own.ota_password);
    wifi->clear_sta();
#ifdef USE_WIFI_AP
    wifi->*grab(HasAp{}) = false;
#endif
    uint8_t mac[6];
    esphome::get_mac_address_raw(mac);
    own.name = "tessera-" + wifi_setup::suffix(mac, false);
    own.friendly_name = std::string("\u89f8\u63a7\u87a2\u5e55 ") + wifi_setup::suffix(mac, true);  // 觸控螢幕
    esphome::App.pre_setup(own.name.c_str(), own.name.size(), own.friendly_name.c_str(), own.friendly_name.size());
    screen_text::choose(GLASS_LANGUAGE);
    own.language = GLASS_LANGUAGE;
    wifi_setup::begin();
    ESP_LOGI(TAG, "No passport: this screen is %s, set up on the glass", own.name.c_str());
    return;
  }
  api->set_noise_psk(own.api_key);
  ota->set_noise_psk(own.api_key);
  ota->set_auth_password(own.ota_password);
  // The name a second time: the generated setup() gave the build's. Its other work (this task's watchdog) is done
  // already.
  esphome::App.pre_setup(own.name.c_str(), own.name.size(), own.friendly_name.c_str(), own.friendly_name.size());
  esphome::wifi::WiFiAP network;
  network.set_ssid(own.wifi_ssid);
  network.set_password(own.wifi_password);
  wifi->set_sta(network);
  esphome::wifi::WiFiAP hotspot;
  hotspot.set_ssid(own.hotspot_ssid);
  hotspot.set_password(own.hotspot_password);
  wifi->set_ap(hotspot);
  screen_text::choose(own.language.c_str());
  ESP_LOGI(TAG, "This screen is %s", own.name.c_str());
}

}  // namespace passport
#endif
