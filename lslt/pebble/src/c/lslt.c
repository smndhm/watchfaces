#include <pebble.h>
#include "digits.h"

// Message keys fallback (generated header may be present in build/include)
#ifndef MESSAGE_KEY_BGCOLOR
#define MESSAGE_KEY_BGCOLOR 10000
#endif
#ifndef MESSAGE_KEY_FGCOLOR
#define MESSAGE_KEY_FGCOLOR 10001
#endif
#ifndef MESSAGE_KEY_TOP_INFO
#define MESSAGE_KEY_TOP_INFO 10002
#endif
#ifndef MESSAGE_KEY_BOTTOM_INFO
#define MESSAGE_KEY_BOTTOM_INFO 10003
#endif
#ifndef MESSAGE_KEY_COMP_TOP_TEXT
#define MESSAGE_KEY_COMP_TOP_TEXT 10004
#endif
#ifndef MESSAGE_KEY_COMP_BOTTOM_TEXT
#define MESSAGE_KEY_COMP_BOTTOM_TEXT 10005
#endif
#ifndef MESSAGE_KEY_COMP_TOP_EXPIRES
#define MESSAGE_KEY_COMP_TOP_EXPIRES 10006
#endif
#ifndef MESSAGE_KEY_COMP_BOTTOM_EXPIRES
#define MESSAGE_KEY_COMP_BOTTOM_EXPIRES 10007
#endif
#ifndef MESSAGE_KEY_COMP_HELLO
#define MESSAGE_KEY_COMP_HELLO 10008
#endif
#ifndef MESSAGE_KEY_COMP_SLOTS
#define MESSAGE_KEY_COMP_SLOTS 10009
#endif

#define MIN2(a, b) ((a) < (b) ? (a) : (b))

typedef enum { ALIGN_LEFT = -1, ALIGN_CENTER = 0, ALIGN_RIGHT = 1 } Alignment;

// Glyph data structure
typedef struct {
  const Point (*regular)[POINTS_PER_CONTOUR];
  const Point (*bold)[POINTS_PER_CONTOUR];
  uint8_t num_contours;
} GlyphData;

// Cached glyph structure
typedef struct {
  Point glyph[MAX_CONTOURS][POINTS_PER_CONTOUR];
  uint8_t num_contours;
  int16_t gmin_x, gmin_y, gmax_x, gmax_y;
  bool valid;
} CachedGlyph;

// Global state
static Window *s_window;
static Layer *s_custom_layer;
static struct tm s_last_time;
static int16_t s_screen_width, s_screen_height;
static int16_t s_square_size, s_stroke_width, s_digit_size;
static int16_t s_cached_glyph_target_height = -1;
static GRect s_digit_rects[4];

// Glyph caches
static CachedGlyph s_hour_glyphs[2], s_min_glyphs[2];
static int8_t s_last_hour_digits[2] = {-1, -1};
static int8_t s_last_min_digits[2] = {-1, -1};
static int32_t s_last_hour_interp = -1, s_last_min_interp = -1;

// Theme colors (can be overridden via AppMessage keys BGCOLOR / FGCOLOR)
static GColor s_bg_color;
static GColor s_fg_color;
// Track whether each color was initialized from user/settings
static bool s_bg_initialized = false;
static bool s_fg_initialized = false;
// Persistence keys for stored colors and infos
#define PERSIST_KEY_BGCOLOR 1
#define PERSIST_KEY_FGCOLOR 2
#define PERSIST_KEY_TOP_INFO 3
#define PERSIST_KEY_BOTTOM_INFO 4

// The infos above and below the time, chosen in the settings: nothing by
// default, which draws the watch face as without them.
typedef enum {
  INFO_NONE = 0, INFO_DATE = 1, INFO_STEPS = 2, INFO_BATTERY = 3,
  // A Pebble complication: the text of a reading the user picked in the Pebble
  // app (Settings, Plugins, Complications), which the phone's JS sends
  INFO_COMPLICATION = 4,
  INFO_COUNT
} InfoKind;
enum { INFO_TOP = 0, INFO_BOTTOM = 1 };
static InfoKind s_infos[2] = {INFO_NONE, INFO_NONE};
// Their texts, made again only when what they show changes
static char s_info_texts[2][32];
// The complications' texts from the phone, until they expire (0: never), and a
// count that changes with each, to tell their text is new
static char s_comp_texts[2][32];
static time_t s_comp_expires[2];
static int s_comp_versions[2];
static int s_info_values[2] = {-1, -1};
// Where they go: the free space above and below the digits, when there is
// room for them (not in Timeline Quick View); and the font they are in.
static bool s_infos_shown = false;
static int16_t s_full_height;
static GRect s_info_rects[2];
static GFont s_info_font;
static int16_t s_info_font_offset;
// The steps' label, in the watch's language
static bool s_french = false;

static bool infos_chosen(void);
static void recalculate_layout(void);

// Glyph lookup table (in ROM)
static const GlyphData GLYPH_TABLE[10] = {
  {zero_regular, zero_bold, ZERO_NUM_CONTOURS},
  {one_regular, one_bold, ONE_NUM_CONTOURS},
  {two_regular, two_bold, TWO_NUM_CONTOURS},
  {three_regular, three_bold, THREE_NUM_CONTOURS},
  {four_regular, four_bold, FOUR_NUM_CONTOURS},
  {five_regular, five_bold, FIVE_NUM_CONTOURS},
  {six_regular, six_bold, SIX_NUM_CONTOURS},
  {seven_regular, seven_bold, SEVEN_NUM_CONTOURS},
  {eight_regular, eight_bold, EIGHT_NUM_CONTOURS},
  {nine_regular, nine_bold, NINE_NUM_CONTOURS}
};

// Helper functions
static inline int32_t compute_interpolation_fp(int value, int max_value) {
  if (value <= 0) return 0;
  if (value >= max_value) return FP_ONE;
  return ((int32_t)value << FP_SHIFT) / max_value;
}

static inline int8_t validate_digit(int digit) {
  return (digit >= 0 && digit <= 9) ? digit : 0;
}

// Pre-calculate glyph and cache it
static void precalculate_glyph(CachedGlyph *cached, const GlyphData *glyph_data,
                               int32_t interp_fp, int16_t glyph_height)
{
  interpolate_glyph(glyph_data->regular, glyph_data->bold, cached->glyph,
                    glyph_data->num_contours, interp_fp, glyph_height, true,
                    &cached->gmin_x, &cached->gmin_y, &cached->gmax_x, &cached->gmax_y);
  cached->num_contours = glyph_data->num_contours;
  cached->valid = true;
}

// Draw cached glyph with minimal copying
static void draw_cached_digit(GContext *ctx, const CachedGlyph *cached, 
                               GRect rect, Alignment alignment)
{
  if (!cached->valid) return;

  int16_t gw = cached->gmax_x - cached->gmin_x + 1;
  int16_t gh = cached->gmax_y - cached->gmin_y + 1;
  
  // Calculate position
  int16_t rect_cx = rect.origin.x + rect.size.w / 2;
  int16_t rect_cy = rect.origin.y + rect.size.h / 2;
  int16_t target_x = rect_cx - (gw / 2);
  
  if (alignment == ALIGN_LEFT) target_x = rect.origin.x;
  else if (alignment == ALIGN_RIGHT) target_x = rect.origin.x + rect.size.w - gw;
  
  int16_t target_y = rect_cy - (gh / 2);
  int16_t tx = target_x - cached->gmin_x;
  int16_t ty = target_y - cached->gmin_y;
  
  // Draw directly with translation - no buffer copy
  for (int c = 0; c < cached->num_contours; c++) {
    int16_t min_x = cached->glyph[c][0].x + tx;
    int16_t max_x = min_x;
    int16_t min_y = cached->glyph[c][0].y + ty;
    int16_t max_y = min_y;
    
    for (int p = 1; p < POINTS_PER_CONTOUR; p++) {
      int16_t px = cached->glyph[c][p].x + tx;
      int16_t py = cached->glyph[c][p].y + ty;
      if (px < min_x) min_x = px;
      if (px > max_x) max_x = px;
      if (py < min_y) min_y = py;
      if (py > max_y) max_y = py;
    }
    
    graphics_fill_rect(ctx, GRect(min_x, min_y, max_x - min_x + 1, max_y - min_y + 1), 
                       0, GCornerNone);
  }
}

// The value an info shows, to tell when its text needs to be made again:
// the day of the year, the steps, or the battery's percent; -1 when there is
// nothing to show.
static int info_value(InfoKind kind) {
  switch (kind) {
    case INFO_DATE:
      return s_last_time.tm_yday + 1000 * s_last_time.tm_year;
    case INFO_STEPS: {
      #if defined(PBL_HEALTH)
      #ifdef LSLT_DEMO_STEPS
      return LSLT_DEMO_STEPS;
      #endif
      time_t start = time_start_of_today();
      time_t end = time(NULL);
      HealthServiceAccessibilityMask mask =
        health_service_metric_accessible(HealthMetricStepCount, start, end);
      if (!(mask & HealthServiceAccessibilityMaskAvailable)) return -1;
      return (int)health_service_sum_today(HealthMetricStepCount);
      #else
      return -1;
      #endif
    }
    case INFO_BATTERY:
      return battery_state_service_peek().charge_percent;
    case INFO_COMPLICATION:
      // Its slot is the info's; nothing once it has expired, the phone gone or not
      return -1;
    default:
      return -1;
  }
}

// A number with its thousands grouped, as the watch's language writes them:
// a space in French, a comma in English. Pebble's printf and localeconv()
// group no digits, whatever the language.
static void format_grouped(char *text, size_t size, int value) {
  char digits[12];
  snprintf(digits, sizeof(digits), "%d", value);
  const char separator = s_french ? ' ' : ',';
  int length = (int)strlen(digits);
  size_t out = 0;
  for (int i = 0; i < length && out + 1 < size; i++) {
    if (i > 0 && (length - i) % 3 == 0 && digits[0] != '-' && out + 2 < size) {
      text[out++] = separator;
    }
    text[out++] = digits[i];
  }
  text[out] = '\0';
}

static int complication_value(int slot) {
  if (s_comp_texts[slot][0] == '\0') return -1;
  if (s_comp_expires[slot] != 0 && time(NULL) >= s_comp_expires[slot]) return -1;
  return s_comp_versions[slot];
}

static void refresh_info(int slot) {
  InfoKind kind = s_infos[slot];
  int value = kind == INFO_COMPLICATION ? complication_value(slot) : info_value(kind);
  if (value == s_info_values[slot]) return;
  s_info_values[slot] = value;
  char *text = s_info_texts[slot];
  size_t size = sizeof(s_info_texts[slot]);
  if (value < 0) {
    text[0] = '\0';
  } else if (kind == INFO_DATE) {
    // The day, in the watch's language, and its number without a zero
    char day[12];
    strftime(day, sizeof(day), "%a", &s_last_time);
    snprintf(text, size, "%s %d", day, s_last_time.tm_mday);
  } else if (kind == INFO_STEPS) {
    char number[16];
    format_grouped(number, sizeof(number), value);
    snprintf(text, size, s_french ? "%s pas" : "%s steps", number);
  } else if (kind == INFO_COMPLICATION) {
    snprintf(text, size, "%s", s_comp_texts[slot]);
  } else if (kind == INFO_BATTERY) {
    // A space before the percent sign in French
    snprintf(text, size, s_french ? "%d %%" : "%d%%", value);
  } else {
    text[0] = '\0';
  }
  if (s_custom_layer) layer_mark_dirty(s_custom_layer);
}

static void refresh_infos(void) {
  refresh_info(INFO_TOP);
  refresh_info(INFO_BOTTOM);
}

static void draw_infos(GContext *ctx) {
  if (!s_infos_shown) return;
  graphics_context_set_text_color(ctx, s_fg_color);
  for (int slot = 0; slot < 2; slot++) {
    if (s_info_texts[slot][0] == '\0') continue;
    graphics_draw_text(ctx, s_info_texts[slot], s_info_font, s_info_rects[slot],
                       GTextOverflowModeTrailingEllipsis, GTextAlignmentCenter, NULL);
  }
}

// Main update function
static void custom_layer_update_proc(Layer *layer, GContext *ctx)
{
  // Initialize glyph height on first run
  if (s_cached_glyph_target_height < 0) {
    s_cached_glyph_target_height = (s_screen_width - DIGIT_EDGE_PADDING_H) / 2;
    if (s_cached_glyph_target_height <= 0) s_cached_glyph_target_height = BASE_GLYPH_SIZE;
  }

  // Extract digits, respecting user 12/24h preference
  int display_hour = s_last_time.tm_hour;
  if (!clock_is_24h_style()) {
    // Convert 0 -> 12 for 12-hour style
    display_hour = display_hour % 12;
    if (display_hour == 0) display_hour = 12;
  }
  // Extract hour digits from display_hour (1..12 or 0..23)
  int8_t hour_digits[2] = {
    validate_digit(display_hour / 10),
    validate_digit(display_hour % 10)
  };
  int8_t min_digits[2] = {
    validate_digit(s_last_time.tm_min / 10),
    validate_digit(s_last_time.tm_min % 10)
  };

  // Compute interpolations (fixed-point)
  int32_t hour_interp = compute_interpolation_fp(s_last_time.tm_min, 59);
  int32_t min_interp = compute_interpolation_fp(s_last_time.tm_sec, 59);

  // Update hour cache if needed (only ~1x per minute)
  if (hour_digits[0] != s_last_hour_digits[0] || 
      hour_digits[1] != s_last_hour_digits[1] ||
      hour_interp != s_last_hour_interp) {
    for (int i = 0; i < 2; i++) {
      precalculate_glyph(&s_hour_glyphs[i], &GLYPH_TABLE[hour_digits[i]], 
                         hour_interp, s_cached_glyph_target_height);
    }
    s_last_hour_digits[0] = hour_digits[0];
    s_last_hour_digits[1] = hour_digits[1];
    s_last_hour_interp = hour_interp;
  }

  // Update minute cache if needed (60x per minute)
  if (min_digits[0] != s_last_min_digits[0] || 
      min_digits[1] != s_last_min_digits[1] ||
      min_interp != s_last_min_interp) {
    for (int i = 0; i < 2; i++) {
      precalculate_glyph(&s_min_glyphs[i], &GLYPH_TABLE[min_digits[i]], 
                         min_interp, s_cached_glyph_target_height);
    }
    s_last_min_digits[0] = min_digits[0];
    s_last_min_digits[1] = min_digits[1];
    s_last_min_interp = min_interp;
  }

  // Draw (always required) - set color once
  graphics_context_set_fill_color(ctx, s_fg_color);
  
  // Draw all digits with their alignments
  draw_cached_digit(ctx, &s_hour_glyphs[0], s_digit_rects[0], ALIGN_RIGHT);
  draw_cached_digit(ctx, &s_hour_glyphs[1], s_digit_rects[1], ALIGN_LEFT);
  draw_cached_digit(ctx, &s_min_glyphs[0], s_digit_rects[2], ALIGN_RIGHT);
  draw_cached_digit(ctx, &s_min_glyphs[1], s_digit_rects[3], ALIGN_LEFT);

  draw_infos(ctx);
}

static void subscribe_info_services(void);

// Tells the phone's JS which slots show a complication: bit 0 above the time,
// bit 1 below
static void send_complication_slots(void) {
  int mask = (s_infos[INFO_TOP] == INFO_COMPLICATION ? 1 : 0) |
             (s_infos[INFO_BOTTOM] == INFO_COMPLICATION ? 2 : 0);
  DictionaryIterator *out;
  if (app_message_outbox_begin(&out) != APP_MSG_OK) return;
  dict_write_uint8(out, MESSAGE_KEY_COMP_SLOTS, (uint8_t)mask);
  app_message_outbox_send();
}

// A complication's text from the phone, kept until it expires
static void set_complication_text(int slot, const char *text) {
  // Cut short on a whole UTF-8 character
  size_t size = sizeof(s_comp_texts[slot]);
  size_t length = strlen(text);
  if (length >= size) {
    length = size - 1;
    while (length > 0 && ((unsigned char)text[length] & 0xC0) == 0x80) length--;
  }
  memcpy(s_comp_texts[slot], text, length);
  s_comp_texts[slot][length] = '\0';
  s_comp_versions[slot]++;
}

// An info chosen in the settings: kept, and the layout made again for it
static void set_info(int slot, int value) {
  InfoKind kind = (value > INFO_NONE && value < INFO_COUNT) ? (InfoKind)value : INFO_NONE;
  s_infos[slot] = kind;
  s_info_values[slot] = -2;
  persist_write_int(slot == INFO_TOP ? PERSIST_KEY_TOP_INFO : PERSIST_KEY_BOTTOM_INFO, (int)kind);
  subscribe_info_services();
  recalculate_layout();
  s_last_hour_digits[0] = s_last_hour_digits[1] = -1;
  s_last_min_digits[0] = s_last_min_digits[1] = -1;
  s_last_hour_interp = s_last_min_interp = -1;
  refresh_infos();
  send_complication_slots();
  if (s_custom_layer) layer_mark_dirty(s_custom_layer);
}

// AppMessage inbox received handler - update colors
static void inbox_received_callback(DictionaryIterator *iter, void *context) {
  Tuple *tuple = dict_read_first(iter);
  while (tuple) {
    if (tuple->key == MESSAGE_KEY_BGCOLOR) {
      uint32_t v = (uint32_t)tuple->value->int32;
      s_bg_color = GColorFromHEX(v);
      if (s_window) window_set_background_color(s_window, s_bg_color);
      s_bg_initialized = true;
      persist_write_int(PERSIST_KEY_BGCOLOR, (int)v);
    } else if (tuple->key == MESSAGE_KEY_FGCOLOR) {
      uint32_t v = (uint32_t)tuple->value->int32;
      s_fg_color = GColorFromHEX(v);
      if (s_custom_layer) layer_mark_dirty(s_custom_layer);
      s_fg_initialized = true;
      persist_write_int(PERSIST_KEY_FGCOLOR, (int)v);
    } else if (tuple->key == MESSAGE_KEY_TOP_INFO || tuple->key == MESSAGE_KEY_BOTTOM_INFO) {
      // A number, or the text of one from the settings page
      int v = tuple->type == TUPLE_CSTRING ? atoi(tuple->value->cstring) : (int)tuple->value->int32;
      set_info(tuple->key == MESSAGE_KEY_TOP_INFO ? INFO_TOP : INFO_BOTTOM, v);
    } else if (tuple->key == MESSAGE_KEY_COMP_TOP_TEXT || tuple->key == MESSAGE_KEY_COMP_BOTTOM_TEXT) {
      int slot = tuple->key == MESSAGE_KEY_COMP_TOP_TEXT ? INFO_TOP : INFO_BOTTOM;
      set_complication_text(slot, tuple->type == TUPLE_CSTRING ? tuple->value->cstring : "");
    } else if (tuple->key == MESSAGE_KEY_COMP_TOP_EXPIRES || tuple->key == MESSAGE_KEY_COMP_BOTTOM_EXPIRES) {
      int slot = tuple->key == MESSAGE_KEY_COMP_TOP_EXPIRES ? INFO_TOP : INFO_BOTTOM;
      s_comp_expires[slot] = (time_t)tuple->value->int32;
      s_comp_versions[slot]++;
    } else if (tuple->key == MESSAGE_KEY_COMP_HELLO) {
      // The phone's JS has started: it learns which slots it fills
      send_complication_slots();
    }
    tuple = dict_read_next(iter);
  }
  refresh_infos();
}

static void tick_handler(struct tm *tick_time, TimeUnits units_changed) {
  s_last_time = *tick_time;
  // The date, and the steps once a minute: their texts only change with them
  if (infos_chosen() && (units_changed & MINUTE_UNIT)) refresh_infos();
  layer_mark_dirty(s_custom_layer);
}

static bool info_used(InfoKind kind) {
  return s_infos[INFO_TOP] == kind || s_infos[INFO_BOTTOM] == kind;
}

static void battery_handler(BatteryChargeState state) {
  refresh_infos();
}

#if defined(PBL_HEALTH)
static void health_handler(HealthEventType event, void *context) {
  if (event == HealthEventMovementUpdate || event == HealthEventSignificantUpdate) refresh_infos();
}
static bool s_health_subscribed = false;
#endif
static bool s_battery_subscribed = false;

// The services the chosen infos read, and only those
static void subscribe_info_services(void) {
  bool battery = info_used(INFO_BATTERY);
  if (battery && !s_battery_subscribed) battery_state_service_subscribe(battery_handler);
  if (!battery && s_battery_subscribed) battery_state_service_unsubscribe();
  s_battery_subscribed = battery;
  #if defined(PBL_HEALTH)
  bool health = info_used(INFO_STEPS);
  if (health && !s_health_subscribed) health_service_events_subscribe(health_handler, NULL);
  if (!health && s_health_subscribed) health_service_events_unsubscribe();
  s_health_subscribed = health;
  #endif
}

// Recalculate layout based on current screen dimensions
// The height an info's line takes, with a margin from the digits, on
// rectangular screens: the digits leave it free above and below them. Gothic
// 14 on 144 x 168, Gothic 18 on emery's larger screen.
#define INFO_BAND_RECT 17
#define INFO_BAND_RECT_LARGE 22

static bool infos_chosen(void) {
  return s_infos[INFO_TOP] != INFO_NONE || s_infos[INFO_BOTTOM] != INFO_NONE;
}

#ifdef PBL_ROUND
// The width of a circle of this radius, at this distance from its center,
// less 4 pixels on each side
static int16_t round_chord(int32_t radius, int32_t distance) {
  int32_t square = radius * radius - distance * distance;
  if (square <= 0) return 0;
  int32_t root = 0;
  while ((root + 1) * (root + 1) <= square) root++;
  int32_t width = 2 * root - 8;
  return (int16_t)(width > 0 ? width : 0);
}
#endif

static void recalculate_layout(void) {
  // Calculate base layout dimensions
  const int16_t needed = BASE_GLYPH_SIZE * 2 + BASE_GLYPH_SPACING;
  s_square_size = MIN2(s_screen_width, s_screen_height);
  // Infos only when the whole screen is there: in Timeline Quick View, the
  // time keeps its own layout, without them.
  s_infos_shown = infos_chosen() && s_screen_height == s_full_height;

  #ifndef PBL_ROUND
  // On a rectangular screen, the digits shrink just enough to leave an info's
  // line free above and below them, the time staying centered.
  if (s_infos_shown) {
    int16_t band = s_screen_width >= 200 ? INFO_BAND_RECT_LARGE : INFO_BAND_RECT;
    s_square_size = MIN2(s_square_size, s_screen_height - 2 * band);
    if (s_square_size % 2 != 0) s_square_size--;
  }
  #endif

  #ifdef PBL_ROUND
  // Pre-compute circle constraints for round displays
  int16_t screen_half = s_square_size / 2;
  int16_t R_inner = screen_half - DIGIT_EDGE_PADDING_H;
  if (R_inner < 4) R_inner = 4;

  // R_inner * sqrt(2) ≈ R_inner * 1448 / 1024
  int16_t max_square = (int16_t)((int32_t)R_inner * 1448 / 1024);
  if (max_square < 8) max_square = 8;
  if (max_square % 2 != 0) max_square--;

  s_square_size = MIN2(s_square_size, max_square);
  #endif

  // Calculate stroke width (center divider)
  s_stroke_width = (int16_t)((int32_t)BASE_GLYPH_SPACING * s_square_size / needed);
  if (s_square_size % 2 == 0 && s_stroke_width % 2 != 0) s_stroke_width++;

  // Calculate digit size
  int16_t candidate = (s_square_size - s_stroke_width) / 2;
  if (candidate < 4) candidate = 4;
  if (candidate % 2 != 0) candidate--;

  #ifdef PBL_ROUND
  int16_t half_stroke = s_stroke_width / 2;
  // R_inner / sqrt(2) ≈ R_inner * 724 / 1024
  int16_t max_digit_from_circle = (int16_t)(((int32_t)R_inner * 724 / 1024) - half_stroke) * 2;
  if (max_digit_from_circle < 4) max_digit_from_circle = 4;
  if (max_digit_from_circle % 2 != 0) max_digit_from_circle--;
  
  s_digit_size = MIN2(candidate, max_digit_from_circle);
  #else
  s_digit_size = candidate;
  #endif

  // Calculate digit rectangles positions
  int16_t hs = s_stroke_width / 2;
  int16_t cx = s_screen_width / 2;
  int16_t cy = s_screen_height / 2;
  
  s_digit_rects[0] = GRect(cx - s_digit_size - hs, cy - s_digit_size - hs, s_digit_size, s_digit_size);
  s_digit_rects[1] = GRect(cx + hs, cy - s_digit_size - hs, s_digit_size, s_digit_size);
  s_digit_rects[2] = GRect(cx - s_digit_size - hs, cy + hs, s_digit_size, s_digit_size);
  s_digit_rects[3] = GRect(cx + hs, cy + hs, s_digit_size, s_digit_size);

  // Update cached glyph height
  s_cached_glyph_target_height = s_digit_size;

  // The infos: centered in the free space above and below the digits, in a
  // system font as large as that space allows.
  int16_t free_space = cy - s_digit_size - hs;
  if (free_space >= 40) {
    s_info_font = fonts_get_system_font(FONT_KEY_GOTHIC_24_BOLD);
    s_info_font_offset = 6;
  } else if (free_space >= 21) {
    s_info_font = fonts_get_system_font(FONT_KEY_GOTHIC_18_BOLD);
    s_info_font_offset = 4;
  } else {
    s_info_font = fonts_get_system_font(FONT_KEY_GOTHIC_14_BOLD);
    s_info_font_offset = 3;
  }
  int16_t line = free_space >= 40 ? 24 : free_space >= 21 ? 18 : 14;
  // Centered in the free space, kept 1 pixel clear of the digits
  int16_t top_y = (free_space - 1 - line) / 2 - s_info_font_offset;
  int16_t bottom_y = s_screen_height - free_space + 1 + (free_space - 1 - line) / 2 - s_info_font_offset;
  s_info_rects[INFO_TOP] = GRect(0, top_y, s_screen_width, line + s_info_font_offset * 2);
  s_info_rects[INFO_BOTTOM] = GRect(0, bottom_y, s_screen_width, line + s_info_font_offset * 2);
  #ifdef PBL_ROUND
  // On a round screen, a text only as wide as the circle at the middle of its
  // line, so that a long one ends in an ellipsis rather than past the edge
  int16_t width = round_chord(s_screen_width / 2, s_screen_height / 2 - (top_y + s_info_font_offset + line / 2));
  s_info_rects[INFO_TOP].origin.x = (s_screen_width - width) / 2;
  s_info_rects[INFO_TOP].size.w = width;
  s_info_rects[INFO_BOTTOM].origin.x = (s_screen_width - width) / 2;
  s_info_rects[INFO_BOTTOM].size.w = width;
  #endif
}

static void window_load(Window *window) {
  Layer *root = window_get_root_layer(window);
  // Initialize default colors only if not already set by user
  if (!s_bg_initialized) {
    s_bg_color = GColorBlack;
    s_bg_initialized = true;
  }
  if (!s_fg_initialized) {
    s_fg_color = GColorWhite;
    s_fg_initialized = true;
  }
  window_set_background_color(window, s_bg_color);
  
  // Use layer_get_unobstructed_bounds()
  GRect bounds = layer_get_unobstructed_bounds(root);
  s_screen_width = bounds.size.w;
  s_screen_height = bounds.size.h;

  time_t now = time(NULL);
  struct tm *t = localtime(&now);
  if (t) s_last_time = *t;

  // Calculate initial layout
  s_full_height = layer_get_bounds(root).size.h;
  recalculate_layout();

  // Create layer with full window bounds
  GRect full_bounds = layer_get_bounds(root);
  s_custom_layer = layer_create(full_bounds);
  layer_set_update_proc(s_custom_layer, custom_layer_update_proc);
  layer_add_child(root, s_custom_layer);
  // Force an initial redraw and log current colors/state
  layer_mark_dirty(s_custom_layer);
  
}

// Handler for when unobstructed area changes (Timeline Quick View)
static void unobstructed_change(AnimationProgress progress, void *context) {
  // Get the current unobstructed bounds during animation
  Layer *root = window_get_root_layer(s_window);
  GRect unobstructed = layer_get_unobstructed_bounds(root);
  
  // Only recalculate if size actually changed
  if (unobstructed.size.w != s_screen_width || unobstructed.size.h != s_screen_height) {
    s_screen_width = unobstructed.size.w;
    s_screen_height = unobstructed.size.h;
    
    // Recalculate complete layout (digit sizes, positions, etc.)
    recalculate_layout();
    
    // Invalidate glyph cache to force regeneration at new size
    s_last_hour_digits[0] = s_last_hour_digits[1] = -1;
    s_last_min_digits[0] = s_last_min_digits[1] = -1;
    s_last_hour_interp = s_last_min_interp = -1;
    
    // Mark layer dirty to trigger redraw with new layout
    if (s_custom_layer) {
      layer_mark_dirty(s_custom_layer);
    }
  }
}

static void window_unload(Window *window) {
  layer_destroy(s_custom_layer);
}

static void init(void) {
  // Load persisted colors if available (do this before creating the window so window_load sees them)
  if (persist_exists(PERSIST_KEY_BGCOLOR)) {
    int32_t v = persist_read_int(PERSIST_KEY_BGCOLOR);
    s_bg_color = GColorFromHEX((uint32_t)v);
    s_bg_initialized = true;
  }
  if (persist_exists(PERSIST_KEY_FGCOLOR)) {
    int32_t v = persist_read_int(PERSIST_KEY_FGCOLOR);
    s_fg_color = GColorFromHEX((uint32_t)v);
    s_fg_initialized = true;
  }
  for (int slot = 0; slot < 2; slot++) {
    uint32_t key = slot == INFO_TOP ? PERSIST_KEY_TOP_INFO : PERSIST_KEY_BOTTOM_INFO;
    int v = persist_exists(key) ? persist_read_int(key) : INFO_NONE;
    s_infos[slot] = (v > INFO_NONE && v < INFO_COUNT) ? (InfoKind)v : INFO_NONE;
  }
  // The date in the watch's language
  #ifdef LSLT_DEMO_LOCALE
  // For screenshots only: the emulator's firmware is in English
  setlocale(LC_ALL, LSLT_DEMO_LOCALE);
  s_french = strncmp(LSLT_DEMO_LOCALE, "fr", 2) == 0;
  #else
  setlocale(LC_ALL, "");
  s_french = strncmp(i18n_get_system_locale(), "fr", 2) == 0;
  #endif

  s_window = window_create();
  window_set_window_handlers(s_window, (WindowHandlers){.load = window_load, .unload = window_unload});
  window_stack_push(s_window, true);
  
  // Subscribe to unobstructed area changes (Timeline Quick View support)
  UnobstructedAreaHandlers handlers = {
    .change = unobstructed_change
  };
  unobstructed_area_service_subscribe(handlers, NULL);
  
  tick_timer_service_subscribe(SECOND_UNIT, tick_handler);
  subscribe_info_services();
  refresh_infos();

  // AppMessage setup: register inbox handler and open channel
  app_message_register_inbox_received(inbox_received_callback);
  const uint32_t inbox_size = app_message_inbox_size_maximum();
  const uint32_t outbox_size = app_message_outbox_size_maximum();
  app_message_open(inbox_size, outbox_size);
}

static void deinit(void) {
  unobstructed_area_service_unsubscribe();
  if (s_battery_subscribed) battery_state_service_unsubscribe();
  #if defined(PBL_HEALTH)
  if (s_health_subscribed) health_service_events_unsubscribe();
  #endif
  window_destroy(s_window);
}

int main(void) {
  init();
  app_event_loop();
  deinit();
}