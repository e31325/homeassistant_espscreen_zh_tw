    return;
  }
#endif
  // Up from the bottom and down from the top work wherever the person is, over a card, a camera or the settings page,
  // as on a phone (firmware 0.28.0+). A page turns only over the tiles.
  const bool page = gesture == Gesture::previous || gesture == Gesture::next;
  const bool detail_open = detail_root && !lv_obj_has_flag(detail_root, LV_OBJ_FLAG_HIDDEN);
  const char *held = swipe_blocked ? swipe_blocked() : nullptr;
  const char *blocked = !enabled                ? "no runtime tiles"
                      : !swipe_pages            ? "setting off"
                      : captured_slider         ? "a slider is being dragged"
                      : held                    ? held
                      : !page                   ? nullptr
                      : !navigation_ready()     ? "configuration not ready"
                      : camera_visible()        ? "camera open"
                      : detail_open             ? "detail card open"
                      : card_open && card_open() ? "card open"
                      : settings_screen::visible() ? "settings page open"
                      : nullptr;
  if (blocked) { ESP_LOGI("touch", "edge swipe ignored: %s", blocked); return; }
  screen_input::touch_guard.consume();
  for (auto *indev = lv_indev_get_next(nullptr); indev; indev = lv_indev_get_next(indev)) lv_indev_wait_release(indev);
  // Up from the bottom edge closes whatever is open and goes home (firmware 0.2.100+, over everything 0.28.0+), in
  // from a side edge is one page. Either way the edge it came from lights up for a moment, so the gesture is answered
  // before the new page is drawn.
  if (gesture == Gesture::home) {
#ifdef SD_MOD_DOCK
    // Full: up from the bottom opens the dock, over whatever is open, once the pages are there to show.
    if (navigation_ready() && dock::show(true, edge_start_y, sy, edge_pressed_ms)) {
      // No glow: the drawer under the finger is the answer, and a haze fading under it would draw its area anew.
      ESP_LOGI("touch", "edge swipe up: dock");
      return;
    }
#endif
    ESP_LOGI("touch", "edge swipe up: close everything, back home");
    swipe_glow(Edge::bottom);
    if (back_home) back_home();
    return;
  }
  // Down from the top edge opens the settings page (GitHub #133); holding the top bar still does too. Whatever card
  // was open closes first, as it does when the page opens from that hold.
  if (gesture == Gesture::settings) {
    if (settings_screen::visible()) return;
    if (dismiss) dismiss();
    if (settings_screen::may_open && !settings_screen::may_open()) { ESP_LOGI("touch", "edge swipe down: settings page may not open"); return; }
    ESP_LOGI("touch", "edge swipe down: settings page");
    settings_screen::open();
    return;
  }
  step_page(gesture == Gesture::next ? 1 : -1);
}

inline void edge_release() {
#ifdef SD_MOD_DOCK
  dock::lift_release();
#endif
  if (screen_input::edge_swipe.armed() && screen_input::edge_swipe.inward() > 0)
    ESP_LOGI("touch", "edge swipe not fired: %d px travelled, %d px across", screen_input::edge_swipe.inward(), screen_input::edge_swipe.sideways());
  screen_input::edge_swipe.end();
}

inline void pressed(int x, int y, int id, bool calibrating) {
  if (contact) contact(true);
  pressure_finger(true, false);
  screen_input::touch_guard.begin(esphome::millis(), x, y, id);
  int sx = x, sy = y;
  screen_point(sx, sy);
  edge_press(x, y);
  ESP_LOGI("touch", "press x=%d y=%d id=%d test=%d screen=%d,%d", x, y, id, calibrating ? 1 : 0, sx, sy);
}

// One contact of one report. Only the contact that started the touch counts.
inline void moved(int x, int y, int id, int state) {
  if (contact) contact(true);
  touched_at = esphome::millis();
  // Trace every sample of an edge touch: the log then shows how often the panel delivers.
  if (screen_input::edge_swipe.armed()) ESP_LOGI("touch", "swipe id=%d st=%d x=%d y=%d", id, state, x, y);
  // The stray (0, 0) contact (screen_input::GhostTouch) is not where the finger went.
  if (x == 0 && y == 0) return;
  screen_input::touch_guard.update(x, y, id);
  if (id != screen_input::touch_guard.contact()) return;
  // Past a tap's reach it is a drag (a slider, a list, a page swipe): the live tiles give way too.
  pressure_finger(true, screen_input::touch_guard.distance() > ui::touch_min() / 2);
  // Swiping in from an edge ("Swiping between pages"); the tap under the finger is consumed and LVGL waits for the
  // release. LVGL 9.5 sends no PRESSING to the input device, hence the touchscreen trigger.
  edge_move(x, y);
}

inline void released() {
  if (contact) contact(false);
  pressure_finger(false, false);
  touched_at = esphome::millis();
  edge_release();
}
}  // namespace touch_input
// Invalidate contacts and asynchronous views before their old tile records are freed.
inline void cancel_layout_input(bool invalidate_widgets) {
  prepare_cancel();
  screen_input::touch_guard.consume();
  screen_input::edge_swipe.end();
  for (auto *indev = lv_indev_get_next(nullptr); indev; indev = lv_indev_get_next(indev)) lv_indev_wait_release(indev);
  captured_slider = nullptr;
  slider_changed = false;
  active_index = -1;
  if (dismiss) dismiss();
  saver_forget();
  camera_close();
  // Every picture is asked for anew by what the next layout draws; what the store kept for this one goes (forget, below).
  media_card_cover = CoverAsk{};
  tile_pictures_reset();
  history_asked_entity.clear();
  history = History{};
  if (invalidate_widgets) {
    for (auto &w : widgets) { w.index = grid.max_tiles(); w.cached_active = -1; }
    // The next layout's cover cards start at their primary control: an index may be another cover's now.
    cover_swapped.fill(0);
    forget_kept();
    if (layout_changed) layout_changed();
  }
}
}  // namespace runtime_tiles
