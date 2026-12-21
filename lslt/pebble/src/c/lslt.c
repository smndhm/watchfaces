#include <pebble.h>
#include "digits.h"
#include "presets.h"

// Message key fallback (generated header may be present in build/include)
#ifndef MESSAGE_KEY_PRESET
#define MESSAGE_KEY_PRESET 10000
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

// Theme colors, from the preset chosen in the settings (AppMessage key PRESET)
static GColor s_bg_color;
static GColor s_fg_color;
// Persistence keys: the colors of versions before the presets, then the preset
#define PERSIST_KEY_BGCOLOR 1
#define PERSIST_KEY_FGCOLOR 2
#define PERSIST_KEY_PRESET 3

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
}

// Set the colors of a preset; black and white watches always show the first
static void apply_preset(int32_t preset) {
  if (preset < 0 || preset >= PRESET_COUNT) preset = 0;
  preset = PBL_IF_COLOR_ELSE(preset, 0);
  s_bg_color = GColorFromHEX(PRESET_COLORS[preset][0]);
  s_fg_color = GColorFromHEX(PRESET_COLORS[preset][1]);
  if (s_window) window_set_background_color(s_window, s_bg_color);
  if (s_custom_layer) layer_mark_dirty(s_custom_layer);
}

// AppMessage inbox received handler - update the preset
static void inbox_received_callback(DictionaryIterator *iter, void *context) {
  Tuple *tuple = dict_find(iter, MESSAGE_KEY_PRESET);
  if (!tuple) return;
  int32_t preset = tuple->type == TUPLE_CSTRING ? atoi(tuple->value->cstring)
                                                : tuple->value->int32;
  persist_write_int(PERSIST_KEY_PRESET, preset);
  apply_preset(preset);
}

static void tick_handler(struct tm *tick_time, TimeUnits units_changed) {
  s_last_time = *tick_time;
  layer_mark_dirty(s_custom_layer);
}

// Recalculate layout based on current screen dimensions
static void recalculate_layout(void) {
  // Calculate base layout dimensions
  const int16_t needed = BASE_GLYPH_SIZE * 2 + BASE_GLYPH_SPACING;
  s_square_size = MIN2(s_screen_width, s_screen_height);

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
}

static void window_load(Window *window) {
  Layer *root = window_get_root_layer(window);
  window_set_background_color(window, s_bg_color);
  
  // Use layer_get_unobstructed_bounds()
  GRect bounds = layer_get_unobstructed_bounds(root);
  s_screen_width = bounds.size.w;
  s_screen_height = bounds.size.h;

  time_t now = time(NULL);
  struct tm *t = localtime(&now);
  if (t) s_last_time = *t;

  // Calculate initial layout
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
  // Free colors gave way to presets: forget them, and start from the first preset
  persist_delete(PERSIST_KEY_BGCOLOR);
  persist_delete(PERSIST_KEY_FGCOLOR);
  // Load the persisted preset (before creating the window so window_load sees it)
  apply_preset(persist_exists(PERSIST_KEY_PRESET) ? persist_read_int(PERSIST_KEY_PRESET) : 0);

  s_window = window_create();
  window_set_window_handlers(s_window, (WindowHandlers){.load = window_load, .unload = window_unload});
  window_stack_push(s_window, true);
  
  // Subscribe to unobstructed area changes (Timeline Quick View support)
  UnobstructedAreaHandlers handlers = {
    .change = unobstructed_change
  };
  unobstructed_area_service_subscribe(handlers, NULL);
  
  tick_timer_service_subscribe(SECOND_UNIT, tick_handler);

  // AppMessage setup: register inbox handler and open channel
  app_message_register_inbox_received(inbox_received_callback);
  const uint32_t inbox_size = app_message_inbox_size_maximum();
  const uint32_t outbox_size = app_message_outbox_size_maximum();
  app_message_open(inbox_size, outbox_size);
}

static void deinit(void) {
  unobstructed_area_service_unsubscribe();
  window_destroy(s_window);
}

int main(void) {
  init();
  app_event_loop();
  deinit();
}