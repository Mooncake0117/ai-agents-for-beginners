"""Smart traffic-light engine for ShinKong B3: camera messages in, light colours out.

No screen and no network: traffic_light_smart_B3.py receives the camera
messages over HTTP, hands them to Engine.message() and sends the colours that
Engine.tick() returns to the ETH-to-RS485 once a second, plus a packet at once
when a car starts or stops holding the lights and at the exact end of every
countdown (a countdown lasts exactly its seconds).  The same engine
replays a recorded log for testing, with no lights connected:

    python smart_B3_engine.py --replay B3_log_1024.txt > replay.txt
    python smart_B3_engine.py --replay B3_log_1024.txt --trace 09:13:00-09:14:00

Lights (B3 floor)
    0x00  HuoShih arterial            default green, no number
    0x01  lane exit to HuoShih        default red, no number
    0x02, 0x03  GuiLan main lanes     default green, no number
A plain colour is sent with number BLANK (0 shows no digits); a countdown shows
the seconds left.  The lights do not latch: a packet lasts about one second.

The lane as a row of spots, HuoShih end to GuiLan end
    spot 0  F Box-0                 HuoShih intersection         (outside)
    spot 1  A Box-1                 HuoShih mouth, turning area  (outside)
    spot 2  A Cross-Line-1 / -2     HuoShih entry line: CL1 moving in (south), CL2 out (north)
    spot 3  A Box-2 = B Box-0       one place, two cameras
    spot 4  B Box-1
    spot 5  B Cross-Line-1 / -2     CL1 south, CL2 north
    spot 6  B Box-2
    spot 7  C/D/E Box-2             GuiLan mouth
    spot 8  C/D Cross-Line-1 / -2   GuiLan entry line: CL1 out (south), CL2 in (north)
    spot 9  C/D/E Box-1             GuiLan intersection          (outside)
The HuoShih mouth (spots 1-3) is one car wide; from B Box-1 to the GuiLan end
(spots 4-8) the lane is two-way and cars going opposite ways pass each other.
A Box-0 (HuoShih arterial before 0x00) and C/D Box-0 (GuiLan arterial) only
choose the countdown length; F Box-1 (north branch) and F Box-2 (HuoShih side,
past the mouth) only show that a car backing out at HuoShih has left.  F Box-1
cannot say which car at F Box-0 turned right: a car behind turning right would
drop the one turning into the lane (10/27 10:04).
Every message is timed by this PC when it arrives; anything the camera writes
into the message besides the zone name is ignored.

Every car is a vehicle event with a direction, a place (its front spot) and a
confidence score:
  * Each message goes to the car whose place it fits: the box that car is in,
    the next box (or the one after, if one was missed) in its direction, or the
    box just behind it that a long car still covers; never past another car
    that still sits in a box between them (cars cannot overtake).  A
    cross-line sends one message per car, so a line one car has crossed is
    crossed next by the car behind it.  C and D both report the GuiLan line:
    the second camera's report within 3 s belongs to the car that has just
    crossed (even if that car has already left), not to the car behind it.
    A box beyond the one in front of a car (one missed) goes to the car that
    has just left through there before it goes to the car behind.  Only a car
    going the same way, or any car in the HuoShih mouth, stands in the way;
    opposite cars pass each other in the two-way part.
  * Southbound: F Box-0 makes a candidate (10%).  A Box-1 after it makes it a
    southbound car (50%) and starts the 0x02/0x03 countdown at once, x1 = 3 s
    if C/D Box-0 saw a car in the last 2 s, else x2 = 2 s (setting south_start:
    or only at A Box-2 after A Box-1).  Without F Box-0 (a car that waited at
    the mouth, or F Box-0 missed), A Box-2 after A Box-1, A Cross-Line-1, B
    Cross-Line-1 or any later spot does the same.  A car seen only at the
    mouth (never past A Cross-Line-1 or at B Box-1) is dropped candidate_s
    after its last message: it nosed in.  So is a car that never got past the
    mouth (no B Box-1, no B Cross-Line-1), even after A Cross-Line-1: a real car
    always reaches B Box-1 (the user, 11/24 09:32:50).  A car in the mouth less than 3 s
    after another southbound car went through it to B Box-1 counts only once
    at B Box-1 (its A Box-1 / A Cross-Line-1 may be that car's rear or late
    line, 11/23).  B Box-0, B Box-1 and B Box-2 in that order with no car to
    explain them and no northbound car about make a southbound car: camera A
    missed it (11/20 09:37, 11/24 14:09).  0x02/0x03 turn green y s after the
    last southbound car has left.
  * Northbound: C/D/E Box-1 makes a candidate (5%).  C/D Cross-Line-2 (or B
    Cross-Line-2, or any spot from B Box-2 on) makes it a northbound car (B Box-2
    less than 3 s after another northbound car went through it does not, and is
    left to that car: it is its tail, 11/25 09:52:33, 11/27 14:24:33) and
    starts the 0x00 countdown, z1 = 3 s if A Box-0 saw a car in the last 1 s,
    else z2 = 2 s; then 0x00 red, w s later 0x01 green.  When the last
    northbound car has left, 0x01 counts down u s, turns red, and 0x00 turns
    green v s later.
  * The end of a trip, the same both ways: the car has left once it has crossed
    its exit line (C/D Cross-Line-1 / A Cross-Line-2) and reached its last box
    (C/D/E Box-1 / A Box-1), in either order; if the box never comes, gone_s
    (3 s) after the line.  A northbound car at A Box-1 whose A Cross-Line-2 is
    missed has left once its boxes in the lane stay quiet for gone_s.  A
    southbound car at C/D/E Box-1 has not left before C/D Cross-Line-1: it may
    still wait at the mouth.
  * Standing still is not leaving: while a car's box keeps reporting (once a
    second), its score holds and the lights stay.  A car that goes silent keeps
    its score hold_s (5 s), then fades to cut_pct (15%) by fade_to_s (25 s) and
    ends.  If a box inside the lane (A Box-2/B Box-0, B Box-1, B Box-2) that no
    car explains reports at or up to two boxes ahead of it within 30 s, it was
    only unseen and holds the lights again (11/30 14:59:55).  A northbound car at B Box-1 or nearer HuoShih does not fade while
    0x01 is not green.  Candidates outside the lane drop after candidate_s.
  * A B Cross-Line within 2 s after a car went past the B lines without its own
    crossing is that car's late report, not a car behind it (12/08 16:07:56).
  * A message for no car fits: an unexplained lane box waits a few seconds and
    joins the car a cross-line then reveals behind it.
  * Backing up is seen as a cross-line crossed against the car's direction, or
    its front box going quiet while a box behind it keeps reporting.  Inside the
    lane that only lowers the score.  Once the car is back outside its entry
    (A Box-1 / C/D/E Box-1) it stops holding the lights and is a candidate
    again, so the next forward message restarts its trip and countdown.  When
    a backwards entry line (A Cross-Line-2 / C/D Cross-Line-1) is what put it
    outside, it still holds the lights for gone_s first, as A Cross-Line-2
    fires for some southbound cars driving in: a message further in during
    that time means it did not back out, and the countdown goes on.  When the
    arterial stop of a southbound car backing out at HuoShih ends because it was
    seen outside (F Box-0 / F Box-1 / F Box-2), A Box-2/B Box-0 are quiet and it
    reported nothing past the mouth since, the car has gone too (12/05 14:58:03).
  * The HuoShih mouth is one car wide: while a northbound car stands in it (in the
    lane after B Cross-Line-2, or over A Cross-Line-2 but still at A Box-1 waiting
    to turn), A Cross-Line-1 is not a southbound car coming in (the user, 12/03
    11:14:54).  Not for a car back after a roll-back (keep both there).
  * A northbound car just in at GuiLan (C/D/E Box-2) does not take B Box-1 over a
    quiet B Box-2 while a southbound car at A Box-1 / in the mouth can take it:
    that B Box-1 is the southbound car coming in, which then keeps its own
    B Cross-Line-1 instead of a new car being made for it (the user, 12/03 10:44:46).
    The same the other way: a southbound car at B Box-1 does not take C/D/E Box-2
    over a quiet B Box-2 while a northbound car at GuiLan can (12/09 11:10:46).
  * The HuoShih mouth is one car wide, so while a southbound car backs into it
    from deeper in, a "new" southbound car seen only in the mouth since then
    (its rear, or a line it set off while reversing) is that same car.
    A southbound car that reached A Box-2/B Box-0 and crosses A Cross-Line-2
    backwards had been past the line, even if A Cross-Line-1 missed it.  A
    Cross-Line-2 also counts as a southbound car backing out while the car is
    still placed at B Box-1 but its latest boxes are back in the mouth, the same
    second counting as latest (11/27 19:34:20, 12/02 15:09:31).
  * Roll-back at HuoShih: a northbound car that left at HuoShih 3-30 s ago may
    roll back into the mouth.  When A Box-2/B Box-0 report again after 3 s of
    quiet and F Box-0 has not reported since it left, that car holds the lights
    again, and a southbound car coming in is kept beside it (keep both): the
    southbound one crossing B Cross-Line-1 (or further) means it was a
    southbound car; the northbound one leaving again means it was the roll-back
    (11/23 12:55:30, 14:09:45, 22:14:44).  A Cross-Line-1 and B Box-1 do not
    tell: the car rolling back sets them off too (11/23 10:19:52, 11/24
    17:29:02).  Its boxes quiet 3 s = left again.
  * A southbound car never jumps over C/D/E Box-2 into Box-1 (Box-1 also sees
    GuiLan traffic, 11/16 16:00:35).
  * GuiLan keep-both: a C/D Cross-Line-2 while a southbound car that rolled back
    from C/D/E Box-1 still stands in C/D/E Box-2 makes only a possible
    northbound car (11/23 11:00:54), not only within 3 s of the roll-back.
  * B-line keep-both (the user, 12/12): a B Cross-Line crossed while a car of the
    other direction is just past it (and so rocks back over it) makes only a
    possible car, holding the lights.  It counts as a car once it is two boxes
    past the B lines (a southbound one at C/D/E Box-2, a northbound one at
    B Box-0: further than the rocking car's tail); it is dropped once the other
    car went on its way and nothing reported ahead of it for gone_s.
  * Setting backing_stop (Off by default): while a car that had been in the
    lane backs out of its entry end (back in the mouth: A Box-2/B Box-0 or
    nearer HuoShih, C/D/E Box-2 or nearer GuiLan), the arterial behind it is
    stopped: southbound at HuoShih 0x00 counts down z and turns red while 0x01
    stays red; northbound at GuiLan 0x02/0x03 count down x and turn red.  At
    HuoShih the stop ends backing_clear_s (3 s) after F Box-0 first reports
    once it has begun, or at once when F Box-1 or F Box-2 does.  At GuiLan it
    ends once C/D/E Box-1 has reported and then been quiet for backing_clear_s:
    the car has reached the middle of the intersection, where everyone sees
    it; or once C/D/E Box-1 has reported and C/D/E Box-2 has been quiet that
    long (the car stands in Box-1, out of the lane: 11/22).  When it ends that
    way, C/D/E Box-2 is quiet for gone_s too and the car neither crossed a line
    inwards nor reported further in since the stop began, the northbound car
    itself has gone back out (11/23 11:21:47).  It also ends
    when the car drives in again (or, before any of those
    reports, is no longer tracked); never before the countdown has turned red,
    never later than max_red.  A northbound car meanwhile waits for 0x01: it turns green when
    the stop ends (0x00 has been red w s by then), and after it 0x01 counts
    down u and 0x00 turns green v s later as usual.  Without a northbound
    car 0x00 turns green as soon as the stop ends (v follows a 0x01 green).
  * A cross-line for a direction that no car of that direction explains always
    starts a car of that direction: a missed car is the dangerous failure, a
    false one only costs a short red.
  * A car that makes no progress for max_red (60 s) stops holding the lights
    (a parked car or a box that keeps triggering) until it moves again.  A
    southbound car standing with C/D/E Box-1 still reporting has its front in
    the GuiLan intersection, where every direction sees it: it stops holding
    0x02/0x03 after max_red_exit (20 s) instead (the user, 12/08); when it then
    pulls out, the other GuiLan camera's Cross-Line-1 is still that car (12/10
    12:11:22: no phantom, no GuiLan countdown for it).  For the same reason a
    southbound car that has left is brought back into the GuiLan exit by a C/D/E
    Box-2 message only once its C/D/E Box-1 has gone quiet (12/13 14:36:00).

Camera health: when a car's trip ends normally and no other car was in the
lane, every zone on its route that should have fired and did not counts a
miss; suspect_misses (3) in a row make the zone suspect, recover_hits (2) hits
in a row clear it.  Suspects are shown, not acted on, unless the southbound
entry cannot be seen at all (camera A and camera B both offline or suspect), the
HTTP server is down, or no camera has sent anything for silent_alarm_min (60)
outside the quiet hours (23:00-08:00; the silence counts from 08:00 at the
earliest, and once the alarm is on only a camera message ends it): then the
lights count down to all red and run the fixed V22 cycle until it is safe
again, returning to smart control after the all-red CLEARANCE_1.
"""

from __future__ import annotations

import argparse
import calendar
import math
import re
import sys
from collections import Counter
from dataclasses import asdict, dataclass, field, fields
from datetime import datetime, timezone
from pathlib import Path

# ----------------------------------------------------------- camera setup

CAMERAS = {"A": "192.168.7.164", "B": "192.168.7.165", "C": "192.168.7.162",
           "D": "192.168.7.167", "E": "192.168.7.163", "F": "192.168.7.166"}

S, N = "S", "N"                     # southbound (HuoShih -> GuiLan), northbound
SIGN = {S: 1, N: -1}                # spot numbers grow southbound
OUTSIDE = {S: 1, N: 9}              # S is outside the lane at spot <= 1, N at spot >= 9
EXIT_LINE = {S: 8, N: 2}            # crossing it in the car's direction = out of the lane
EXIT_LINE_NAME = {S: "C/D Cross-Line-1", N: "A Cross-Line-2"}
OUTER_BOX = {S: 9, N: 1}            # the car's last box, just outside the lane
OUTER_BOX_NAME = {S: "C/D/E Box-1", N: "A Box-1"}
END_NAME = {S: "GuiLan", N: "HuoShih"}
TWO_WAY = range(4, 9)               # B Box-1 .. C/D lines: wide, opposite cars pass each other;
                                    # the HuoShih mouth (A Box-1 .. A Box-2/B Box-0) is one car wide
NAME = {S: "southbound", N: "northbound"}

SPOT = {
    ("F", "B0"): 0,
    ("A", "B1"): 1,
    ("A", "CL1"): 2, ("A", "CL2"): 2,
    ("A", "B2"): 3, ("B", "B0"): 3,
    ("B", "B1"): 4,
    ("B", "CL1"): 5, ("B", "CL2"): 5,
    ("B", "B2"): 6,
    ("C", "B2"): 7, ("D", "B2"): 7, ("E", "B2"): 7,
    ("C", "CL1"): 8, ("D", "CL1"): 8, ("C", "CL2"): 8, ("D", "CL2"): 8,
    ("C", "B1"): 9, ("D", "B1"): 9, ("E", "B1"): 9,
}
SPOT_NAMES = ["F Box-0", "A Box-1", "A lines", "A Box-2/B Box-0", "B Box-1", "B lines",
              "B Box-2", "C/D/E Box-2", "C/D lines", "C/D/E Box-1"]
BOX_SPOTS = (0, 1, 3, 4, 6, 7, 9)   # boxes in lane order; lines sit between neighbours
BOX_INDEX = {spot: i for i, spot in enumerate(BOX_SPOTS)}
LINE_MOVES = {"CL1": S, "CL2": N}   # the direction a car crosses each line (cameras A-D)
MULTI_CAMERA_LINES = {8}            # C and D both report the GuiLan line for one car
HUOSHIH_ARTERIAL = {("A", "B0")}    # selects z1 / z2
GUILAN_ARTERIAL = {("C", "B0"), ("D", "B0")}   # selects x1 / x2
OTHER_ZONES = {("E", "B0"), ("F", "B1"), ("F", "B2")}  # kept for the record; F Box-1 and F Box-2
                                    # only show that a car backing out at HuoShih is outside (F Box-1
                                    # cannot say which car at F Box-0 turned right)
OTHER = {S: N, N: S}
MOUTH = {S: 3, N: 7}                # a car backing out is at its entry end: S spot <= 3, N spot >= 7
BACK_END = {S: "HuoShih", N: "GuiLan"}     # where a car of that direction backs out
HUOSHIH_OUT = ("F", "B0")           # a car backing out at HuoShih: 0x00 freed backing_clear_s after it,
HUOSHIH_OUT_BACKUP = [("F", "B1"), ("F", "B2")]     # or at once after one of these
GUILAN_OUT = [("C", "B1"), ("D", "B1"), ("E", "B1")]    # at GuiLan: freed once these reported, then
                                                        # stayed quiet backing_clear_s
GUILAN_EXIT = [("C", "B2"), ("D", "B2"), ("E", "B2")]   # the GuiLan exit, two cars wide
HUOSHIH_MOUTH = [("A", "B1"), ("A", "B2"), ("B", "B0")]  # one car wide: a line there is the car in it

# zones every clean trip should fire (camera health); a set = any one of them
# A Box-2 is not checked: B Box-0 watches the same spot, and the user may switch A Box-2 off
# to lighten camera A (11/27)
HEALTH_ROUTE = {
    S: [("A", "B1"), ("A", "CL1"), ("B", "B0"), ("B", "B1"), ("B", "CL1"),
        ("B", "B2"), frozenset({("C", "B2"), ("D", "B2"), ("E", "B2")}),
        ("C", "CL1"), ("D", "CL1")],
    N: [("C", "CL2"), ("D", "CL2"), frozenset({("C", "B2"), ("D", "B2"), ("E", "B2")}),
        ("B", "B2"), ("B", "CL2"), ("B", "B1"), ("B", "B0"), ("A", "CL2"),
        ("A", "B1")],
}
SOUTH_ENTRY = {"A": [("A", "B1"), ("A", "CL1")],
               "B": [("B", "B0"), ("B", "B1"), ("B", "CL1")]}

LOST_BACK_S = 30.0      # a car dropped as lost comes back if a lane box ahead of it reports this soon
ROLLBACK_S = 30.0       # a northbound car that left at HuoShih may roll back into the mouth this long after
LINGER_S = 5.0          # a finished car still takes repeats of its own boxes this long
STAND_S = 30.0          # ... or of A Box-1 while it stands there, waiting to turn into HuoShih
RETREAT_S = 3.0         # front box quiet this long while a box behind keeps reporting = moved back
MULTI_CAMERA_S = 3.0    # C and D report one GuiLan crossing within this (seen: up to 2 s apart)
ORPHAN_S = 6.0          # a car first seen on a line adopts unexplained boxes this recent
COLORS = ("green", "red")
SOUTH_STARTS = ("A Box-1", "A Box-2")


def zone_name(zone):
    """'B1' -> 'Box-1', 'CL2' -> 'Cross-Line-2'."""
    if zone.startswith("CL"):
        return "Cross-Line" + (f"-{zone[2:]}" if zone[2:] else "")
    if zone.startswith("B"):
        return f"Box-{zone[1:]}"
    return zone


def label(key):
    return f"{key[0]} {zone_name(key[1])}"


LABEL_SPOT = {label(k): sp for k, sp in SPOT.items()}    # 'A Box-1' -> 1, for a car's path


def zone_of_text(text):
    """Zone named in a camera message: 'Box-1_triggered.' -> 'B1',
    'Cross-Line-2_triggered.' -> 'CL2', 'Cross-Line_triggered.' -> 'CL'.
    Anything else in the text (a camera time stamp, ...) is ignored."""
    m = re.search(r"Box-(\d+)", text)
    if m:
        return "B" + m.group(1)
    m = re.search(r"Cross-Line-?(\d*)", text)
    if m:
        return "CL" + m.group(1)
    return None


# ---------------------------------------------------------------- settings

def _f(default, label_, group, lo=0, hi=99, choices=None):
    return field(default=default, metadata={"label": label_, "group": group, "min": lo,
                                            "max": hi, "choices": choices})


@dataclass
class Settings:
    """Every value the operator can change on screen."""
    x1: int = _f(3, "0x02/0x03 countdown, car on GuiLan arterial (x1)", "Lights", 0, 30)
    x2: int = _f(2, "0x02/0x03 countdown, GuiLan arterial empty (x2)", "Lights", 0, 30)
    x_window: float = _f(2.0, "GuiLan arterial counts if C/D Box-0 seen within (s)", "Lights", 0, 10)
    y: int = _f(3, "0x02/0x03 red after the last southbound car left (y)", "Lights", 0, 30)
    z1: int = _f(3, "0x00 countdown, car on HuoShih arterial (z1)", "Lights", 0, 30)
    z2: int = _f(2, "0x00 countdown, HuoShih arterial empty (z2)", "Lights", 0, 30)
    z_window: float = _f(1.0, "HuoShih arterial counts if A Box-0 seen within (s)", "Lights", 0, 10)
    w: int = _f(2, "0x00 red -> 0x01 green (w)", "Lights", 0, 30)
    u: int = _f(2, "0x01 green countdown after the last northbound car left (u)", "Lights", 0, 30)
    v: int = _f(0, "0x01 red -> 0x00 green (v)", "Lights", 0, 30)
    south_start: str = _f("A Box-1", "Southbound countdown starts at A Box-1 (after F Box-0) or A Box-2",
                          "Lights", choices=("A Box-1", "A Box-2"))
    backing_stop: str = _f("Off", "Car backing out of the lane: stop the arterial behind it "
                                  "(0x00 / 0x02-0x03)", "Lights", choices=("Off", "On"))
    backing_clear_s: float = _f(3.0, "... released this long after F Box-0 reports / "
                                     "C/D/E Box-1 goes quiet (s)", "Lights", 0, 30)
    max_red: int = _f(60, "A car that does not move holds the lights at most (s)", "Lights", 10, 600)
    max_red_exit: int = _f(20, "... a southbound car at C/D/E Box-1 at most (s)", "Lights", 5, 600)
    blank_number: int = _f(0, "Number byte for a plain colour (0 = no digits)", "Lights", 0, 255)

    candidate_s: float = _f(3.0, "Car seen only outside the lane or at the mouth: dropped after silence (s)",
                            "Confidence", 1, 30)
    # keep labels short: a long one pushes its group's input boxes off the Settings screen
    gone_s: float = _f(3.0, "Car ends this long after its exit line once it stops moving (s)",
                       "Confidence", 0, 30)
    hold_s: float = _f(5.0, "Silent car in the lane keeps its score for (s)", "Confidence", 0, 60)
    fade_to_s: float = _f(25.0, "... and fades to the cut-off by (s)", "Confidence", 1, 300)
    cut_pct: float = _f(15.0, "Cut-off: a car below this no longer counts (%)", "Confidence", 0, 100)
    occupied_s: float = _f(2.5, "A box counts as occupied after its last message for (s)", "Confidence", 1, 10)
    score_candidate_s: float = _f(10.0, "Southbound candidate at F Box-0 (%)", "Confidence", 0, 100)
    score_candidate_n: float = _f(5.0, "Northbound candidate at C/D/E Box-1 (%)", "Confidence", 0, 100)
    score_active: float = _f(50.0, "Car confirmed in the lane, countdown starts (%)", "Confidence", 0, 200)
    score_box: float = _f(10.0, "Each new box along the route (+%)", "Confidence", 0, 100)
    score_line: float = _f(20.0, "Each cross-line along the route (+%)", "Confidence", 0, 100)
    score_back: float = _f(30.0, "Moving backwards (-%)", "Confidence", 0, 100)

    suspect_misses: int = _f(3, "Zone suspect after misses in a row", "Cameras", 1, 20)
    recover_hits: int = _f(2, "Suspect zone clears after hits in a row", "Cameras", 1, 20)
    silent_alarm_min: int = _f(60, "Fixed cycle if no camera sends anything for (min, daytime)", "Cameras", 1, 240)
    quiet_from: int = _f(23, "Quiet hours from (hour, no silence alarm)", "Cameras", 0, 23)
    quiet_to: int = _f(8, "Quiet hours to (hour)", "Cameras", 0, 23)

    clearance_1: int = _f(8, "Fixed cycle: CLEARANCE_1, all red (s)", "Fixed cycle (V22)", 1, 60)
    traffic: int = _f(15, "Fixed cycle: TRAFFIC (s)", "Fixed cycle (V22)", 1, 90)
    adjust: int = _f(5, "Fixed cycle: ADJUST (s)", "Fixed cycle (V22)", 0, 60)
    clearance_2: int = _f(3, "Fixed cycle: CLEARANCE_2, all red (s)", "Fixed cycle (V22)", 0, 60)
    adjust_00: str = _f("red", "Fixed cycle: 0x00 colour in ADJUST", "Fixed cycle (V22)", choices=COLORS)
    adjust_01: str = _f("green", "Fixed cycle: 0x01 colour in ADJUST", "Fixed cycle (V22)", choices=COLORS)
    adjust_23: str = _f("red", "Fixed cycle: 0x02/0x03 colour in ADJUST", "Fixed cycle (V22)", choices=COLORS)

    @classmethod
    def from_dict(cls, data):
        """Settings from saved values; unknown or invalid entries keep their default."""
        s = cls()
        for f in fields(cls):
            if f.name in data:
                try:
                    setattr(s, f.name, _convert(f, data[f.name]))
                except ValueError:
                    pass
        return s

    def problems(self):
        """Human-readable reasons these values cannot be used; empty = valid."""
        out = []
        for f in fields(self):
            meta, value = f.metadata, getattr(self, f.name)
            if meta["choices"]:
                if value not in meta["choices"]:
                    out.append(f"{meta['label']}: choose {' or '.join(meta['choices'])}")
            elif not meta["min"] <= value <= meta["max"]:
                out.append(f"{meta['label']}: must be {meta['min']}-{meta['max']}")
        if self.fade_to_s <= self.hold_s:
            out.append("The fade must end after the hold time")
        cycle = self.clearance_1 + self.traffic + self.adjust + self.clearance_2
        if cycle > 99:
            out.append("Fixed cycle: CLEARANCE_1 + TRAFFIC + ADJUST + CLEARANCE_2 must be <= 99")
        return out

    def to_dict(self):
        return asdict(self)


def _convert(f, raw):
    """One setting from text or JSON, as the field's type; raises ValueError."""
    if f.metadata["choices"]:
        for choice in f.metadata["choices"]:
            if str(raw).strip().lower() == choice.lower():
                return choice
        raise ValueError(raw)
    if f.type in ("int", int):
        return int(str(raw).strip())
    return float(str(raw).strip())


def parse_setting(name, text):
    """Typed value for one setting typed on screen; raises ValueError."""
    for f in fields(Settings):
        if f.name == name:
            return _convert(f, text)
    raise ValueError(name)


# ------------------------------------------------------------------ vehicles

@dataclass(eq=False)
class Vehicle:
    vid: int
    direction: str
    born: float
    front: int                 # furthest spot the car is believed to have reached
    base: float                # score when it was last seen; the shown score fades from it
    seen: float                # last message given to this car
    progress: float            # last step forward
    zones: dict = field(default_factory=dict)     # box -> time of its last message
    crossed: dict = field(default_factory=dict)   # line spot -> (time, camera)
    crossed_back: dict = field(default_factory=dict)   # line spot -> (time, camera), backwards
    visited: set = field(default_factory=set)     # every zone given to this car
    state: str = "candidate"   # candidate | active | leaving | ended | cancelled
    score: float = 0.0
    active_since: float | None = None
    exit_time: float | None = None   # crossed its exit line (C/D Cross-Line-1 / A Cross-Line-2)
    outer_time: float | None = None  # reached its last box (C/D/E Box-1 / A Box-1)
    end_time: float | None = None
    end_reason: str = ""
    entered: bool = False      # has held the lights at some time
    inside: bool = False       # seen past the entry line (not only at the mouth)
    backing: bool = False
    out_since: float | None = None   # backed out over its entry; still holds the lights gone_s
    out_why: str = ""
    parked: bool = False
    parked_front: int | None = None  # where it stood when it was parked
    parked_exit: bool = False        # (u) parked with its front in the GuiLan intersection
    exit_back_at: float | None = None    # southbound: rolled back from C/D/E Box-1 into the exit
    back_at: float | None = None     # northbound: rolled back into the HuoShih mouth after it had left
    partner_n: int | None = None     # southbound possibility beside that rolled-back northbound car
    unseen: bool = False       # only seen when it left the lane
    moved: float = 0.0         # last time its front changed or it crossed a line
    possible_of: int | None = None   # made from a line that car may have set off rolling back
    possible_b: bool = False         # (w) ... at the B Cross-Lines (else at the GuiLan exit)
    before_back: tuple | None = None  # (exit_time, outer_time, state, front, crossed) before it
                                      # crossed back into the GuiLan exit: undone if that line
                                      # turns out to be a northbound car's
    first: dict = field(default_factory=dict)     # spot -> first time the car reached it
    path: list = field(default_factory=list)      # [(time, zone label)]

    @property
    def live(self):
        return self.state in ("candidate", "active", "leaving")

    @property
    def in_lane(self):
        """Holds (or is about to hold) the lights: confirmed and not backed out."""
        return self.state in ("active", "leaving")

    @property
    def holding(self):
        """Does this car hold the lights now?"""
        return self.state in ("active", "leaving") and not self.parked

    @property
    def where(self):
        return SPOT_NAMES[self.front]


@dataclass(eq=False)
class ArterialStop:
    """The arterial behind a car backing out of the lane is held red for it."""
    car: Vehicle
    start: float
    hold_until: float          # the countdown and a moment of red, whatever happens
    why: str
    out_seen: float | None = None    # first F Box-0 / last C/D/E Box-1 report since the stop began
    mouth_at: float | None = None    # when the car was back in its entry mouth


class Tracker:
    """Gives every message to a car and moves the cars along the lane."""

    def __init__(self, engine):
        self.e = engine
        self.vehicles = []
        self.next_id = 1
        self.last = {}                  # zone -> time of its last message
        self.inside_prev = -1e18               # A Box-2 / B Box-0 last report before the current one
        self.active_spans = []          # (start, end) of every car that held the lights
        self.done = []                  # finished cars that were in the lane (newest last)
        self.orphans = []               # (time, zone) of lane boxes no car explained
        self.stops = {}                 # car id -> ArterialStop (setting backing_stop)
        self.keep_done = 2000

    @property
    def s(self):
        return self.e.settings

    # ---------------------------------------------------------- messages
    def message(self, t, key):
        if key in HUOSHIH_MOUTH[1:]:                    # A Box-2 / B Box-0: inside the lane
            self.inside_prev = max(self.last.get(k, -1e18) for k in HUOSHIH_MOUTH[1:])
        self.last[key] = t
        if key in HUOSHIH_ARTERIAL or key in GUILAN_ARTERIAL or key in OTHER_ZONES:
            return
        spot = SPOT.get(key)
        if spot is None:
            self.e.unknown_zone(key)
            return
        move = LINE_MOVES.get(key[1]) if key[1].startswith("CL") else None
        if move:
            self._line(t, key, spot, move)
        else:
            self._box(t, key, spot)

    def _ahead(self, v, spot):
        """Spots from the car's front to spot, positive in its direction."""
        return (spot - v.front) * SIGN[v.direction]

    @staticmethod
    def _box_here(v):
        """Index (in BOX_SPOTS) of the last box the car's front has reached."""
        if v.direction == S:
            return max(i for i, sp in enumerate(BOX_SPOTS) if sp <= v.front)
        return min(i for i, sp in enumerate(BOX_SPOTS) if sp >= v.front)

    def _box_steps(self, v, spot):
        """Boxes from the car's place to the box at spot, positive in its direction."""
        return (BOX_INDEX[spot] - self._box_here(v)) * SIGN[v.direction]

    def _occupied(self, v, t):
        return any(t - last <= self.s.occupied_s for last in v.zones.values())

    def _blocked(self, v, spot, t):
        """Another car still sitting in a box between v and spot: a car going the
        same way (no overtaking), or any car in the one-car-wide HuoShih mouth.
        Cars going opposite ways pass each other from B Box-1 to the GuiLan end."""
        lo, hi = sorted((v.front, spot))
        return any(u is not v and u.live and lo < u.front < hi and self._occupied(u, t)
                   and (u.direction == v.direction or u.front not in TWO_WAY)
                   for u in self.vehicles)

    def _box(self, t, key, spot):
        best, best_rank, linger = None, None, None
        for v in self.vehicles:
            if spot == 0 and v.direction == N:
                continue                                # F Box-0 is past a northbound car's exit
            if v.possible_of is not None and v.live and self._ahead(v, spot) <= 0:
                continue                                # a possible car only by moving further in
            last = v.zones.get(key)
            if last is not None and t - last <= self.s.occupied_s and (
                    v.live or t - v.end_time <= LINGER_S):
                rank = (0, -last)                       # the box this car is in
            elif not v.live:
                if (v.state == "ended" and t - v.end_time <= LINGER_S
                        and (spot >= 7 if v.direction == S else spot <= 2)):
                    rank = (3, v.vid)                   # just left: its last boxes at the exit
                elif self._standing(v, t) and (key == ("A", "B1") if v.direction == N else spot >= 7):
                    rank = (3, v.vid)                   # left, still waiting at A Box-1 / C/D/E Box-1
                else:
                    continue
            else:
                b = self._box_steps(v, spot)
                # in the lane, or a southbound car in the HuoShih mouth: one missed box allowed
                reach = 2 if (v.inside and v.in_lane) or (v.direction == S and 1 <= v.front <= MOUTH[S]) else 1
                if (0 <= b <= reach and not self._blocked(v, spot, t)
                        and not (v.direction == S and spot == OUTER_BOX[S] and b == 2)):
                    # (a southbound car does not jump over C/D/E Box-2 into Box-1: Box-1 also sees
                    # GuiLan traffic, and its own line behind it would make a new car, 11/16 16:00:35)
                    if v.direction == S and not v.in_lane and self._north_holds(key, spot, t):
                        continue                        # one car wide: that box is the northbound car
                    if (v.direction == N and not v.in_lane and spot == 6
                            and self._close_behind_n(v, t)):
                        continue                        # (j) the car ahead's late B Box-2 (11/27 14:24:33)
                    # (s) a northbound car jumping over a quiet B Box-2 into B Box-1 comes last:
                    # B Box-1 is rather the southbound car in the mouth (12/03 10:44:42)
                    # (s2) the same for a southbound car jumping over a quiet B Box-2 into C/D/E
                    # Box-2: that box is rather the northbound car at GuiLan (12/09 11:10:46)
                    jump_n = (((v.direction == N and spot == 4) or (v.direction == S and spot == 7))
                              and b == 2 and t - self.last.get(("B", "B2"), -1e18) > self.s.occupied_s)
                    rank = (1, 2 if jump_n else int(not v.in_lane), b, -v.seen)  # ahead; in the lane first
                elif b == -1 and v.in_lane and not (spot == 0 and v.front > 1):
                    rank = (2, -v.seen)                 # the box just behind, car straddles both
                                                        # (F Box-0 only while it is at A Box-1:
                                                        # past it, F Box-0 is HuoShih traffic)
                elif b == -2 and v.in_lane and v.backing:
                    rank = (2, -v.seen)                 # a car backing up, one box further back
                elif v.in_lane and b < 0 and spot != 0 and self._behind_rear(v, spot, t) in (0, 1):
                    rank = (2, -v.seen)                 # rear-box rule: the box just behind the boxes
                                                        # it still covers is its own tail (10/31
                                                        # 09:21:13: A Box-1 while its front was at
                                                        # B Box-1), or a parked car moving back
                                                        # (10/28 12:40).  Lowest rank: a box another
                                                        # car has ahead of it stays that car's
                else:
                    continue
            if rank[0] == 3 and (linger is None or rank < linger[1]):
                linger = (v, rank)
            if best_rank is None or rank < best_rank:
                best, best_rank = v, rank
        if linger and best_rank[0] == 1 and best_rank[2] == 2:
            best = linger[0]                            # not a jump over a box: the car that just left
        if spot == MOUTH[S]:
            back = self._north_back(t)
            if back is not None and (best is None or (best.direction == S and best.front <= MOUTH[S]
                                                      and best.vid > back.vid and best.live)):
                self._north_revive(back, t, key)
                if best is None:                        # keep both: or a southbound car coming in
                    best = self._new(t, key, S, 1, self.s.score_candidate_s + self.s.score_box)
                best.partner_n = back.vid
        if best is not None:
            if (not best.live and best.direction == S and spot == 7 and self._standing(best, t)
                    and t - max(best.zones.get(k, -1e18) for k in GUILAN_OUT) > 1.0):
                # (x) only once its C/D/E Box-1 has gone quiet: while Box-1 still reports, its
                # front is in the GuiLan intersection, seen from every side (rule u), and that
                # C/D/E Box-2 is its own rear, not a roll-back into the exit (12/13 14:36:00)
                self._revive(best, t, label(key))
            elif not best.live:
                self.e.trace(f"{label(key)} -> #{best.vid} (has left)")
            if (best.parked and best.in_lane and not best.backing and spot != 0
                    and self._behind_rear(best, spot, t) == 1):
                best.backing = True
                self.e.event(f"{self._name(best)} stood {self._parked_s(best)} s and moves again: backwards "
                             f"({label(key)})", "EVENT")
            self._attach(best, t, key, spot, None)
            if spot == 1 and best.direction == S:
                self._join_mouth(best, t)
            if spot in (1, MOUTH[S]):
                for u in self._partners(best):          # both possibilities see the mouth
                    u.zones[key] = t
                    u.seen = t
            return
        if spot == 0:
            self._new(t, key, S, 0, self.s.score_candidate_s)
        elif spot == 1:
            self._join_mouth(self._new(t, key, S, 1, self.s.score_candidate_s + self.s.score_box), t)
        elif spot == 9:
            self._new(t, key, N, 9, self.s.score_candidate_n)
        else:
            back = self._lost_back(t, key, spot)
            if back is not None:                        # (r) it was only unseen
                self._attach(back, t, key, spot, None)
                return
            self.orphans = [o for o in self.orphans if t - o[0] <= ORPHAN_S] + [(t, key)]
            self.e.trace(f"{label(key)}: no car fits yet")
            if spot in (4, 6) and self._south_unseen(t, spot):
                v = self._new(t, key, S, spot, 0.0)     # (i) camera A missed it (11/24 14:09:19)
                self._adopt(v, t, spot)
                self._attach(v, t, key, spot, None, created=True)

    def _lost_back(self, t, key, spot):
        """(r) A box inside the lane (A Box-2/B Box-0, B Box-1, B Box-2) that no car explains,
        at or up to two boxes ahead of a car dropped as lost less than LOST_BACK_S ago: that car
        was only unseen, not gone (11/30 14:59:55: northbound car unseen 22 s, 0x00 green, then
        B Box-2 again). It holds the lights again."""
        if spot not in (3, 4, 6):
            return None
        for v in reversed(self.done):
            if t - v.end_time > LOST_BACK_S:
                break
            if v.state != "cancelled" or not v.end_reason.startswith("lost"):
                continue
            if not 0 <= self._box_steps(v, spot) <= 2 or self._blocked(v, spot, t):
                continue
            self.done.remove(v)
            if (v.active_since, v.end_time) in self.active_spans:
                self.active_spans.remove((v.active_since, v.end_time))
            v.state = "leaving" if v.exit_time is not None else "active"
            v.end_time, v.end_reason, v.parked = None, "", False
            v.seen = v.progress = v.moved = t
            if v not in self.vehicles:
                self.vehicles.append(v)
            self.e.event(f"{self._name(v)} back ({label(key)}): it was only unseen, not gone", "EVENT")
            return v
        return None

    def _south_unseen(self, t, spot):
        """(i) B Box-0 and then B Box-1 / B Box-2 within 3 s that no car explains, with no
        northbound car anywhere: a southbound car camera A missed completely (11/20 09:37:03,
        11/24 14:09:17)."""
        seen = {}
        for o in self.orphans:                          # (the newest report of each, last 3 s)
            if o[1][0] == "B" and t - o[0] <= 3:
                seen.setdefault(o[1], []).append(o[0])
        if not all(k in seen for k in (("B", "B0"), ("B", "B1"), ("B", "B2"))):
            return False                                # all three boxes of camera B ...
        if min(seen[("B", "B0")]) > min(min(seen[("B", "B1")]), min(seen[("B", "B2")])):
            return False                                # ... B Box-0 first: southbound order
        return not any(u.live and (u.in_lane or (u.direction == N and u.front <= 7)) for u in self.vehicles)

    def _partners(self, v):
        """The other possibility of a rolled-back northbound car (keep both)."""
        if v.direction == N:
            return [u for u in self.vehicles if u.live and u.partner_n == v.vid]
        return [u for u in self.vehicles if v.partner_n is not None and u.vid == v.partner_n and u.live]

    def _north_back(self, t):
        """A northbound car left at HuoShih RETREAT_S..ROLLBACK_S ago, and now A Box-2 / B Box-0
        (inside the lane) report again after a pause, with no F Box-0 since it left (F Box-0
        sees cars turning in, not cars going out, since 11/21): it may have rolled back
        into the lane (11/21 13:07:29)."""
        if t - self.inside_prev < RETREAT_S:
            return None                                 # the mouth kept reporting: its own tail
        f0 = self.last.get(HUOSHIH_OUT, -1e18)
        for v in reversed(self.done):
            if (v.direction == N and v.state == "ended" and v.end_reason.startswith("left at HuoShih")
                    and RETREAT_S <= t - v.end_time <= ROLLBACK_S and f0 < v.end_time):
                return v
        return None

    def _north_revive(self, v, t, key):
        if v in self.done:
            self.done.remove(v)
        if (v.active_since, v.end_time) in self.active_spans:
            self.active_spans.remove((v.active_since, v.end_time))
        v.state, v.end_time, v.end_reason = "active", None, ""
        v.exit_time = v.outer_time = None
        v.crossed = {k: c for k, c in v.crossed.items() if k != EXIT_LINE[N]}
        v.front, v.moved, v.seen, v.progress, v.back_at = MOUTH[S], t, t, t, t
        v.zones = {key: t}
        v.visited.add(key)
        if v not in self.vehicles:
            self.vehicles.append(v)
        self.e.event(f"{self._name(v)} possibly back in the HuoShih mouth ({label(key)}, no F Box-0 since "
                     f"it left): held until the next messages tell", "EVENT")

    def _north_holds(self, key, spot, t):
        """A northbound car in the lane covers this box of the one-car-wide HuoShih part
        (A Box-1 to B Box-1), or has it just behind its rear (11/21 12:03:45)."""
        if spot > 4:
            return False
        return any(u.direction == N and u.in_lane
                   and (t - u.zones.get(key, -1e18) <= self.s.occupied_s
                        or self._behind_rear(u, spot, t) in (0, 1))
                   for u in self.vehicles)

    def _behind_rear(self, v, spot, t):
        """Boxes from the rear of the boxes car v covers now to the box at spot,
        positive towards its entry end (None if it covers none)."""
        idx = [BOX_INDEX[SPOT[k]] for k, last in v.zones.items()
               if not k[1].startswith("CL") and t - last <= self.s.occupied_s]
        if not idx:
            return None
        rear = min(idx) if v.direction == S else max(idx)
        return (rear - BOX_INDEX[spot]) * SIGN[v.direction]

    def _standing(self, v, t):
        """A car that has left but still stands in its last box: a northbound car at
        A Box-1 waiting to turn into HuoShih (10/27 18:36:33-51), a southbound car at
        C/D/E Box-1 waiting to turn into GuiLan.  Those reports are not another car's."""
        if v.state != "ended" or t - v.end_time > STAND_S:
            return False
        keys = [("A", "B1")] if v.direction == N else GUILAN_OUT
        return any(t - v.zones.get(k, -1e18) <= self.s.occupied_s for k in keys)

    def _revive(self, v, t, why):
        """A southbound car that had left but stood at C/D/E Box-1 is back in the
        GuiLan exit: it holds the lights again until it has really gone."""
        if v in self.done:
            self.done.remove(v)
        if (v.active_since, v.end_time) in self.active_spans:
            self.active_spans.remove((v.active_since, v.end_time))
        v.state, v.end_time, v.end_reason = ("leaving" if v.exit_time is not None else "active"), None, ""
        v.outer_time = None                             # box by box: its crossing still counts
        v.front, v.moved, v.seen, v.backing = SPOT[GUILAN_EXIT[0]], t, t, True
        v.exit_back_at = t
        self.e.event(f"{self._name(v)} rolled back from C/D/E Box-1 into the GuiLan exit ({why}): "
                     f"still in the lane", "EVENT")

    def _in_mouth(self, t):
        """The car in the one-car-wide HuoShih mouth (A Box-1, A Box-2/B Box-0) now, if any:
        in the lane, or just left (a car that left longer ago and waits at A Box-1 to turn
        is out of the way of a car turning in behind it)."""
        for v in self.vehicles:
            if v.in_lane or (v.state == "ended" and t - v.end_time <= LINGER_S):
                if any(t - v.zones.get(k, -1e18) <= self.s.occupied_s for k in HUOSHIH_MOUTH):
                    return v
        return None

    def _north_in_mouth(self, t):
        """(q) A northbound car in the one-car-wide HuoShih mouth now: in the lane with A Box-1,
        A Box-2 or B Box-0 just reported, or already over A Cross-Line-2 but still standing at
        A Box-1, waiting to turn into HuoShih (12/03 11:14:44-56).  A car that left without A
        Cross-Line-2 (its boxes went quiet) may be gone: A Box-1 is then the next car coming in
        (12/01 14:06:45-47).  A car in the lane counts only after B Cross-Line-2 (its whole route,
        the user's series; 12/03 10:44:42 a car 1 s after D Cross-Line-2 had a southbound car's
        B Box-0), and not when it is back after a roll-back (keep both: it may be a southbound
        car coming in)."""
        for u in self.vehicles:
            if u.direction != N or u.back_at is not None:
                continue
            here = (u.in_lane and 5 in u.crossed) or (self._standing(u, t) and EXIT_LINE[N] in u.crossed)
            if here and any(
                    t - u.zones.get(k, -1e18) <= self.s.occupied_s for k in HUOSHIH_MOUTH):
                return u
        return None

    def _join_mouth(self, v, t):
        """A Box-2 / B Box-0 reported by no car a moment before this southbound
        car's A Box-1: the order of messages within one second is not known, so
        it was this car moving in (10/27 10:04:18)."""
        mine = [o for o in self.orphans if SPOT[o[1]] == MOUTH[S] and 0 <= t - o[0] <= 1.5]
        if not mine:
            return
        self.orphans = [o for o in self.orphans if o not in mine]
        for o in mine:
            self._attach(v, t, o[1], MOUTH[S], None)

    def _line(self, t, key, spot, move):
        cam = key[0]
        best, best_rank = None, None
        # (q) the HuoShih mouth is one car wide: while a northbound car stands in it, an A
        # Cross-Line-1 is not a southbound car coming in (the user, 12/03 11:14:54)
        north_mouth = self._north_in_mouth(t) if move == S and spot == 2 else None
        for v in self.vehicles:
            if v.direction != move or north_mouth is not None:
                continue
            prev = v.crossed.get(spot)
            # the other GuiLan camera reporting the crossing of a car that just went
            # over (and may have ended on it, or crossed back and over again): that
            # car, before any car behind it
            same_crossing = (prev is not None and spot in MULTI_CAMERA_LINES
                             and prev[1] != cam and (t - prev[0] <= MULTI_CAMERA_S
                                                     # (u) or it waited in the GuiLan exit since
                                                     or (v.parked_exit and v.live))
                             and not any(tt >= prev[0] and lab == label(key) for tt, lab in v.path))
            if not v.live and not (same_crossing and v.state == "ended"
                                   and t - v.end_time <= LINGER_S):
                continue
            if prev is not None:
                if not same_crossing:
                    continue                            # crossed already: the next car
                rank = (0, v.vid)
            else:
                a = self._ahead(v, spot)
                if not -2 <= a <= (3 if v.in_lane else 2) or self._blocked(v, spot, t):
                    continue
                rank = (1, abs(a), -v.front * SIGN[move])   # nearest; the car further on first
                if spot == 5 and a < 0 and v.in_lane and t - min(
                        (tt for sp, tt in v.first.items() if (sp - spot) * SIGN[move] > 0),
                        default=-1e18) <= 2.0:
                    # (v) it went past the B lines without its crossing in the last 2 s: the
                    # line is its late report, before a car behind it (12/08 16:07:56)
                    rank = (0, v.vid)
            if best_rank is None or rank < best_rank:
                best, best_rank = v, rank
        if best is None and spot == EXIT_LINE[move]:
            for v in self.vehicles:                     # the car that just left, crossing last
                prev = v.crossed.get(spot)
                if (v.state == "ended" and v.direction == move and t - v.end_time <= LINGER_S
                        and (prev is None or (prev[1] != cam and t - prev[0] <= MULTI_CAMERA_S))):
                    best = v
        if best is not None:
            self._attach(best, t, key, spot, move)
            if best_rank is not None and best_rank[0] == 0 and move == S:
                self._also_crossing(t, key, spot, best)
            return
        for v in self.vehicles:                         # C and D both report one crossing
            prev = v.crossed_back.get(spot)
            if (prev and spot in MULTI_CAMERA_LINES and prev[1] != cam
                    and t - prev[0] <= MULTI_CAMERA_S):
                v.visited.add(key)
                v.path.append((t, label(key) + " (backwards)"))
                return
        # against a car's direction: that car moved back over the line (a southbound car
        # that has left but stands at C/D/E Box-1 too: it rolls back into the GuiLan exit)
        reverse = None
        for v in self.vehicles:
            standing = v.direction == S and spot == EXIT_LINE[S] and self._standing(v, t)
            if (v.in_lane or standing) and v.direction != move:
                past = (v.front - spot) * SIGN[v.direction]
                # a southbound car whose box showed it back in the GuiLan exit up to 3 s before
                # this C/D Cross-Line-2 (the message order within a second or two is not
                # known): the line may be it rolling back, or a northbound car beside it
                # (11/21 10:10:51-52, 10:49:39-41)
                just_back = (v.direction == S and spot == EXIT_LINE[S] and v.exit_back_at is not None
                             and v.front == SPOT[GUILAN_EXIT[0]]
                             and (t - v.exit_back_at <= 3
                                  # (b) or it still stands in C/D/E Box-2 after rolling back
                                  # (11/23 11:00:54: 8 s after it rolled back)
                                  or t - max(v.zones.get(k, -1e18) for k in GUILAN_EXIT) <= self.s.gone_s))
                # (p) a southbound car still placed at B Box-1 whose latest boxes are back in the
                # mouth (A Box-1, A Box-2/B Box-0): A Cross-Line-2 is it backing out (11/27 19:34:20)
                back_in_mouth = (v.direction == S and spot == EXIT_LINE[N] and past == 2 and v.in_lane
                                 and max(v.zones.get(k, -1e18) for k in HUOSHIH_MOUTH)
                                 >= max((last for k, last in v.zones.items()
                                         if not k[1].startswith("CL") and SPOT[k] > MOUTH[S]), default=-1e18) - 1.0
                                 and t - max(v.zones.get(k, -1e18) for k in HUOSHIH_MOUTH) <= self.s.occupied_s)
                if (0 <= past <= 1 or just_back or back_in_mouth) and (reverse is None or v.vid < reverse.vid):
                    reverse = v
        if reverse is not None:
            if not reverse.live:
                self._revive(reverse, t, f"{label(key)} backwards")
            self._backwards(reverse, t, key, spot)
        if move == S and spot == 2:
            mouth = reverse or self._in_mouth(t) or north_mouth
            if mouth is not None:
                # the HuoShih mouth is one car wide: the car in it set the line off (rolling
                # back, crossing again, a misfire); no second car appears there (10/30 13:10:35)
                if mouth is not reverse:
                    mouth.visited.add(key)
                    mouth.path.append((t, label(key) + " (again)"))
                self.e.trace(f"{label(key)}: car #{mouth.vid} is in the HuoShih mouth, no new car")
                return
        entry = (move == S and spot in (2, 5)) or (move == N and spot in (8, 5))
        if entry:
            v = self._new(t, key, move, spot, 0.0)
            if reverse is not None and spot == EXIT_LINE[S]:
                # keep both: the southbound car rolled back over the line, or a northbound
                # car came in beside it (the GuiLan exit is two cars wide)
                v.possible_of = reverse.vid
            elif reverse is not None and spot == 5:
                # (w) keep both at the B lines too: the car of the other direction just past
                # them rocked back over the line, or a car of this direction is there beside
                # it; the next messages tell (the user, 12/11 10:50:42, 11:46:21)
                v.possible_of, v.possible_b = reverse.vid, True
            self._adopt(v, t, spot)
            self._attach(v, t, key, spot, move, created=True)
        elif move == S and spot == 8 and reverse is None:
            v = self._new(t, key, S, 8, 0.0)
            v.unseen = True
            self._adopt(v, t, spot)
            self._attach(v, t, key, spot, move, created=True)
        elif reverse is None:
            self.e.trace(f"{label(key)}: no car fits, ignored")

    def _also_crossing(self, t, key, spot, first):
        """Keep both: the second GuiLan camera's report of a southbound crossing may
        also be the car right behind it crossing (10/30 09:46:22-23, two cars 1 s
        apart).  It cannot end that car early: a car still at C/D/E Box-2 stays."""
        for v in self.vehicles:
            if (v is first or v.direction != S or not v.in_lane or spot in v.crossed
                    or self._ahead(v, spot) != 1 or self._blocked(v, spot, t)):
                continue
            self.e.trace(f"{label(key)} also for #{v.vid}, right behind #{first.vid}")
            self._attach(v, t, key, spot, S)
            return

    def _new(self, t, key, direction, spot, score):
        v = Vehicle(self.next_id, direction, t, spot, score, t, t)
        v.moved = t
        self.next_id += 1
        v.zones = {key: t} if not key[1].startswith("CL") else {}
        v.visited.add(key)
        v.path.append((t, label(key)))
        self.vehicles.append(v)
        self.e.trace(f"{label(key)}: new {NAME[direction]} candidate #{v.vid}")
        return v

    def _adopt(self, v, t, spot):
        """A car first seen on a line: the boxes just behind it (or the next one,
        reported in the same moment) that no car explained were this car."""
        sign = SIGN[v.direction]
        keep = []
        for o in self.orphans:
            behind = (spot - SPOT[o[1]]) * sign
            if (t - o[0] <= ORPHAN_S and 0 < behind <= 3) or (behind == -1 and t - o[0] <= 2):
                v.visited.add(o[1])
                v.path.insert(len(v.path) - 1, (o[0], label(o[1])))
                if t - o[0] <= self.s.occupied_s:
                    v.zones[o[1]] = o[0]
            else:
                keep.append(o)
        self.orphans = keep

    def _attach(self, v, t, key, spot, move, created=False):
        """Give one message to car v and move it on."""
        s = self.s
        v.seen = t
        if move is None:
            v.zones[key] = t
        if not created:
            if key not in v.visited or (v.path and v.path[-1][1] != label(key)):
                v.path.append((t, label(key)))
            v.visited.add(key)
        if move == v.direction:
            v.crossed.setdefault(spot, (t, key[0]))
        if not v.live:
            return                                      # a finished car's last messages
        a = self._ahead(v, spot)
        new_line = move == v.direction and v.crossed[spot][0] == t
        was = v.front
        if a > 0:
            jump = move is None and self._box_steps(v, spot) >= 2
            v.front = spot
            if move is None and not jump:               # keep the boxes it may still cover;
                                                        # after a jump over a box, all of them
                                                        # (that message may be another car's)
                here = self._box_here(v)
                v.zones = {k: last for k, last in v.zones.items()
                           if k[1].startswith("CL") or
                           (BOX_INDEX[SPOT[k]] - here) * SIGN[v.direction] >= -1}
            if v.out_since is not None and (v.front - OUTSIDE[v.direction]) * SIGN[v.direction] > 0:
                v.out_since = None                      # it did not back out after all
                self.e.event(f"{self._name(v)} back in the lane ({label(key)}): it did not "
                             f"back out", "EVENT")
        if a > 0 or new_line:
            v.first.setdefault(spot, t)
            v.progress = v.moved = t
            v.base += s.score_line if move else s.score_box
            if v.parked and v.parked_exit and was >= MOUTH[N]:
                pass                                    # (u) it was in the GuiLan exit, seen from every
                                                        # side: it pulls out without the lights
            elif v.parked:
                v.parked = v.parked_exit = False
                self.e.event(f"{self._name(v)} moves again at {label(key)}", "EVENT")
        if move == v.direction and spot in (2, 5, 8):
            v.inside = True                             # crossed a line in its direction
        elif v.front >= 4 if v.direction == S else v.front <= 6:
            v.inside = True                             # reached a box past the entry line
        self.e.trace(f"{label(key)} -> #{v.vid} ({v.state}, now at {v.where})")
        if (v.possible_of is not None and v.possible_b and v.in_lane
                and (v.front - 5) * SIGN[v.direction] >= 2):
            v.possible_of, v.possible_b = None, False   # (w) two boxes past the B lines (C/D/E
                                                        # Box-2 / B Box-0): further than the
                                                        # rocking car's tail, its own way
            self.e.event(f"{self._name(v)} confirmed ({label(key)}): a {NAME[v.direction]} car "
                         f"after all", "EVENT")
        if (v.possible_of is not None and not v.possible_b and v.in_lane
                and (spot - MOUTH[N]) * SIGN[N] > 0):
            p = next((u for u in self.vehicles if u.vid == v.possible_of), None)
            v.possible_of = None                        # further in than the rolling car could be
            self.e.event(f"{self._name(v)} confirmed ({label(key)}): a northbound car after all", "EVENT")
            if p is not None and p.live and p.before_back is not None and p.exit_time is None:
                p.exit_time, p.outer_time, p.state, p.front, p.crossed = p.before_back
                p.before_back, p.backing = None, False
                self.e.event(f"{self._name(p)} did not roll back: that line was northbound car "
                             f"#{v.vid}", "EVENT")
        if v.state == "candidate" and self._confirms(v, key, spot, move):
            self._activate(v, t, key)
        if v.state not in ("active", "leaving"):
            return
        d = v.direction
        if move == d and spot == EXIT_LINE[d]:
            if v.exit_time is None:
                v.exit_time = t
        elif move is None and spot == OUTER_BOX[d]:
            if v.outer_time is None:
                v.outer_time = t
        else:
            return
        if d == S:
            # a southbound car ends in update(), _south_gone: over C/D Cross-Line-1 and then
            # gone_s with no movement and nothing in the exit (it may stand on C/D/E Box-1
            # or roll back into the exit first, 10/29-10/30)
            if v.state == "active" and v.exit_time is not None:
                v.state = "leaving"
                self.e.event(f"{self._name(v)} leaving the lane at {END_NAME[d]} ({label(key)})", "EVENT")
        elif v.exit_time is not None and v.outer_time is not None:
            self.finish(v, t, "ended", f"left at {END_NAME[d]} ({EXIT_LINE_NAME[d]} and "
                                       f"{OUTER_BOX_NAME[d]})")
        elif v.state == "active":
            v.state = "leaving"
            self.e.event(f"{self._name(v)} leaving the lane at {END_NAME[d]} ({label(key)})", "EVENT")

    def _close_behind(self, v, t):
        """(c) A southbound car in the HuoShih mouth less than 3 s after another southbound car
        went through it and is at B Box-1 or further: its A Box-1 / A Cross-Line-1 may be that
        car's rear or late line (11/23 13:20:31, 14:10:48, 14:35:57)."""
        if v.front > MOUTH[S]:
            return False
        for u in self.vehicles:
            if u is v or u.direction != S or not u.in_lane or u.front < 4:
                continue
            at = min((tt for sp, tt in u.first.items() if sp >= MOUTH[S]), default=None)
            if at is not None and t - at <= 3:
                return True
        return False

    def _confirms(self, v, key, spot, move):
        if v.direction == S:
            if self._close_behind(v, v.seen):
                return v.front >= 4                     # (c) a car only once at B Box-1
            if self.s.south_start == "A Box-1" and key == ("A", "B1") and ("F", "B0") in v.visited:
                return True                             # turning in from the HuoShih arterial
            return (move == S and spot in (2, 5, 8)) or v.front >= 4 or (
                move is None and spot == 3 and ("A", "B1") in v.visited)
        if self._close_behind_n(v, v.seen):
            return (move == N and spot in (8, 5)) or v.front <= 4    # (j)
        return (move == N and spot in (8, 5)) or v.front <= 6

    def _close_behind_n(self, v, t):
        """(j) A northbound candidate without C/D Cross-Line-2 reaching B Box-2 less than 3 s after
        another northbound car went through B Box-2 and is past B Cross-Line-2: that B Box-2
        was the other car's tail (11/23 11:08:05, 11/25 09:52:33); it counts only with B
        Cross-Line-2 or B Box-1."""
        if v.front < 6:
            return False
        for u in self.vehicles:
            if u is v or u.direction != N or not u.in_lane or u.front > 5:
                continue
            at = max((tt for sp, tt in u.first.items() if 5 <= sp <= 6), default=None)
            if at is not None and t - at <= 3:          # it was at B Box-2 / B Cross-Line-2
                return True
        return False

    def _activate(self, v, t, key):
        v.state, v.entered, v.backing = "active", True, False
        v.active_since = v.active_since or t
        v.base = max(v.base, self.s.score_active)
        if v.unseen:
            self.e.event(f"{self._name(v)} leaving at GuiLan, but no camera saw it enter "
                         f"the lane", "WARN")
        elif v.possible_of is not None and v.possible_b:
            self.e.event(f"{self._name(v)} possibly in the lane ({label(key)}): "
                         f"{NAME[OTHER[v.direction]]} car #{v.possible_of} on the B lines may have "
                         f"rocked back over it; both held until the next messages tell", "EVENT")
        elif v.possible_of is not None:
            self.e.event(f"{self._name(v)} possibly in the lane ({label(key)}): southbound car "
                         f"#{v.possible_of} at the GuiLan exit may have rolled back over it; "
                         f"both held until the next messages tell", "EVENT")
        else:
            self.e.event(f"{self._name(v)} in the lane ({label(key)}, "
                         f"{v.base:.0f}%)", "EVENT")

    def _backwards(self, v, t, key, spot):
        """Line crossed against v's direction: v moved back over it."""
        if v.direction == S and spot == EXIT_LINE[S]:
            v.before_back = (v.exit_time, v.outer_time, v.state, v.front, dict(v.crossed))
        v.backing = True
        v.seen = t
        if v.direction == S and spot == EXIT_LINE[N] and v.in_lane and MOUTH[S] in v.first:
            v.inside = True             # (f) back over A Cross-Line-2 after it reached A Box-2/
                                        # B Box-0: it had been past the line, even if A Cross-
                                        # Line-1 missed it (11/24 13:13:45, 11/25 10:53:06)
        v.crossed_back[spot] = (t, key[0])
        v.visited.add(key)
        v.path.append((t, label(key) + " (backwards)"))
        v.front = spot - SIGN[v.direction]
        v.crossed = {k: c for k, c in v.crossed.items() if (k - spot) * SIGN[v.direction] < 0}
        v.moved = t
        self._rolled_back(v, line=True)
        self._moved_back(v, t, f"crossed {label(key)} backwards", line=True)

    @staticmethod
    def _rolled_back(v, line=False):
        """A southbound car back in the GuiLan exit: C/D/E Box-1 from before no longer
        counts; back over C/D Cross-Line-2, its crossing neither (it must cross again)."""
        if v.direction == S and v.front < EXIT_LINE[S]:
            v.outer_time = None
            if line:
                v.exit_time = None
                if v.state == "leaving":
                    v.state = "active"

    def _parked_s(self, v):
        return self.s.max_red_exit if v.parked_exit else self.s.max_red

    def _moved_back(self, v, t, why, line=False):
        d = v.direction
        if v.parked and v.parked_front is not None and v.inside:
            lo, hi = sorted((v.front, v.parked_front))
            back = [b for b in BOX_SPOTS if (lo <= b < hi if d == S else lo < b <= hi)]
            if len(back) >= 2:                          # clearly reversing: two boxes back
                self._stop_arterial(v, t, f"stood {self._parked_s(v)} s, then moved back two boxes")
        if (v.front - MOUTH[d]) * SIGN[d] <= 0:          # back at its entry end
            if d == S:
                self._merge_into(v, t)
            if v.inside:
                self._stop_arterial(v, t, why)
        if (v.front - OUTSIDE[v.direction]) * SIGN[v.direction] <= 0:
            if v.out_since is None:
                v.out_why = why
            if not line and v.out_since is None:        # its boxes said so for RETREAT_S already
                self._backed_out(v, t)
            elif v.out_since is None:
                # back over its entry line: it keeps the lights gone_s more, as one
                # stray line (A Cross-Line-2 fires for some cars driving in) must not
                # stop a countdown; a message further in means it did not back out
                v.out_since = t
                self.e.event(f"{self._name(v)} backing out of the lane ({why}); lights "
                             f"held {self.s.gone_s:g} s to be sure", "EVENT")
        else:
            v.base = max(self.s.cut_pct + 1, v.base - self.s.score_back)
            self.e.event(f"{self._name(v)} moving backwards ({why}), now at {v.where}", "EVENT")

    # -------------------------------------------------------------- time
    def update(self, t, north_go):
        s = self.s
        self._check_stops(t)
        for v in list(self.vehicles):
            if not v.live:
                if t - v.end_time > LINGER_S and not self._standing(v, t):
                    self.vehicles.remove(v)
                    if v.entered:
                        self.e.health.trip_done(v, self._clean(v))
                continue
            v.zones = {k: last for k, last in v.zones.items() if t - last <= 60}
            if v.in_lane:
                self._retreat(v, t)
                if v.out_since is not None and t - v.out_since >= s.gone_s:
                    self._backed_out(v, t)
            if not v.live:
                continue
            if v.state == "candidate":
                v.score = v.base
                if t - v.seen > s.candidate_s:
                    self.finish(v, t, "cancelled", "no message")
                continue
            if not v.inside:                            # only seen at the mouth, never past the line
                if t - v.seen > s.candidate_s:
                    self.finish(v, t, "cancelled", "left the mouth without entering the lane")
                continue
            if v.partner_n is not None:
                p = next((u for u in self.vehicles if u.vid == v.partner_n), None)
                if (v.front >= 5 or 5 in v.crossed) and p is not None and p.live:
                    # (k) only past B Cross-Line-1 is it surely a southbound car: a northbound car
                    # rolling back sets off A Cross-Line-1 and reaches B Box-1 too (11/24 17:29:02)
                    self.finish(p, t, "cancelled", f"it was southbound car #{v.vid} coming in")
                    p.zones = {}                        # its mouth boxes are the southbound car's
                    v.partner_n = None
                elif p is None or not p.live:
                    if v.front < 5 and 5 not in v.crossed:
                        self.finish(v, t, "cancelled", f"it was northbound car #{v.partner_n} rolling back")
                        v.zones = {}                    # its mouth boxes were the northbound car's
                        continue
                    v.partner_n = None
            if (v.direction == S and not v.parked and v.partner_n is None and v.front <= MOUTH[S]
                    and not any(sp > MOUTH[S] for sp in v.first) and t - v.seen > s.candidate_s):
                # (m) never past the one-car-wide mouth (no B Box-1, no B Cross-Line-1) and
                # quiet: not a car of its own, like a nose-in (the user, 11/24 09:32:50)
                self.finish(v, t, "cancelled", "never got past the HuoShih mouth (no B Box-1 or "
                                               "B Cross-Line-1)")
                continue
            if (v.direction == N and v.back_at is not None and t - v.back_at >= s.gone_s
                    and t - max(v.zones.values(), default=-1e18) >= s.gone_s):
                self.finish(v, t, "ended", f"left at HuoShih again (its boxes quiet {s.gone_s:g} s)")
                continue
            if v.possible_of is not None and v.possible_b and self._possible_b_gone(v, t):
                self.finish(v, t, "cancelled", f"it was {NAME[OTHER[v.direction]]} car "
                                               f"#{v.possible_of} rocking on the B lines")
                continue
            if v.possible_of is not None and not v.possible_b and self._possible_gone(v, t):
                self.finish(v, t, "cancelled", f"it was southbound car #{v.possible_of} rolling "
                                               f"back at the GuiLan exit")
                continue
            if v.direction == N and v.front <= 4 and not north_go:
                v.seen = max(v.seen, t)                 # waits for 0x01: no fade
            quiet = t - v.seen
            if quiet <= s.hold_s:
                v.score = v.base
            elif quiet >= s.fade_to_s:
                self.finish(v, t, "cancelled", f"lost: no message for {s.fade_to_s:.0f} s")
                continue
            else:
                frac = (quiet - s.hold_s) / (s.fade_to_s - s.hold_s)
                v.score = s.cut_pct + max(0.0, v.base - s.cut_pct) * (1 - frac * frac)
            if v.direction == S:
                if self._south_gone(v, t):
                    continue
            elif v.state == "leaving":
                d = v.direction
                if v.exit_time is not None and t - v.exit_time >= s.gone_s:
                    self.finish(v, t, "ended", f"left at {END_NAME[d]} ({EXIT_LINE_NAME[d]}, "
                                               f"{s.gone_s:g} s without {OUTER_BOX_NAME[d]})")
                    continue
                if v.exit_time is None and t - (v.back_at or -1e18) >= s.gone_s and not any(
                        t - last < s.gone_s for k, last in v.zones.items()
                        if not k[1].startswith("CL") and SPOT[k] >= 3):
                    self.finish(v, t, "ended", f"left at HuoShih (A Box-1, its lane boxes quiet "
                                               f"{s.gone_s:g} s)")
                    continue
            if (not v.parked and v.direction == S and v.front == OUTER_BOX[S]
                    and t - v.progress >= s.max_red_exit
                    and t - max(v.zones.get(k, -1e18) for k in GUILAN_OUT) <= s.gone_s):
                # (u) its front is in the GuiLan intersection (C/D/E Box-1 keeps reporting): every
                # direction sees it, so it stops holding 0x02/0x03 sooner (the user, 12/08)
                v.parked = v.parked_exit = True
                v.parked_front = v.front
                self.e.event(f"{self._name(v)} has waited {s.max_red_exit} s at C/D/E Box-1 (front in "
                             f"the GuiLan intersection, seen from every side); it no longer holds "
                             f"the lights", "EVENT")
            if not v.parked and t - v.progress >= s.max_red:
                v.parked = True
                v.parked_front = v.front
                self.e.event(f"{self._name(v)} has not moved for {s.max_red} s at {v.where}; "
                             f"it no longer holds the lights", "WARN")

    def _south_gone(self, v, t):
        """A southbound car has left at GuiLan once it crossed C/D Cross-Line-1 and
        then for gone_s neither moved nor was seen in the exit (C/D/E Box-2, or its own
        B Box-2: it may have been given a crossing that was the car ahead of it): it
        may stand on C/D/E Box-1, or roll back into the exit, first.  C/D/E Box-1
        alone is not enough: it also sees GuiLan traffic and cars coming in (10/27
        10:17:48, 10/30 15:18:55) - unless the car had crossed C/D Cross-Line-1 before
        it rolled back over Cross-Line-2: then it was at the line, and C/D/E Box-1 after
        it is the car going out again without the line firing twice (10/29 14:28:48)."""
        crossed_before = v.before_back is not None and v.before_back[0] is not None
        s = self.s
        no_line = False
        if v.exit_time is None and not (crossed_before and v.outer_time is not None):
            # reached C/D/E Box-1 but no C/D Cross-Line-1: gone once Box-1 is quiet too
            box2_first = v.first.get(SPOT[GUILAN_EXIT[0]])
            if (v.outer_time is None or box2_first is None or box2_first > v.outer_time
                    or t - max(self.last.get(k, -1e18) for k in GUILAN_OUT) < s.gone_s):
                return False                            # it must have reached C/D/E Box-2 first
            no_line = True
        box2 = [last for k, last in v.zones.items() if not k[1].startswith("CL") and SPOT[k] <= 7]
        box2 += [o[0] for o in self.orphans if SPOT[o[1]] in (6, 7)]
        box2 += [last for u in self.vehicles if u.possible_of == v.vid
                 for k, last in u.zones.items() if k in GUILAN_EXIT]
        if t - v.moved < s.gone_s or t - max(box2, default=-1e18) < s.gone_s:
            return False
        how = ("C/D Cross-Line-1" if v.exit_time is not None else "C/D Cross-Line-1 earlier") + (
            " and C/D/E Box-1" if v.outer_time is not None else "")
        if no_line:
            how = f"C/D/E Box-1, no C/D Cross-Line-1; C/D/E Box-1 quiet {s.gone_s:g} s"
        self.finish(v, t, "ended", f"left at GuiLan ({how}; no movement and nothing at "
                                   f"C/D/E Box-2 for {s.gone_s:g} s)")
        return True

    def _possible_gone(self, v, t):
        """A possible northbound car (see _line) was the southbound car rolling back:
        that car went out again (or has gone) and nothing is at C/D/E Box-2 any more,
        with nothing further in the lane on the way (that would have confirmed it)."""
        p = next((u for u in self.vehicles if u.vid == v.possible_of), None)
        out_again = p is None or not p.live or p.exit_time is not None or p.outer_time is not None
        exit_quiet = t - max(self.last.get(k, -1e18) for k in GUILAN_EXIT) >= self.s.gone_s
        return out_again and exit_quiet and t - v.born >= self.s.gone_s

    def _possible_b_gone(self, v, t):
        """(w) A possible car made at a B Cross-Line was the car of the other direction rocking
        over it: that car went on its way (a northbound car into the HuoShih mouth, a southbound
        car past B Box-2, or it has gone), nothing reported ahead of the possible car for gone_s
        (B Box-2 and C/D/E Box-2 for a southbound one, B Box-1 and B Box-0 for a northbound
        one), and the possible car itself got no further than the line."""
        p = next((u for u in self.vehicles if u.vid == v.possible_of), None)
        if v.direction == S:
            went_on = p is None or not p.live or p.front <= MOUTH[S]
            ahead = [("B", "B2")] + GUILAN_EXIT
        else:
            went_on = p is None or not p.live or p.front >= 6
            ahead = [("B", "B1"), ("B", "B0")]
        quiet = t - max(self.last.get(k, -1e18) for k in ahead) >= self.s.gone_s
        return went_on and quiet and t - v.born >= self.s.gone_s

    def _merge_into(self, x, t):
        """Southbound car x backs into the one-car-wide HuoShih mouth.  A newer
        southbound car seen only in the mouth since x went deeper in was x itself:
        its rear, or a line it set off while reversing (no second car can get into
        the mouth behind a car that is backing out of it)."""
        deep = min((tt for sp, tt in x.first.items() if sp > MOUTH[S]), default=None)
        if deep is None:
            return
        for y in list(self.vehicles):
            if y is x or y.direction != S or not y.live:
                continue
            spots = [SPOT[k] for k in y.visited if k in SPOT]
            mouth = [tt for tt, lab in y.path
                     if 1 <= LABEL_SPOT.get(lab.split(" (")[0], -1) <= MOUTH[S]]
            if (not spots or max(spots) > MOUTH[S] or y.front > MOUTH[S]
                    or not mouth or min(mouth) < deep):
                continue
            x.visited |= y.visited
            x.path = sorted(x.path + y.path, key=lambda p: p[0])
            for k, last in y.zones.items():
                x.zones[k] = max(last, x.zones.get(k, last))
            for sp, c in y.crossed_back.items():
                x.crossed_back.setdefault(sp, c)
            x.seen = max(x.seen, y.seen)
            if y.out_since is not None:                 # it crossed A Cross-Line-2 backwards
                x.front = min(x.front, y.front)
                if x.out_since is None:
                    x.out_since, x.out_why = y.out_since, y.out_why
            self.vehicles.remove(y)
            stop = self.stops.pop(y.vid, None)
            if stop is not None and x.vid not in self.stops:
                stop.car = x
                self.stops[x.vid] = stop
            self.e.event(f"Southbound car #{y.vid} was #{x.vid} backing up in the mouth "
                         f"(one car wide); merged", "EVENT")

    def _stop_arterial(self, v, t, why):
        """A car that had been in the lane backs out of its entry end: if the
        setting asks for it, hold the arterial it backs into red until it is seen
        outside (southbound at HuoShih: 0x00, with 0x01 kept red; northbound at
        GuiLan: 0x02/0x03)."""
        s = self.s
        if s.backing_stop != "On" or v.vid in self.stops or v.possible_of is not None:
            return
        countdown = max(s.z1, s.z2) if v.direction == S else max(s.x1, s.x2)
        stop = self.stops[v.vid] = ArterialStop(v, t, t + countdown + 1, why)
        if (v.front - MOUTH[v.direction]) * SIGN[v.direction] <= 0:
            stop.mouth_at = t
        light = "0x00 turns red (0x01 stays red)" if v.direction == S else "0x02/0x03 turn red"
        self.e.event(f"{self._name(v)} backing out at {BACK_END[v.direction]} ({why}): {light} "
                     f"for it", "EVENT")

    def _check_stops(self, t):
        """Release the arterial held for a car backing out, once its countdown has
        turned red.  HuoShih (0x00): backing_clear_s after F Box-0 first reports
        once the stop has begun, or at once when F Box-1 / F Box-2 does.  GuiLan
        (0x02/0x03): once C/D/E Box-1 has reported since the stop began and then
        stayed quiet for backing_clear_s: the car has reached the middle of the
        intersection, where everyone sees it (other cars in Box-1 can only make
        the stop longer, never shorter)."""
        s = self.s
        for vid, stop in list(self.stops.items()):
            v, d = stop.car, stop.car.direction
            if stop.mouth_at is None and (v.front - MOUTH[d]) * SIGN[d] <= 0:
                stop.mouth_at = t
            since = stop.mouth_at if stop.mouth_at is not None else 1e18
            backup = None
            if d == S:
                if stop.out_seen is None and self.last.get(HUOSHIH_OUT, -1e18) >= since:
                    stop.out_seen = self.last[HUOSHIH_OUT]
                backup = next((k for k in HUOSHIH_OUT_BACKUP
                               if self.last.get(k, -1e18) >= since), None)
            else:
                box1 = max(self.last.get(k, -1e18) for k in GUILAN_OUT)
                if box1 >= since:
                    stop.out_seen = box1                # the last Box-1 report so far
            if t - stop.start >= s.max_red:
                why, level = f"still not seen outside after {s.max_red} s", "WARN"
            elif t < stop.hold_until:
                continue
            elif (v.front - MOUTH[d]) * SIGN[d] > 0 and v.live and v.progress > stop.start:
                why, level = "it drives into the lane again", "EVENT"
            elif backup is not None:
                why, level = f"seen outside at {label(backup)}", "EVENT"
            elif (d == N and stop.out_seen is not None
                  and t - max(self.last.get(k, -1e18) for k in GUILAN_EXIT) >= s.backing_clear_s):
                why, level = (f"at C/D/E Box-1, C/D/E Box-2 quiet for {s.backing_clear_s:g} s"), "EVENT"
            elif stop.out_seen is not None:
                if t < stop.out_seen + s.backing_clear_s:
                    continue
                why, level = (f"{label(HUOSHIH_OUT)} {s.backing_clear_s:g} s ago" if d == S else
                              f"C/D/E Box-1 quiet for {s.backing_clear_s:g} s"), "EVENT"
            elif not v.live:
                why, level = "no longer seen", "EVENT"
            else:
                continue
            del self.stops[vid]
            light = "0x00" if d == S else "0x02/0x03"
            self.e.event(f"{self._name(v)} backing out at {BACK_END[d]}: {why}; {light} "
                         f"released", level)
            if (d == N and "C/D/E Box-1" in why and v.in_lane
                    and (v.front - MOUTH[N]) * SIGN[N] <= 0
                    and t - max(self.last.get(k, -1e18) for k in GUILAN_EXIT) >= s.gone_s
                    and not any(c[0] >= stop.start for c in v.crossed.values())
                    and not any(last >= stop.start for k, last in v.zones.items()
                                if not k[1].startswith("CL") and (SPOT[k] - MOUTH[N]) * SIGN[N] > 0)):
                # (a) its GuiLan stop ended because it reached C/D/E Box-1, C/D/E Box-2 is quiet
                # too, and it neither crossed a line in its direction nor reported further in
                # since the stop began: the car itself has gone too (11/23 11:21:47, 11:22:32;
                # not 11/20 13:08:26: back in over D Cross-Line-2; not 14:12:17: in C/D Box-2)
                v.out_why = f"its GuiLan stop ended: {why}"
                self._backed_out(v, t)
            if (d == S and v.live and v.in_lane and why.startswith(("seen outside", label(HUOSHIH_OUT)))
                    and (v.front - MOUTH[S]) * SIGN[S] <= 0
                    and t - max(self.last.get(k, -1e18) for k in HUOSHIH_MOUTH[1:]) >= s.gone_s
                    and not any(last >= stop.start for k, last in v.zones.items()
                                if (SPOT[k] - MOUTH[S]) * SIGN[S] > 0
                                or LINE_MOVES.get(k[1]) == S)):
                # (t) the same at HuoShih: its stop ended because it was seen outside (F Box-0 /
                # F Box-1 / F Box-2), A Box-2/B Box-0 are quiet, and it neither crossed a line
                # inwards nor reported past the mouth since the stop began: the car has gone
                # too (12/05 14:58:03: B Box-0 in the second of its A Cross-Line-2 kept it in)
                v.out_why = f"its HuoShih stop ended: {why}"
                self._backed_out(v, t)

    def _backed_out(self, v, t):
        v.state, v.backing, v.parked, v.inside = "candidate", False, False, False
        v.out_since = None
        v.base = min(v.base, self.s.score_active - self.s.score_box)
        v.zones = {k: last for k, last in v.zones.items()
                   if (SPOT[k] - OUTSIDE[v.direction]) * SIGN[v.direction] <= 0}
        self.e.event(f"{self._name(v)} backed out of the lane ({v.out_why}); it no "
                     f"longer holds the lights", "EVENT")

    def _retreat(self, v, t):
        """Front box quiet while a box behind it keeps reporting: moved back."""
        if not v.zones or t - v.progress < RETREAT_S:
            return
        sign = SIGN[v.direction]
        boxes = {k: last for k, last in v.zones.items() if not k[1].startswith("CL")}
        live = {k: last for k, last in boxes.items() if t - last <= self.s.occupied_s}
        if not live:
            return
        here = max((SPOT[k] for k in live), key=lambda p: p * sign)
        top = max((SPOT[k] for k in boxes), key=lambda p: p * sign)
        if (here - top) * sign >= 0 or (v.front - top) * sign > 0:
            return                                      # still at its furthest box, or past it on a line
        if any(t - last < RETREAT_S for k, last in boxes.items() if SPOT[k] == top):
            return
        v.backing = True
        if v.direction == S and v.front > EXIT_LINE[S] and here == SPOT[GUILAN_EXIT[0]]:
            v.exit_back_at = t                          # from C/D/E Box-1 back into the exit
        v.front, v.moved = here, t
        self._rolled_back(v)                            # box by box: its crossing still counts
        v.crossed = {k: c for k, c in v.crossed.items() if (k - here) * sign < 0}
        v.zones = {k: last for k, last in v.zones.items() if (SPOT[k] - here) * sign <= 0}
        v.path.append((t, f"back to {SPOT_NAMES[here]}"))
        self._moved_back(v, t, f"{SPOT_NAMES[top]} quiet, {SPOT_NAMES[here]} still busy")

    def finish(self, v, t, state, reason):
        v.state, v.end_time, v.end_reason = state, t, reason
        if v.entered:
            self.active_spans.append((v.active_since, t))
            self.active_spans = [sp for sp in self.active_spans if t - sp[1] < 600]
            self.done.append(v)
            del self.done[:-self.keep_done]
            level = "EVENT" if state == "ended" else "WARN"
            self.e.event(f"{self._name(v)} {'ended' if state == 'ended' else 'cancelled'}: "
                         f"{reason}", level)
        else:
            self.e.trace(f"#{v.vid} candidate dropped: {reason}")

    def _clean(self, v):
        """No other car held the lights during this car's trip."""
        a, b = v.born - 2, v.end_time + 2
        others = [sp for sp in self.active_spans if not (sp[0] == v.active_since
                                                          and sp[1] == v.end_time)]
        return v.state == "ended" and not any(s0 < b and s1 > a for s0, s1 in others) and not any(
            u is not v and u.entered and u.live for u in self.vehicles)

    def _name(self, v):
        return f"{NAME[v.direction].capitalize()} car #{v.vid}"

    def demand(self):
        """(a southbound car holds 0x02/0x03, a northbound car holds 0x00/0x01,
        0x00 held red for a southbound car backing out, 0x02/0x03 held red for a
        northbound car backing out)"""
        stops = [stop.car.direction for stop in self.stops.values()]
        return (any(v.holding and v.direction == S for v in self.vehicles),
                any(v.holding and v.direction == N for v in self.vehicles),
                S in stops, N in stops)

    def recent(self, keys, t, window):
        return any(t - self.last.get(k, -1e18) <= window for k in keys)


# ------------------------------------------------------------ camera health

class Health:
    def __init__(self, engine):
        self.e = engine
        self.misses = Counter()             # check -> misses in a row
        self.hits = Counter()               # check -> hits in a row while suspect
        self.suspect = {}                   # check -> time it became suspect
        self.trips = 0

    @staticmethod
    def check_label(check):
        if isinstance(check, frozenset):
            return "/".join(sorted(c for c, _ in check)) + " Box-2"
        return label(check)

    def trip_done(self, v, clean):
        if not clean or v.state != "ended":
            return
        self.trips += 1
        s = self.e.settings
        for check in HEALTH_ROUTE[v.direction]:
            zones = check if isinstance(check, frozenset) else {check}
            name = self.check_label(check)
            if zones & v.visited:
                self.misses[check] = 0
                if check in self.suspect:
                    self.hits[check] += 1
                    if self.hits[check] >= s.recover_hits:
                        del self.suspect[check]
                        self.e.event(f"{name} works again ({s.recover_hits} cars in a row)", "INFO")
            else:
                self.hits[check] = 0
                self.misses[check] += 1
                if self.misses[check] >= s.suspect_misses and check not in self.suspect:
                    self.suspect[check] = self.e.now
                    self.e.event(f"{name} suspect: missed {self.misses[check]} "
                                 f"{NAME[v.direction]} cars in a row", "WARN")

    def suspect_zones(self, cam):
        return [self.check_label(c) for c in self.suspect
                if (c[0] == cam if not isinstance(c, frozenset) else cam in {k[0] for k in c})]

    def south_blind(self, offline):
        """Neither camera A nor camera B can see a southbound car come in."""
        def failing(cam):
            return cam in offline or all(z in self.suspect for z in SOUTH_ENTRY[cam])
        return failing("A") and failing("B")


# ------------------------------------------------------------------ lights

class LightGroup:
    """Addresses that always show the same light."""
    def __init__(self, label_, addresses, traffic, adjust_name):
        self.label, self.addresses, self.traffic, self.adjust_name = (
            label_, addresses, traffic, adjust_name)


GROUPS = [LightGroup("0x00", (0,), ("red", "green"), "adjust_00"),
          LightGroup("0x01", (1,), ("green", "red"), "adjust_01"),
          LightGroup("0x02-03", (2, 3), ("green", "red"), "adjust_23")]
QUANTITY = 4


def fixed_program(s):
    """The V22 cycle CLEARANCE_1 -> TRAFFIC -> ADJUST -> CLEARANCE_2 -> TRAFFIC as one
    settings list per second; every light counts down the seconds left in its colour."""
    seconds = (s.clearance_1, s.traffic, s.adjust, s.clearance_2, s.traffic)
    per_address = [None] * QUANTITY
    for g in GROUPS:
        colors = ("red", g.traffic[0], getattr(s, g.adjust_name), "red", g.traffic[1])
        flat = [c for n, c in zip(seconds, colors) for _ in range(n)]
        cycle = []
        for i, c in enumerate(flat):
            left = 1
            while left < len(flat) and flat[(i + left) % len(flat)] == c:
                left += 1
            cycle.append((c, left))
        for a in g.addresses:
            per_address[a] = cycle
    return [[per_address[a][i] for a in range(QUANTITY)] for i in range(sum(seconds))]


class Lights:
    """The two state machines (south = 0x02/0x03, north = 0x00 + 0x01) and the
    fixed-cycle fallback.  A smart-control state holds its deadline (absolute
    time), so a countdown lasts exactly its seconds and a light changes exactly
    at its deadline, however the packets fall: step() may run at any moment (a
    packet every second, one at once when a car starts or stops holding the
    lights, one at every deadline).  The fixed cycle moves once a second."""

    TRANSITION = 3              # green countdown before the fixed cycle takes over

    def __init__(self, engine):
        self.e = engine
        self.south = ("idle", None)     # idle | count | hold | clear, deadline
        self.north = ("idle", None)     # idle | count | allred | go | end | clear, deadline
        self.mode = "smart"             # smart | to_fixed | fixed
        self.program, self.second = None, 0
        self.transition = None
        self.shown = None               # settings of the last packet
        self.red_since = {S: None, N: None}
        self.hold_00 = False            # 0x00 held red for a southbound car backing out
        self.north_went_go = False      # 0x01 has been green since 0x00 turned red
        self.north_had_car = False      # a northbound car held 0x00 since it turned red

    @property
    def north_go(self):
        return self.mode == "smart" and self.north[0] in ("go", "end")

    def next_deadline(self):
        """When the smart lights change next by themselves (None = not by time)."""
        if self.mode != "smart":
            return None
        dues = [u for _, u in (self.south, self.north) if u is not None and u > self.e.now]
        return min(dues, default=None)

    def step(self, south_demand, north_demand, x, z, fixed, extra=False, hold_00=False):
        s = self.e.settings
        if extra and self.mode != "smart":
            return self.shown                           # the fixed cycle only moves once a second
        if self.mode == "smart" and fixed:
            self._start_transition()
        if self.mode == "to_fixed":
            out = self._transition_step()
        elif self.mode == "fixed":
            if not fixed and self.second == s.clearance_1 and self.program:
                self._back_to_smart(south_demand, north_demand)
                out = self._smart_step(south_demand, north_demand, x, z, fresh=True, hold=hold_00)
            else:
                if self.second == 0:
                    self.program = fixed_program(s)     # settings changes apply per cycle
                out = self.program[self.second]
                self.second = (self.second + 1) % len(self.program)
        else:
            out = self._smart_step(south_demand, north_demand, x, z, hold=hold_00)
        self.shown = out
        return out

    # ------------------------------------------------------------ smart
    def _smart_step(self, sd, nd, x, z, fresh=False, hold=False):
        s, now = self.e.settings, self.e.now
        blank = s.blank_number
        old_south, old_north = self.south, self.north
        self.hold_00 = hold
        if not fresh:
            self.south = self._south(sd, x, now)
            self.north = self._north(nd, z, now, hold)

        def left(until):                                # whole seconds still to show
            return max(1, math.ceil(until - now - 1e-6))

        st, until = self.south
        south = (("green", left(until)) if st == "count" else
                 ("green", blank) if st == "idle" else ("red", blank))
        nt, until = self.north
        a00 = (("green", left(until)) if nt == "count" else
               ("green", blank) if nt == "idle" else ("red", blank))
        a01 = (("green", left(until)) if nt == "end" else
               ("green", blank) if nt == "go" else ("red", blank))
        self._explain(old_south, old_north, x, z)
        return [a00, a01, south, south]

    def _south(self, demand, x, now):
        s = self.e.settings
        st, until = self.south
        for _ in range(6):                              # a late step may pass several deadlines
            before = (st, until)
            due = until is not None and now >= until
            if st == "idle":
                if demand:
                    st, until = ("count", now + x) if x > 0 else ("hold", None)
            elif st == "count":
                if not demand:
                    st, until = "idle", None
                elif due:
                    st, until = "hold", None
            elif st == "hold":
                if not demand:
                    st, until = ("clear", now + s.y) if s.y > 0 else ("idle", None)
            elif st == "clear":
                if demand:
                    st, until = "hold", None
                elif due:
                    st, until = "idle", None
            if (st, until) == before:
                break
        return st, until

    def _north(self, demand, z, now, hold=False):
        """demand: a northbound car wants 0x00 red then 0x01 green.  hold: a
        southbound car backs out at HuoShih: 0x00 red, and 0x01 stays red."""
        s = self.e.settings
        want_red, want_go = demand or hold, demand and not hold

        def allred(start):
            return ("allred", start + s.w) if s.w > 0 or not want_go else ("go", None)

        def clear(start):
            # 0x00 stays red v s after 0x01 was green, u + v s after a northbound car
            # that left before 0x01 turned green (a fast car, 10/27 11:44:36), and
            # not at all after a stop for a car backing out
            pause = s.v if self.north_went_go else (s.u + s.v if self.north_had_car else 0)
            return ("clear", start + pause) if pause > 0 else ("idle", None)

        st, until = self.north
        for _ in range(8):
            before = (st, until)
            due = until is not None and now >= until
            if st == "idle":
                if want_red:
                    st, until = ("count", now + z) if z > 0 else allred(now)
            elif st == "count":
                if not want_red:
                    st, until = "idle", None
                elif due:
                    st, until = allred(until)
            elif st == "allred":
                if not want_red:
                    st, until = clear(now)
                elif due and want_go:
                    st, until = "go", None
            elif st == "go":
                if not want_go:
                    st, until = ("end", now + s.u) if s.u > 0 else (
                        allred(now) if want_red else clear(now))
            elif st == "end":
                if want_go:
                    st, until = "go", None
                elif due:
                    st, until = allred(until) if want_red else clear(until)
            elif st == "clear":
                if want_red:
                    st, until = allred(now)
                elif due:
                    st, until = "idle", None
            if st == "go":
                self.north_went_go = True
            elif st == "idle":
                self.north_went_go = self.north_had_car = False
            if demand and st != "idle":
                self.north_had_car = True
            if (st, until) == before:
                break
        return st, until

    def _explain(self, old_south, old_north, x, z):
        """Log every change of state, with the reason."""
        e, s = self.e, self.e.settings
        st = self.south[0]
        if st != old_south[0]:
            text = {"count": f"0x02/0x03 green countdown {x} s ({'car on GuiLan arterial' if x == s.x1 else 'GuiLan arterial empty'}) "
                             f"for {e.holders(S)}",
                    "hold": f"0x02/0x03 red for {e.holders(S)}",
                    "clear": f"0x02/0x03 stay red {s.y} s more: no southbound car left",
                    "idle": "0x02/0x03 green"}[st]
            if st == "idle" and old_south[0] == "count":
                text = "0x02/0x03 countdown stopped, green again: the southbound car is gone"
            e.event(text, "LIGHT")
        nt = self.north[0]
        if nt != old_north[0]:
            text = {"count": f"0x00 green countdown {z} s ({'car on HuoShih arterial' if z == s.z1 else 'HuoShih arterial empty'}) "
                             f"for {e.holders(N)}",
                    "allred": (f"0x00 red for {e.holders(N)}; 0x01 stays red" if self.hold_00
                               else f"0x00 red, 0x01 green in {s.w} s"),
                    "go": f"0x01 green for {e.holders(N)}",
                    "end": f"0x01 green countdown {s.u} s: no northbound car left",
                    "clear": f"0x01 red, 0x00 green in {max(0, round((self.north[1] or e.now) - e.now))} s",
                    "idle": "0x00 green, 0x01 red"}[nt]
            if nt == "idle" and old_north[0] == "count":
                text = "0x00 countdown stopped, green again: the northbound car is gone"
            if nt == "go" and old_north[0] == "end":
                text = f"0x01 green again for {e.holders(N)}"
            e.event(text, "LIGHT")
        for d, red in ((S, st in ("hold", "clear")), (N, nt not in ("idle", "count"))):
            if red and self.red_since[d] is None:
                self.red_since[d] = e.now
            elif not red:
                self.red_since[d] = None

    # ------------------------------------------------------------ fixed
    def _start_transition(self):
        """Count every green down, then all red, then the fixed cycle."""
        self.mode = "to_fixed"
        shown = self.shown or [("green", 0), ("red", 0), ("green", 0), ("green", 0)]
        self.transition = []
        for color, number in shown:
            if color == "green":
                left = number if 0 < number < self.TRANSITION else self.TRANSITION
                self.transition.append(left)
            else:
                self.transition.append(0)
        self.e.event(f"Switching to the fixed cycle (V22): {self.e.fixed_reason}", "WARN")

    def _transition_step(self):
        blank = self.e.settings.blank_number
        if not any(self.transition):
            self.mode, self.second = "fixed", 0
            self.program = fixed_program(self.e.settings)
            self.south, self.north = ("hold", None), ("allred", None)
            out = self.program[0]
            self.second = 1 % len(self.program)
            return out
        out = []
        for i, left in enumerate(self.transition):
            out.append(("green", left) if left else ("red", blank))
            self.transition[i] = max(0, left - 1)
        return out

    def _back_to_smart(self, sd, nd):
        """After the fixed cycle's all-red CLEARANCE_1: every light has been red."""
        self.mode, self.program, self.second = "smart", None, 0
        self.south = ("hold", None) if sd else ("idle", None)
        self.north = ("go", None) if nd else ("idle", None)
        self.north_went_go = self.north_had_car = bool(nd)
        self.e.event("Back to smart control after the all-red clearance", "INFO")


# ------------------------------------------------------------------ engine

class Engine:
    """One object per program: feed it messages and call tick() once a second."""

    def __init__(self, settings=None, log=None, tracing=False):
        self.settings = settings or Settings()
        self.log = log or (lambda msg, level="INFO": None)
        self.tracing = tracing
        self.now = 0.0
        self.tracker = Tracker(self)
        self.health = Health(self)
        self.lights = Lights(self)
        self.counts = Counter()                 # (camera, zone) -> messages
        self.last_cam = {}                      # camera -> time of its last message
        self.started = None
        self.unknown = set()
        self.forced_fixed = False               # operator chose the fixed cycle
        self.last_demand = (False,) * 4         # Tracker.demand() at the last packet
        self.fixed_reason = ""
        self.silent_from = None                 # last message before the silence alarm fired

    # ------------------------------------------------------------ input
    def message(self, t, cam, zone):
        """One camera message, timed by this PC (seconds, any steady clock)."""
        self.now = max(self.now, t)
        if self.started is None:
            self.started = t
        key = (cam, zone)
        self.counts[key] += 1
        self.last_cam[cam] = t
        self.tracker.message(t, key)

    def unknown_zone(self, key):
        if key not in self.unknown:
            self.unknown.add(key)
            self.event(f"Message {label(key)} is not part of the B3 setup; ignored", "WARN")

    # ------------------------------------------------------------- tick
    def demand_changed(self):
        """A car started or stopped holding the lights since the last packet."""
        return self.tracker.demand() != self.last_demand

    def next_deadline(self):
        """Time of the next light change that is due by the clock alone."""
        return self.lights.next_deadline()

    def tick(self, t, wall, offline=frozenset(), server_ok=True, extra=False):
        """Advance to time t (wall = local time, for quiet hours) and return the
        packet settings: [(colour, number)] for 0x00, 0x01, 0x02, 0x03.
        extra=True is a packet between the once-a-second ones (a car started or
        stopped holding the lights, or a deadline): smart lights change at once,
        the fixed cycle does not move."""
        self.now = max(self.now, t)
        if self.started is None:
            self.started = t
        s = self.settings
        self.tracker.update(t, self.lights.north_go)
        sd, nd, stop_00, stop_23 = self.last_demand = self.tracker.demand()
        x = s.x1 if self.tracker.recent(GUILAN_ARTERIAL, t, s.x_window) else s.x2
        z = s.z1 if self.tracker.recent(HUOSHIH_ARTERIAL, t, s.z_window) else s.z2
        reason = self._fixed_reason(t, wall, offline, server_ok)
        if reason != self.fixed_reason:
            if reason:
                self.fixed_reason = reason
            elif self.lights.mode != "smart":
                self.event(f"Safe again ({self.fixed_reason} is over); smart control "
                           f"returns after the next all-red clearance", "INFO")
                self.fixed_reason = ""
            else:
                self.fixed_reason = ""
        return self.lights.step(sd or stop_23, nd, x, z, bool(self.fixed_reason), extra=extra,
                                hold_00=stop_00)

    def _fixed_reason(self, t, wall, offline, server_ok):
        s = self.settings
        if self.forced_fixed:
            return "chosen by the operator"
        if not server_ok:
            return "the HTTP server for the cameras is not running"
        if self.health.south_blind(offline):
            return "cameras A and B both fail: a southbound car could enter unseen"
        quiet = (wall.hour >= s.quiet_from or wall.hour < s.quiet_to) if s.quiet_from > s.quiet_to \
            else s.quiet_from <= wall.hour < s.quiet_to
        last = max(self.last_cam.values(), default=self.started)
        silent = t - last
        if s.quiet_from != s.quiet_to:                  # only count the silence since the quiet hours ended
            day = wall.replace(hour=s.quiet_to, minute=0, second=0, microsecond=0)
            silent = min(silent, (wall - day).total_seconds() % 86400)
        if (not quiet and silent >= s.silent_alarm_min * 60) or self.silent_from == last:
            self.silent_from = last                     # quiet hours do not end it: only a message
            return f"no camera has sent anything for {s.silent_alarm_min} min"
        self.silent_from = None
        return ""

    # ----------------------------------------------------------- output
    def event(self, msg, level="EVENT"):
        self.log(msg, level)

    def trace(self, msg):
        if self.tracing:
            self.log(msg, "TRACE")

    def holders(self, direction):
        """Cars the lights of that direction are red or counting down for."""
        cars = [f"#{v.vid} at {v.where}" for v in self.tracker.vehicles
                if v.holding and v.direction == direction]
        cars += [f"#{stop.car.vid} backing out at {BACK_END[stop.car.direction]}"
                 for stop in self.tracker.stops.values() if stop.car.direction != direction]
        return ", ".join(cars) if cars else "no car"

    def camera_status(self, offline=frozenset()):
        """{camera: (status, detail)}; status OK / SUSPECT / OFFLINE."""
        out = {}
        for cam in CAMERAS:
            zones = self.health.suspect_zones(cam)
            if cam in offline:
                out[cam] = ("OFFLINE", "no answer to ping")
            elif zones:
                out[cam] = ("SUSPECT", ", ".join(zones))
            else:
                out[cam] = ("OK", "")
        return out

    def vehicles_view(self):
        """Live cars for the screen: newest first."""
        rows = []
        for v in sorted(self.tracker.vehicles, key=lambda v: -v.vid):
            if not v.live:
                continue
            state = v.state + (", parked" if v.parked else "") + (", backing" if v.backing else "")
            rows.append({"id": v.vid, "dir": NAME[v.direction], "score": v.score,
                         "where": v.where, "state": state, "age": self.now - v.born,
                         "quiet": self.now - v.seen, "holding": v.holding})
        return rows


# ------------------------------------------------------------------ replay

MONTHS = {m: i for i, m in enumerate(
    ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"], 1)}
BODY_RE = re.compile(r"\[Received POST text\]:\s*(\S.*?)\s*$")
REQ_RE = re.compile(r'(\d+\.\d+\.\d+\.\d+) - - \[(\d{1,2})/([A-Za-z]{3})/(\d{4}) '
                    r'(\d{2}):(\d{2}):(\d{2})\] "POST /([^ "]+) HTTP')


def read_log(path):
    """[(t, camera, zone)] from a log written by HTTP_Server.py or by the smart
    program (UTF-16 or UTF-8).  The n-th message text pairs with the n-th
    request line; t counts seconds of the log's own clock."""
    raw = Path(path).read_bytes()
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
        text = raw.decode("utf-16")
    elif raw[:2000].count(b"\x00") > 200:
        text = raw.decode("utf-16-le", "replace")
    else:
        text = raw.decode("utf-8-sig", "replace")
    bodies, reqs = [], []
    ip_cam = {ip: cam for cam, ip in CAMERAS.items()}
    for line in text.splitlines():
        m = BODY_RE.search(line)
        if m:
            bodies.append(zone_of_text(m.group(1)))
            continue
        m = REQ_RE.search(line)
        if m:
            ip, d, mon, y, hh, mm, ss, p = m.groups()
            t = calendar.timegm((int(y), MONTHS[mon], int(d), int(hh), int(mm), int(ss)))
            cam = ip_cam.get(ip) or (re.search(r"IP-CAM-([A-Z])", p) or [None, None])[1]
            reqs.append((t, cam))
    return [(t, cam, z) for (t, cam), z in zip(reqs, bodies) if cam and z]


def clock(t):
    return datetime.fromtimestamp(t, timezone.utc).strftime("%H:%M:%S")


def replay(path, settings=None, trace=None, out=sys.stdout):
    """Run a recorded log through the engine, one tick per second, and print the
    light changes, every car and the safety checks."""
    msgs = read_log(path)
    if not msgs:
        print("No messages found.", file=out)
        return None
    lines = []
    lo, hi = trace or (None, None)
    eng = None

    def log(msg, level="INFO"):
        if level == "TRACE" and not (lo is not None and lo <= eng.now % 86400 <= hi):
            return
        lines.append((eng.now, level, msg))

    eng = Engine(settings, log, tracing=trace is not None)
    first, last = int(msgs[0][0]), int(msgs[-1][0]) + 30
    timeline = []                   # (second, settings)
    i = 0
    for sec in range(first, last + 1):
        k = 0
        while i < len(msgs) and msgs[i][0] <= sec:
            t, cam, zone = msgs[i]
            eng.message(sec + 0.01 * min(k, 90), cam, zone)
            if trace is not None and lo <= sec % 86400 <= hi:
                lines.append((sec + 0.01 * k, "RX", label((cam, zone))))
            i += 1
            k += 1
        wall = datetime.fromtimestamp(sec, timezone.utc).replace(tzinfo=None)
        timeline.append((sec, eng.tick(sec + 0.995, wall)))
    report(eng, msgs, lines, timeline, out)
    return eng, lines, timeline


def _red_since(timeline, sec, addr):
    """First second of the red run that covers second sec (None if green then)."""
    colors = {t: st[addr][0] for t, st in timeline}
    if colors.get(sec) != "red":
        return None
    while colors.get(sec - 1) == "red":
        sec -= 1
    return sec


def safety(eng, timeline):
    """Per-car safety numbers from a replay.  The packet sent at the end of
    second k is what the lights show during second k + 1."""
    shown = {sec + 1: st for sec, st in timeline}
    rows = []
    for v in eng.tracker.done:
        row = {"car": v, "danger": False, "note": ""}
        if v.direction == S:
            out_t = v.first.get(8) or v.first.get(9)
            if out_t is None:
                row["note"] = f"did not reach GuiLan ({v.end_reason})"
            else:
                sec = int(out_t)
                st = shown.get(sec)
                red = _red_since(timeline, sec - 1, 2) if st else None
                if red is None:
                    row["danger"] = True
                    row["note"] = "0x02/0x03 GREEN when it left the lane at GuiLan"
                else:
                    row["margin"] = out_t - (red + 1)
                    row["note"] = f"0x02/0x03 red {row['margin']:.0f} s before it left the lane"
        else:
            mouth = min((t for sp, t in v.first.items() if sp <= 3), default=None)
            if mouth is None:
                row["note"] = f"did not reach HuoShih ({v.end_reason})"
            else:
                sec = int(mouth)
                go = next((k for k in range(int(v.active_since), sec + 60)
                           if shown.get(k, [None, ("red",)])[1][0] == "green"), None)
                if go is None:
                    row["note"] = "0x01 not green within 60 s"
                else:
                    row["wait"] = go - mouth
                    row["note"] = (f"0x01 green {row['wait']:.0f} s after it reached the mouth"
                                   if row["wait"] > 0 else
                                   f"0x01 green {-row['wait']:.0f} s before it reached the mouth")
            if v.active_since is not None:
                red = next((k for k in range(int(v.active_since), int(v.active_since) + 60)
                            if shown.get(k, [("green",)])[0][0] == "red"), None)
                if red is not None:
                    row["red00"] = red - v.active_since
        rows.append(row)
    return rows


def report(eng, msgs, lines, timeline, out):
    p = lambda *a: print(*a, file=out)        # noqa: E731
    p(f"# Replay: {len(msgs)} messages, {clock(msgs[0][0])} to {clock(msgs[-1][0])}\n")
    rows = safety(eng, timeline)
    cars = [r["car"] for r in rows]
    p("## Summary\n")
    for d in (S, N):
        mine = [r for r in rows if r["car"].direction == d]
        ended = [r for r in mine if r["car"].state == "ended"]
        margins = sorted(r["margin"] for r in mine if "margin" in r)
        p(f"- {NAME[d].capitalize()} cars in the lane: {len(mine)}; ended normally {len(ended)}; "
          f"cancelled {len(mine) - len(ended)}")
        if margins:
            p(f"  - 0x02/0x03 red before the car left at GuiLan: min {margins[0]:.0f} s, "
              f"median {margins[len(margins) // 2]:.0f} s, max {margins[-1]:.0f} s")
        if d == N:
            waits = sorted(r["wait"] for r in mine if r.get("wait") is not None)
            reds = sorted(r["red00"] for r in mine if r.get("red00") is not None)
            if reds:
                p(f"  - 0x00 red after the car entered: median {reds[len(reds) // 2]:.0f} s, "
                  f"max {reds[-1]:.0f} s")
            if waits:
                p(f"  - 0x01 green after the car reached the HuoShih mouth: median "
                  f"{waits[len(waits) // 2]:.0f} s, max {waits[-1]:.0f} s (negative = already green; "
                  f"the cars in this log drove under the old lights)")
        dangers = [r for r in mine if r["danger"]]
        p(f"  - **unsafe: {len(dangers)}**" if dangers else "  - unsafe: 0")
    both = [sec for sec, st in timeline if st[0][0] == "green" and st[1][0] == "green"]
    p(f"- 0x00 and 0x01 green at the same time: {len(both)} s" + (" **DANGER**" if both else ""))
    for name, addr in (("0x02/0x03", 2), ("0x00", 0)):
        reds = sum(st[addr][0] == "red" for _, st in timeline)
        p(f"- {name} red {reds} s of {len(timeline)} s ({100 * reds / len(timeline):.1f}%)")
    fixed = sum(1 for t, level, msg in lines if "fixed cycle" in msg and level == "WARN")
    p(f"- switches to the fixed cycle: {fixed}")
    p("")
    p("## Every car that entered the lane\n")
    p("| # | dir | in the lane | ended | how | path | safety |")
    p("|---|---|---|---|---|---|---|")
    for r in rows:
        v = r["car"]
        path = " > ".join(dict.fromkeys(z for _, z in v.path))
        p(f"| {v.vid} | {v.direction} | {clock(v.active_since)} | {clock(v.end_time)} | "
          f"{v.state}: {v.end_reason} | {path} | {'**' if r['danger'] else ''}{r['note']}"
          f"{'**' if r['danger'] else ''} |")
    p("")
    p("## Decisions and events\n")
    p("```")
    for t, level, msg in lines:
        p(f"{clock(t)}  {level:5s}  {msg}")
    p("```")
    return cars


# ---------------------------------------------------------------------- CLI

def _span(text):
    a, b = text.split("-")
    to_s = lambda x: sum(int(n) * m for n, m in zip(x.split(":"), (3600, 60, 1)))  # noqa: E731
    return to_s(a), to_s(b)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--replay", metavar="LOG", required=True,
                    help="camera log (HTTP_Server.py output or the smart program's daily file)")
    ap.add_argument("--trace", metavar="HH:MM:SS-HH:MM:SS",
                    help="also show every message and which car it went to in this time span")
    args = ap.parse_args()
    replay(args.replay, trace=_span(args.trace) if args.trace else None)


if __name__ == "__main__":
    main()
