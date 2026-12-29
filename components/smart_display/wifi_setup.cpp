// zh-hant fork: Wi-Fi on the glass for a prebuilt firmware without a passport (wifi_setup.h).
//
// The page lies on LVGL's top layer, over the starting screen, while the screen has no network it can join: at the
// first start, and again when the network it kept refuses it for a while (a changed password, another router). It lists
// what the radio hears (ESPHome's own scan, kept whole for this listener), a tap on a network opens the screen's
// keyboard (keyboard_lvgl.h) for its password, and the check saves it as ESPHome's captive portal does
// (save_wifi_sta) and starts the screen again: a clean start joins it the way every later start will.
#define SD_GLOBALS_ELSEWHERE  // the globals of the headers are main.cpp's (sd_global.h)
#include "esphome/core/defines.h"
#ifdef USE_PASSPORT
#include "wifi_setup.h"

#include "esphome/components/wifi/wifi_component.h"
#include "esphome/core/application.h"
#include "esphome/core/hal.h"
#include "esphome/core/helpers.h"
#include "esphome/core/log.h"

#include "runtime_tiles.h"
#include "calendar_paint.h"
#include "keyboard_lvgl.h"

namespace wifi_setup {
namespace {
constexpr const char *TAG = "wifi_setup";
namespace rt = runtime_tiles;
namespace cc = calendar_card;
using screen_text::fill;
using screen_text::tr;
namespace txt = screen_text::txt;

// How long a kept network may fail before the page comes back, and how often the radio looks again while it shows.
constexpr uint32_t GIVE_UP_MS = 45000;
constexpr uint32_t SCAN_EVERY_MS = 12000;

bool glass = false;

struct Heard : esphome::wifi::WiFiScanResultsListener {
  std::vector<Network> networks;
  uint32_t at = 0;
  void on_wifi_scan_results(const esphome::wifi::wifi_scan_vector_t<esphome::wifi::WiFiScanResult> &results) override {
    std::vector<Network> found;
    for (const auto &r : results) {
      if (r.get_is_hidden()) continue;
      found.push_back({std::string(r.get_ssid().c_str()), r.get_rssi(), r.get_with_auth()});
    }
    networks = rows(found);
    at = esphome::millis();
  }
};
Heard heard;

struct Page {
  lv_obj_t *root = nullptr, *title = nullptr, *note = nullptr, *list = nullptr, *again = nullptr, *back = nullptr;
  keyboard::lvgl::Sheet keys;
  keyboard::Entry entry;
  keyboard::Spec spec;
  std::string chosen;
  uint32_t shown_at = 0, scanned = 0, drawn = 0, joined_at = 0;
  bool typing = false, joining = false;
} page;

calendar_paint::Faces faces() {
  return {rt::label_font,       rt::small_font, rt::control_font,   rt::watch_font,
          rt::watch_value_font, rt::clock_font, rt::mini_icon_font, rt::tile_icon_font()};
}

cc::Measure measure() {
  cc::Measure m;
  const auto f = faces();
  for (int i = 0; i < cc::FACES; ++i) m.line[i] = f[i] ? lv_font_get_line_height(f[i]) : 0;
  m.width = [f](cc::Face face, const std::string &s) { return f[face] ? rt::text_width(s, f[face]) : 1 << 20; };
  m.circle = rt::cell_circle > 0 ? rt::cell_circle : ui::px(54);
  return m;
}

int width() { return lv_display_get_horizontal_resolution(nullptr); }
int height() { return lv_display_get_vertical_resolution(nullptr); }

lv_obj_t *label(lv_obj_t *parent, const lv_font_t *font, theme::Paint paint) {
  auto *l = lv_label_create(parent);
  lv_obj_add_style(l, theme::style(paint), 0);
  if (font) lv_obj_set_style_text_font(l, font, 0);
  lv_label_set_long_mode(l, LV_LABEL_LONG_WRAP);
  return l;
}

lv_obj_t *button(lv_obj_t *parent, const char *text, lv_event_cb_t pressed) {
  auto *b = lv_obj_create(parent);
  lv_obj_remove_style_all(b);
  lv_obj_add_style(b, theme::style(theme::Paint::key), 0);
  lv_obj_add_style(b, theme::style(theme::Paint::key_pressed), LV_STATE_PRESSED);
  lv_obj_set_style_radius(b, ui::px(12), 0);
  lv_obj_set_style_pad_hor(b, ui::px(18), 0);
  lv_obj_set_style_pad_ver(b, ui::px(10), 0);
  lv_obj_set_size(b, LV_SIZE_CONTENT, LV_SIZE_CONTENT);
  lv_obj_add_flag(b, LV_OBJ_FLAG_CLICKABLE);
  lv_obj_remove_flag(b, LV_OBJ_FLAG_SCROLLABLE);
  auto *l = label(b, rt::control_font, theme::Paint::ink);
  lv_label_set_long_mode(l, LV_LABEL_LONG_CLIP);
  lv_label_set_text(l, text);
  lv_obj_center(l);
  lv_obj_add_event_cb(b, pressed, LV_EVENT_CLICKED, nullptr);
  return b;
}

void set_note(const std::string &text) {
  if (page.note) lv_label_set_text(page.note, text.c_str());
}

void scan(uint32_t now) {
  auto *wifi = esphome::wifi::global_wifi_component;
  // A screen with a network tries it and scans by itself (whole scans, for this listener); without one, ask.
  if (wifi && !wifi->has_sta()) wifi->start_scanning();
  page.scanned = now;
}

void show_list();
void open_keys();

void join(const std::string &password) {
  auto *wifi = esphome::wifi::global_wifi_component;
  if (!wifi || page.chosen.empty()) return;
  page.keys.hide();
  page.typing = false;
  page.joining = true;
  ESP_LOGI(TAG, "Joining the network chosen on the glass");
  wifi->save_wifi_sta(page.chosen.c_str(), password.c_str());
  show_list();
  set_note(fill(txt::status_wifi_setup_joining, "name", page.chosen));
  // A clean start joins the new network as every later start will, and the API, mDNS and the boot screen with it
  // (tick() restarts once the note had a moment on the glass).
  page.joined_at = esphome::millis();
}

void row_pressed(lv_event_t *e) {
  if (page.joining) return;
  const auto index = (size_t) (uintptr_t) lv_event_get_user_data(e);
  const auto &list = heard.networks;
  if (index >= list.size()) return;
  page.chosen = list[index].ssid;
  if (!list[index].locked) {
    join("");
    return;
  }
  open_keys();
}

void draw_rows() {
  if (!page.list) return;
  lv_obj_clean(page.list);
  const auto &list = heard.networks;
  // One under the other by hand: the screens' LVGL is built without its flex layout.
  const int tall = (rt::control_font ? lv_font_get_line_height(rt::control_font) : ui::px(24)) + 2 * ui::px(12);
  const int gap = ui::px(8);
  for (size_t i = 0; i < list.size(); ++i) {
    auto *row = lv_obj_create(page.list);
    lv_obj_remove_style_all(row);
    lv_obj_add_style(row, theme::style(theme::Paint::card), 0);
    lv_obj_add_style(row, theme::style(theme::Paint::page_pressed), LV_STATE_PRESSED);
    lv_obj_set_style_radius(row, ui::px(12), 0);
    lv_obj_set_style_pad_hor(row, ui::px(16), 0);
    lv_obj_set_style_pad_ver(row, ui::px(12), 0);
    lv_obj_set_size(row, LV_PCT(100), tall);
    lv_obj_set_pos(row, 0, (int) i * (tall + gap));
    lv_obj_add_flag(row, LV_OBJ_FLAG_CLICKABLE);
    lv_obj_remove_flag(row, LV_OBJ_FLAG_SCROLLABLE);
    lv_obj_add_event_cb(row, row_pressed, LV_EVENT_CLICKED, (void *) (uintptr_t) i);
    auto *name = label(row, rt::control_font, theme::Paint::ink);
    lv_label_set_long_mode(name, LV_LABEL_LONG_DOT);
    lv_obj_set_width(name, LV_PCT(72));
    lv_label_set_text(name, list[i].ssid.c_str());
    lv_obj_align(name, LV_ALIGN_LEFT_MID, 0, 0);
    std::string side = list[i].locked ? std::string() : std::string(tr(txt::status_wifi_setup_open)) + "  ";
    side += std::to_string(list[i].rssi) + " dBm";
    auto *facts = label(row, rt::small_font, theme::Paint::muted);
    lv_label_set_long_mode(facts, LV_LABEL_LONG_CLIP);
    lv_label_set_text(facts, side.c_str());
    lv_obj_align(facts, LV_ALIGN_RIGHT_MID, 0, 0);
  }
  page.drawn = heard.at;
}

void again_pressed(lv_event_t *) {
  if (page.joining) return;
  set_note(tr(txt::status_wifi_setup_scanning));
  scan(esphome::millis());
}

void back_pressed(lv_event_t *) { show_list(); }

void make() {
  const int w = width(), h = height(), pad = ui::px(20);
  page.root = lv_obj_create(lv_layer_top());
  lv_obj_remove_style_all(page.root);
  lv_obj_add_style(page.root, theme::style(theme::Paint::page), 0);
  lv_obj_set_style_bg_opa(page.root, LV_OPA_COVER, 0);
  lv_obj_set_size(page.root, w, h);
  lv_obj_set_pos(page.root, 0, 0);
  lv_obj_add_flag(page.root, LV_OBJ_FLAG_CLICKABLE);
  lv_obj_remove_flag(page.root, LV_OBJ_FLAG_SCROLLABLE);

  page.title = label(page.root, rt::label_font, theme::Paint::ink);
  lv_obj_set_width(page.title, w - 2 * pad);
  lv_obj_set_pos(page.title, pad, pad);
  lv_label_set_text(page.title, tr(txt::status_wifi_setup_title));

  page.note = label(page.root, rt::small_font, theme::Paint::muted);
  lv_obj_set_width(page.note, w - 2 * pad);
  lv_obj_align_to(page.note, page.title, LV_ALIGN_OUT_BOTTOM_LEFT, 0, ui::px(6));

  page.again = button(page.root, tr(txt::status_wifi_setup_rescan), again_pressed);
  lv_obj_align(page.again, LV_ALIGN_BOTTOM_MID, 0, -pad);
  page.back = button(page.root, tr(txt::status_wifi_setup_back), back_pressed);
  lv_obj_align(page.back, LV_ALIGN_TOP_RIGHT, -pad, pad);

  lv_obj_update_layout(page.root);
  const int top = lv_obj_get_y(page.note) + lv_obj_get_height(page.note) + ui::px(48);
  const int bottom = h - lv_obj_get_y(page.again) + ui::px(12);
  page.list = lv_obj_create(page.root);
  lv_obj_remove_style_all(page.list);
  lv_obj_set_pos(page.list, pad, top);
  lv_obj_set_size(page.list, w - 2 * pad, std::max(ui::px(80), h - top - bottom));
  lv_obj_set_scroll_dir(page.list, LV_DIR_VER);
  lv_obj_add_flag(page.list, LV_OBJ_FLAG_SCROLLABLE);
}

void show_list() {
  if (!page.root) make();
  page.keys.hide();
  page.typing = false;
  lv_obj_remove_flag(page.root, LV_OBJ_FLAG_HIDDEN);
  lv_obj_remove_flag(page.list, LV_OBJ_FLAG_HIDDEN);
  lv_obj_remove_flag(page.again, LV_OBJ_FLAG_HIDDEN);
  lv_obj_add_flag(page.back, LV_OBJ_FLAG_HIDDEN);
  lv_label_set_text(page.title, tr(txt::status_wifi_setup_title));
  set_note(heard.networks.empty() ? tr(txt::status_wifi_setup_scanning) : tr(txt::status_wifi_setup_pick));
  draw_rows();
}

void open_keys() {
  page.typing = true;
  lv_obj_add_flag(page.list, LV_OBJ_FLAG_HIDDEN);
  lv_obj_add_flag(page.again, LV_OBJ_FLAG_HIDDEN);
  lv_obj_remove_flag(page.back, LV_OBJ_FLAG_HIDDEN);
  lv_label_set_text(page.title, page.chosen.c_str());
  set_note(fill(txt::status_wifi_setup_password, "name", page.chosen));
  page.spec = keyboard::Spec{};
  page.spec.mask = true;
  page.spec.field = true;
  page.spec.most = 64;
  page.spec.least = 8;
  keyboard::reset(page.entry);
  auto &k = page.keys.on;
  k.allow = nullptr;
  k.changed = nullptr;
  k.suggestion = nullptr;
  k.moved = [] { open_keys(); };
  k.hidden = [] { show_list(); };
  k.send = [](const std::string &typed) { join(typed); };
  lv_obj_update_layout(page.root);
  const int top = lv_obj_get_y(page.note) + lv_obj_get_height(page.note) + ui::px(12);
  page.keys.show(page.root, measure(), faces(), width(), height(), top, page.entry, page.spec);
}

// Whether the screen is stuck without a network: none kept yet, or the kept one gone for GIVE_UP_MS on end (a changed
// password, another router), not a router that restarts for a minute.
uint32_t lost_since = 0;
bool stuck(uint32_t now) {
  auto *wifi = esphome::wifi::global_wifi_component;
  if (!wifi) return false;
  if (!wifi->has_sta()) return true;
  if (wifi->is_connected()) {
    lost_since = 0;
    return false;
  }
  if (lost_since == 0) lost_since = now ? now : 1;
  return now - lost_since > GIVE_UP_MS;
}
}  // namespace

void begin() {
  glass = true;
  if (auto *wifi = esphome::wifi::global_wifi_component) {
    wifi->set_keep_scan_results(true);
    wifi->add_scan_results_listener(&heard);
  }
}

bool on_glass() { return glass; }

void tick(uint32_t now) {
  if (!glass || !rt::label_font) return;
  auto *wifi = esphome::wifi::global_wifi_component;
  if (page.joining) {
    if (now - page.joined_at > 1500) esphome::App.safe_reboot();
    return;
  }
  if (!stuck(now)) {
    if (page.root) {
      lv_obj_delete(page.root);
      page.keys.forget();
      page.root = page.title = page.note = page.list = page.again = page.back = nullptr;
    }
    return;
  }
  if (!page.root) {
    page.shown_at = now;
    show_list();
    if (wifi && wifi->has_sta())
      set_note(fill(txt::status_wifi_setup_failed, "name", std::string(wifi->get_sta().get_ssid().c_str())));
    scan(now);
  }
  if (!page.typing && now - page.scanned > SCAN_EVERY_MS) scan(now);
  if (!page.typing && heard.at != page.drawn) {
    draw_rows();
    if (!wifi || !wifi->has_sta()) set_note(tr(txt::status_wifi_setup_pick));
  }
}

}  // namespace wifi_setup
#endif  // USE_PASSPORT
