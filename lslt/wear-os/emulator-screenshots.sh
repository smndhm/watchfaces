#!/usr/bin/env bash
# Install the watch face on a running Wear OS emulator, make it the current
# watch face and take screenshots: a few seconds apart, as the minute digits
# grow bolder over the minute, then in ambient mode; then edits it, its colors
# and its complications from the system's data sources. With a second APK, also
# take screenshots of that one: the same watch face with other default colors.
# Usage: emulator-screenshots.sh <output directory> <apk> [<colors apk> [<locale>]]
# With a locale, such as fr-FR, the emulator is set to it first: the editor's
# labels and the complications' texts are then in its language.
set -euo pipefail

out=$1
apk=$2
colors_apk=${3:-}
locale=${4:-}
package=io.github.smndhm.lslt

watch_face_services() {
  adb shell dumpsys activity services | grep -iE 'ServiceRecord\{.*(watchface|wff)' || true
}

screen_state() {
  adb shell dumpsys power | grep -iE 'mWakefulness=|mStayOn=' || true
}

shot() {
  local time
  time=$(adb shell date +%H-%M-%S | tr -d '\r')
  adb exec-out screencap -p > "$out/$1-$time.png"
}

set_watch_face() {
  adb install -r "$1"
  for attempt in 1 2 3; do
    adb shell am broadcast -a com.google.android.wearable.app.DEBUG_SURFACE \
      --es operation set-watchface --es watchFaceId "$package"
    sleep 15
    echo "Watch face services after attempt $attempt:"
    watch_face_services
  done
  # The screen keeps showing the previous watch face until it is touched.
  adb shell input tap 227 227
  sleep 5
}

mkdir -p "$out"
adb wait-for-device
until [ "$(adb shell getprop sys.boot_completed | tr -d '\r')" = 1 ]; do sleep 2; done
# The watch shows "Starting…" for a while after boot: a watch face set then is lost.
sleep 60
if [ -n "$locale" ]; then
  # The system's language, as root, then a restart of the system for it
  adb root
  sleep 5
  adb wait-for-device
  adb shell setprop persist.sys.locale "$locale"
  adb shell setprop ctl.restart zygote
  sleep 10
  until [ "$(adb shell getprop sys.boot_completed | tr -d '\r')" = 1 ]; do sleep 2; done
  sleep 60
  echo "Locale: $(adb shell getprop persist.sys.locale | tr -d '\r')"
fi
adb shell svc power stayon true
adb shell input keyevent KEYCODE_WAKEUP

set_watch_face "$apk"
for n in 1 2 3 4; do
  shot "$n"
  sleep 15
done

# Ambient mode: with always-on display, the screen dims instead of turning off.
adb shell settings put global ambient_enabled 1 || true
adb shell settings put secure doze_always_on 1 || true
adb shell svc power stayon false
adb shell input keyevent KEYCODE_SLEEP
for n in 1 2; do
  sleep 10
  echo "Screen state for ambient-$n:"
  screen_state
  shot "ambient-$n"
done
adb shell input keyevent KEYCODE_WAKEUP
adb shell svc power stayon true
sleep 5
adb shell input tap 227 227
sleep 5
shot awake

if [ -n "$colors_apk" ]; then
  # Uninstall first: a reinstall keeps the colors saved for the watch face.
  adb uninstall "$package"
  sleep 10
  set_watch_face "$colors_apk"
  shot colors-1
  sleep 20
  shot colors-2
fi

# The watch face editor, driven with taps as a hand would: a long press on
# the watch face, then the buttons found by their text. Each step takes a
# screenshot and prints what the screen shows, to see where to tap next.
ui() {
  adb shell uiautomator dump /sdcard/ui.xml > /dev/null 2>&1 || true
  adb shell cat /sdcard/ui.xml 2>/dev/null || true
}

editor_step() {
  sleep 3
  shot "editor-$1"
  echo "Screen of editor-$1:"
  ui | python3 -c '
import re, sys
for node in re.findall(r"<node [^>]*>", sys.stdin.read()):
    attrs = dict(re.findall(r"([\w-]+)=\"([^\"]*)\"", node))
    label = attrs.get("text") or attrs.get("content-desc")
    if label or attrs.get("clickable") == "true":
        print("  %r %s clickable=%s %s" % (label, attrs.get("class", ""), attrs.get("clickable"), attrs.get("bounds")))
' || true
}

# Tap the first element whose text or description matches a pattern.
tap_text() {
  local bounds
  bounds=$(ui | python3 -c '
import re, sys
pattern = re.compile(sys.argv[1], re.I)
for node in re.findall(r"<node [^>]*>", sys.stdin.read()):
    attrs = dict(re.findall(r"([\w-]+)=\"([^\"]*)\"", node))
    if pattern.search(" ".join(filter(None, (attrs.get("text"), attrs.get("content-desc"))))):
        x0, y0, x1, y1 = map(int, re.findall(r"\d+", attrs["bounds"]))
        print((x0 + x1) // 2, (y0 + y1) // 2)
        break
' "$1" || true)
  if [ -n "$bounds" ]; then
    echo "Tap on /$1/ at $bounds"
    adb shell input tap $bounds
  else
    echo "Nothing matches /$1/"
  fi
}

# The crown turns the list of colors: how to simulate it on this emulator.
echo "Input commands:"
adb shell input 2>&1 | grep -iE 'rotary|scroll' || true

crown() {
  for _ in $(seq "$1"); do
    adb shell input rotaryencoder scroll --axis "SCROLL,$2"
    sleep 1
  done
}

adb shell input swipe 227 227 227 227 1500
editor_step 1-long-press
tap_text '^(edit watch face|modifier le cadran)'
editor_step 2-background
crown 3 1
editor_step 3-background-crown
# The chip under the watch face names the color: it may open a list.
tap_text '^black$'
editor_step 3b-chip
tap_text '^malachite$'
editor_step 3c-malachite
# The next setting, foreground, is a swipe away.
adb shell input swipe 400 227 54 227 300
editor_step 4-foreground
crown 5 1
editor_step 5-foreground-crown
# Pressing the crown confirms the changes: going back cancels them.
adb shell input keyevent KEYCODE_HOME
editor_step 6-crown-press
sleep 10
editor_step 7-watch-face

# Complications, picked in the editor as a hand would, as the debug broadcast
# cannot set them on a Watch Face Format watch face: the complications page is
# a swipe away; a tap on a slot lists the data sources, a tap on one sets it.
# On the 450 canvas, the slots' centers: top (225, 42), bottom (225, 408),
# left (40, 225), right (410, 225).
size=$(adb shell wm size | tr -d '\r' | grep -oE '[0-9]+x[0-9]+' | tail -1)
side=${size%x*}
slot_x=$((side / 2))
at() {
  echo $((side * $1 / 450))
}

# Tap the first element matching a pattern, scrolling the list until it shows.
tap_text_scrolling() {
  local result
  for _ in $(seq 20); do
    result=$(tap_text "$1")
    echo "$result"
    case $result in
      Tap*) return ;;
    esac
    echo "Shown:"
    ui | grep -oE '(text|content-desc)="[^"]+"' | sort -u | sed 's/^/  /' || true
    # Up the list, by a swipe: the emulator's crown does not scroll it
    adb shell input swipe "$slot_x" $((side * 3 / 4)) "$slot_x" $((side / 3)) 400
    sleep 2
  done
  echo "Nothing matches /$1/ after scrolling"
}

pick_complication() {
  # $1, $2: slot's center on the 450 canvas, $3: data source's pattern, $4: step's name
  adb shell input tap "$(at "$1")" "$(at "$2")"
  editor_step "$4-list"
  tap_text_scrolling "$3"
  editor_step "$4-picked"
}

# $1: step's name, then the data sources' patterns for the slots to set, as
# top, bottom, left, right: an empty pattern leaves a slot as it is.
edit_complications() {
  local name=$1
  shift
  adb shell input swipe "$slot_x" "$slot_x" "$slot_x" "$slot_x" 1500
  sleep 3
  tap_text '^(edit watch face|modifier le cadran)'
  sleep 3
  # Past the two color settings, to the complications
  adb shell input swipe $((side * 9 / 10)) "$slot_x" $((side / 10)) "$slot_x" 300
  sleep 2
  adb shell input swipe $((side * 9 / 10)) "$slot_x" $((side / 10)) "$slot_x" 300
  editor_step "$name-page"
  [ -z "$1" ] || pick_complication 225 42 "$1" "$name-top"
  [ -z "$2" ] || pick_complication 225 408 "$2" "$name-bottom"
  [ -z "${3:-}" ] || pick_complication 40 225 "$3" "$name-left"
  [ -z "${4:-}" ] || pick_complication 410 225 "$4" "$name-right"
  adb shell input keyevent KEYCODE_HOME
  sleep 10
}

date='^(day of month|date|day and date|jour du mois)'
steps='^(step|nombre de pas|pas)'
battery='^(battery|batterie)'
other='^(next event|world clock|prochain|horloge)'
edit_complications complications-a "$date" "$steps"
shot complications-top-bottom
edit_complications complications-b "$battery" "$other" "$date" "$steps"
shot complications-all
adb shell settings put global ambient_enabled 1 || true
adb shell settings put secure doze_always_on 1 || true
adb shell svc power stayon false
adb shell input keyevent KEYCODE_SLEEP
sleep 10
shot complications-ambient
adb shell input keyevent KEYCODE_WAKEUP
adb shell svc power stayon true

# What the watch face runtime said, to see why if the watch face is not shown.
echo "Watch face log:"
adb logcat -d | grep -iE 'watchface|wff|declarative|runtime|lslt|ambient|userstyle|style|editor' | grep -viE 'healthservices' | tail -150 || true
