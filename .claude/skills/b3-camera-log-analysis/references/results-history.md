# B3 log analysis: results history

One entry per analysed log, newest last. Compare a new log with these before reporting.
Hit rates are "hit (healthy)" from section 6 unless noted; S = southbound, N = northbound.

## B3_log_.txt: 2026-10-19 11:00-18:38 (run with --drop E:CL1 --drop E:CL2)

- Trips found by B: 80 S, 111 N (+2 passing, 2 unclear). Messages: 126,607.
- Cameras sent ~10 messages/s while a zone was occupied (lines ~10 per crossing).
- S stages 91-100%: A lines 99%, B CL1 100%, C/D CL1 99% (C CL1 81%, D CL1 only 20%).
- N stages: C/D CL2 99% healthy but **outage from 16:44 to the end** (C/D lines stopped
  16:14-17:08 after the vendor changed their settings around 16:30); B boxes/lines 99-100%;
  F CL2 98%, F CL1 41%.
- D CL1: 80% of its bursts unrelated to lane trips (burst storm 14:11-14:26) - misplaced.
- Timing (S): steps 0-3 s typical, 90th percentile <= 10 s, stops up to ~40-77 s at the
  GuiLan end; whole trip median 14 s. (N): steps 0-7 s, whole trip median 10 s; northbound
  cars wait at 0x01 red (dwell at B B0/B1 up to ~58 s).

## B3_log_1021.txt: 2026-10-21 16:35 to 2026-10-22 12:13 (current config, E lines included)

- Trips found by B: 123 S, 119 N (+3 passing, 4 unclear). Messages: 11,681.
- **Message rate changed**: lines now send exactly 1 message per crossing, boxes at most
  1 message per second while occupied (vendor alarm interval). Burst lengths unchanged.
- 10/21 ~16:35-17:45 looks like a setup period: outages of C/D CL2 (16:38-17:14),
  E CL2 (to 17:44), F/A (16:35-16:50). E CL1/CL2 appear in their new position from ~17:45.
- S: A lines 98%, B CL1 100%, C/D CL1 97% (C 93%, D 93% - D CL1 fixed), E CL1 77%,
  B B2 95%, C/D/E B2 100%, end C/D/E B1 97%.
- N: C/D CL2 99% healthy, E CL2 91% healthy (72% overall), B 97-100%, A B2|F CL 99%,
  A B1 100% healthy.
- All cross-lines now <= 4% unrelated (D CL1 3%, was 80%).
- **F CL1/CL2 are not direction-specific**: they fired in 64 of 123 southbound trips,
  2-3 s after A B1 (the southbound car turning in), besides 104 northbound bursts.
- B/C/D/E silent together 22:42-07:44 (no lane traffic at night); A/F kept seeing
  arterial traffic.
- Timing (S): whole trip median 13 s, 90th 29 s; (N): median 10 s, 90th 28 s.
- Re-run 2026-10-22 with the corrected route order and the scorecard (sections 10/11):
  E CL1 93% S, wrong direction 10%; E CL2 75% N (setup period included), 9%; A CL1 98%
  with 17% wrong direction, A CL2 98% with 10%; F CL1 83% / 25%, F CL2 79% / 17%;
  B, C, D lines 0-3% wrong direction.

## B3_log_1022.txt: 2026-10-22 12:14-14:23 (no camera changes since 10/21)

- Trips found by B: 49 S, 45 N (+3 passing, 2 unclear); 28 S / 31 N clean. Short log:
  one miss = 2%.
- S stages: F B0, A B1, A CL1|CL2, A B2, B CL1, B B2, C/D/E B2 100%; B B0 96%, B B1 98%,
  E CL1 96%, C/D CL1 98%, C/D/E B1 98%. Lines: A CL1 94% (23% wrong direction, firing
  +3..+8 s after the northbound car's B CL2, as it turns out at A B1), A CL2 98% (10%),
  B CL1 100% (0%), E CL1 96% (13%), C CL1 / D CL1 98% (3%).
- N stages: C/D CL2, C/D/E B2, B (all), A B2|F CL 100%, A B1 100%; C/D/E B1 96%,
  E CL2 98%. Lines: C/D CL2 100% (0%), B CL2 100% (0%), E CL2 98% (14%), F CL1 100%
  (18%), F CL2 100% (14%); F fires 3-6 s before B CL1 as southbound cars turn in.
- E lines: every wrong firing came within 1 s of the other E line (4/4 both ways), and
  they fire next to the C/D lines (E CL1 +4 s after B CL1, 1 s before C/D CL1; E CL2
  1-2 s after C/D CL2), not between B CL1 and B B2 as intended.
- Per-camera end boxes: C B1 47-57%, D B1 12-20%, E B1 41-47% (stage 96-98% combined).
- No-trip firings 0-2% on all lines after the "send once" setting (D CL1 2%).
- Advised: delete F's lines (keep F boxes); keep A CL2 southbound rather than reversing
  it, use B B0 -> A B2 -> A B1 as the northbound exit check; move A CL1 deeper into the
  lane; delete E's lines; shrink D B1 (and C/E B1); record a full day next.
- **Correction (10/23, matcher fix: convoys split into one trip per car, each stage
  matched once per car, line crossings not shared between cars)**: 50 S / 46 N trips;
  A CL1 100% (not 94%) with 22% wrong direction, A CL2 100% with 9%; C CL1 / D CL1 100%
  with 0% wrong; B B0 S 94% (misses 13:35:23, 13:44:59, 14:12:41). Same re-run of
  10/21-22 (without E/F lines): 130 S / 124 N; A CL1 98% (12% wrong), A CL2 98% (5%),
  C CL1 97%, D CL1 98%; Box-1 per camera S/N: C 52/40%, D 14/20%, E 57/60%.

## B3_log_22-23.txt: 2026-10-22 21:56 to 2026-10-23 11:47 (after the 10/22 ~21:00 changes)

- Changes: F and E cross-lines deleted, C Box-1 and D Box-1 shrunk, A CL1 moved half a
  car length toward the lane (just past A CL2).
- Only 22 S / 12 N trips (one miss = 4.5% / 8.3%): far less traffic than 10/22 (08:00
  hour: 5 trips vs 39) on every camera incl. A/F arterial boxes; B/C/D/E silent
  22:13-07:53 and 08:36-09:41 with no A turn-ins either, so an empty lane, not an outage.
- Every stage 100% except C/D/E B1: S 95% (miss 10-23 11:28:33: C B2 and C/D CL1 fired,
  no Box-1 at all), N 92% (miss 10-22 22:12:51: trip started at C/D CL2).
- Box-1 per camera after shrinking, S/N: C 32/33% (was 60/41), D 27/25% (was 10/24),
  E 41/33%; the three now barely overlap (sum ~100%), so a car between them is missed.
- A CL1 at its new place: 22/22 hit, 0/12 wrong direction (22% on 10/22; 0 of 12 has
  ~5% chance if nothing had changed). A CL2: 22/22, 1/12 wrong (+4 s after B CL2).
- All other lines 100% hit, 0% wrong direction, 0% no-trip firings.
- Timing: S whole route median 11 s (90th 20 s), N 8 s (90th 9 s).

## B3_log_1023.txt: 2026-10-23 11:54-21:38 (same setup as 22-23; chain window now 30 s)

- 22 S / 34 N trips (traffic about a quarter of 10/22). Two northbound cars stopped ~20 s
  (14:18:36 between C/D B2 and B B2 with no zone firing; 18:54:13 on B CL2 in B B2), so
  the chain window was raised from 20 to 30 s; with it every N stage is 100%.
- S: B B0 95% (13:55:03, fast car, A B2 caught it), C/D/E B1 95% (12:48:10); rest 100%.
- A CL1 22/22 hit, fired for 2 of 34 northbound cars (15:41:33, 18:54:39, both together
  with A CL2 while the car swung onto the arterial at A B1). A CL2 22/22 hit, 6/29 (21%)
  wrong direction at +2..+4 s.
- Box-1 per camera S/N: C 9/26%, D 14/21%, E 86/74%.
- C B0 last message 15:41, D B0 15:01 (and only 1-13/h before, vs up to 135/h on
  10/22) while E B0 and C/D lines kept working: check C/D Box-0 (they set x1/x2).
- Combined 22-23 + 1023 (44 S / 46 N since the 10/22 ~21:00 changes): every stage >= 98%;
  A CL1 100% hit, 2% wrong (clean trips); A CL2 17% wrong.
- A B2 vs B B0 over 440 trips (10/21-10/23): never both missed; S A B2 224/224, B B0
  217/224; N B B0 216/216, A B2 207/216 (all 9 during camera A set-up 10/21 16:35-16:50).
- Advised: reverse A CL2 (exit check, A CL1 alone covers southbound), keep A B2 and B B0
  as one zone, check C/D Box-0; the user agreed Box-1 is optional (end S on C/D CL1 + y s,
  start N at Box-1 or C/D CL2).

## B3_log_23-24.txt: 2026-10-23 22:04 to 2026-10-24 01:28 (quiet hours, before A CL2 reversal)

- 3 S / 3 N trips. All stages fired except B B0 for one fast southbound car (22:56:55;
  A B2 caught it; B B0 has now missed 8 of 227 southbound cars, A B2 none).
- 22:26:04: a car came from F B0, nosed into the mouth (A B1 + A B2 repeating for 9 s,
  no A CL1, no B), went back to F B0 and on to A B0: a real turn-in-and-back-out.
- 23:03:19-39: a northbound car waited ~20 s in E B0/E B1 before entering (C/D CL2).
- C/D Box-0 checked by the user on site: working (10/23 evening was just quiet).
- A CL2 reversed 10/24 03:13; config.json updated, old setup kept in
  config-until-2026-10-24-0313.json.

## B3_log_1024.txt: 2026-10-24 06:20-15:08 (A CL2 reversed since 03:13)

- 47 S / 38 N trips. Every northbound stage 100%; reversed A CL2 38/38 hit, 1/40 wrong
  direction (was 21% before the reversal). C/D CL2 2/40 wrong direction (+17 s).
- S: B B0 94% (09:09:53, 09:22:10, 10:40:22; A B2 caught all three), B B1 and B B2 98%
  (09:13:00), C/D/E B1 98% (08:10:18); every other stage 100%. A CL1 2% no-trip firings.
- Box-1 per camera S/N: C 36/42%, D 11/13%, E 74/66%. C/D/E B2 for S: C 98%, D 68%, E 45%.
- Northbound blind spot between C/D/E B2 and B B2: one car unseen for 30 s (11:07:42).

## B3_log_24-25.txt: 2026-10-24 15:11 to 2026-10-25 18:21 (B Box-2 widened by the user)

- 44 S / 54 N trips. One southbound car missed by A CL1, A B2, B B0 and B B1 at once
  (10-25 08:26:51; F B0, A B1 and B CL1 saw it); single misses: A B1 11:21:49, B B2
  11:23:24, C/D CL1 11:13:53 (C and D both). Every other S stage 100%.
- N: B B0, A CL2 96% (10-24 19:21:36 when a car stood 40+ s at B B1/B B2 under the V22
  red, and 22:38:25); A B2, A B1 98%. A CL2 4/39 (10%) wrong direction at -5..-3 s.
- Box-1 per camera S/N: C 25/28%, D 25/26%, E 93/81%.
- Blind spot after widening B Box-2: max 19 s (11:43:45; 21:30:32 16 s, 17:45:28 14 s),
  vs 30 s on 10/24 and 21 s on 10/23. Cars still stop where neither C/D/E B2 nor B B2
  sees them, but under the controller's 25 s fade no car is lost.
- All six cameras silent 10-25 06:41-07:48 (Sunday morning, no traffic).
- Smart engine replay (10/24 and 24-25): every trip found, 0 unsafe once the second
  GuiLan camera's report of one C/D CL1 crossing goes to the car that has just crossed.

## B3_log_1025.txt: 2026-10-25 18:45-23:25 (Sunday evening, same setup)

- 5 S / 7 N trips, all clean: every stage 100% both ways, no wrong-direction or no-trip
  line firings. Box-1 per camera S/N: C 40/14%, D 20/29%, E 100/100%.
- D B0 sent nothing all evening (C B0 11, E B0 21 messages); D B0 has been sporadic
  since 10/24 afternoon, so watch it (C/D Box-0 only choose the 3 s / 2 s countdown).
- All cameras silent 20:58-21:29 (31 min); B-E 20:51-22:40 while A/F kept reporting.
- Smart engine replay: every trip found, 0 unsafe; 3 one-message A B1 clips right after
  F B0 started a 2 s countdown each (cars passing on the HuoShih arterial).
- Silence alarm now 60 min, quiet hours 23:00-08:00.

## B3_log_2026-10-26.txt: first field-run day of the smart program (02:37-23:43)

- The smart program's own camera log (same format as HTTP_Server.py). 17 S / 17 N trips,
  all clean; every stage 100% except B B1 southbound 16/17 (20:24:22, fast car). A CL2
  had no wrong-direction firings (0/17).
- A and F zones moved ~21:00; F Box-2 added (fires 1-2 s after F B0 or A CL2).
- Two POSTs from 127.0.0.1 (/api/admin/login, /api/admin/boards: an LED board's admin
  API) hit port 8000 at 14:50:38; the analyzer now skips non-camera POSTs.
- Live decisions = replay of the same log (except a 10 s fixed-cycle blip at 04:17:06
  start-up: the camera server was slow to open its port after a restart; fixed).

## B3_log_2026-10-27.txt: first full weekday under smart control (06:01-23:45)

- 165 S / 166 N trips (busiest log so far). S: every stage >= 98% except B B0 92%
  (14 misses; A B2, the same place, caught them). N: A CL2 96% (6 misses, 11:00-15:42),
  4% wrong direction; every other stage >= 99%.
- F Box-1 fired just before 20 of 164 southbound entries: a car behind, at F Box-0 too,
  turning right (the user checked on site; F Box-1 is never the car turning in). The
  engine took F Box-1 as "the car at F Box-0 turned right" and dropped the car turning
  in; with A CL1, B B0 and B CL1 all missed that left one car unseen until the GuiLan
  exit (10:04:18-10:04:24, 0x02/0x03 stayed green). Fixed in the engine (F Box-1
  recorded only; A Box-2 just before A Box-1 joins it; a southbound car at the mouth
  may skip a box).
- C and D report one GuiLan crossing up to 2 s apart (0 s 163x, 1 s 107x, 2 s 8x, all
  2 s cases on 10/27); two of those fell just past the 2 s pairing window and became
  "unseen" cars (10:00:26, 14:35:54: extra red only). Window now 3 s.
- Smart control paused by the operator 01:04-06:01.
- Northbound on 10/27, live lights: 0x00 red at 165 of 166 exits. Missed: 18:36:32,
  a car that waited ~50 s at B Box-1/B Box-2 (0x01 had gone red) while the car before it
  stood at A Box-1 after leaving (18:36:33-51). That car's A Box-1 was taken as the
  waiting car jumping to the exit, it was ended at 18:36:41, and its real exit at
  18:37:35 drove under 0x00 green (then read as a southbound car backing out). A first
  check matched the exit to that A Box-1 and missed it. Fixed: a northbound car that
  has left keeps its A Box-1 while it stands there (up to 30 s), and a car that jumps
  over a box keeps the boxes it came from.
- Two fast cars (11:44:32 and 20:17:19, ~4 s from C/D CL2 to A CL2) left during the
  all-red before 0x01 turned green, and 0x00 turned green 0-1 s after they came out
  (the v all-red then only followed a 0x01 green). Fixed: u + v after such a car.

## 2026-10-28 review of 10/24-10/27 with the engine (replay, u=3 v=2)

- Every analysis trip has an engine car (0 missed, all five logs). "No car fits yet":
  236 box messages over five logs, none changing a light: ~65% a car's rear (a box it
  left), ~20% A Box-2 behind a northbound car standing at A Box-1, ~10% later given to
  a car (adopted by its line / joined at the mouth), 9 single isolated reports (E Box-2
  7, A Box-2 2). 6 stray A Cross-Line-2 ignored.
- Engine cars with no trip (extra red), 10/27: a lone A Cross-Line-1 just as a
  northbound car leaves at HuoShih (11:00:58, 11:32:41, 13:56:59, 16:20:22; 24-25:
  10:55:07) makes a southbound car for 25 s; F Box-0 kept two of them for 61 s (fixed:
  F Box-0 only counts for a southbound car still at A Box-1). C/D Cross-Line-2 set off
  by a southbound car leaving (08:59:34) and a GuiLan nose-in/back-out (08:52:12): a
  northbound car for 25 s. The C/D copy of a re-crossed line made a second car
  (15:52:07, fixed). Kept on purpose: a car first seen on its entry line holds the
  lights until 25 s of silence.
- Fastest southbound A Box-1 -> C/D Cross-Line-1, all logs 10/19-10/27 (563 trips):
  4 s (10/22 07:55:53, 10/22 13:27:23, 10/24 10:43:18), median 8 s, 6% <= 5 s. Field
  run 10/26-27: fastest 5 s. (10/19 11:00:00 "1 s" = recording restart mid-trip.)

## B3_log_2026-10-28.txt (05:01-23:44, live engine of 10/28 04:45; backing_stop On)

- 188 S / 187 N trips. Every stage >= 98% except: B B0 96% (S), A CL2 91% with two
  outages 16:47-16:54 (7 trips) and 18:13-18:33 (5 trips; the health check flagged it),
  A B1 96% (N). During the outages some northbound exits fired A CL1 instead.
- 16:36:29 N car: A Cross-Line-1 at 16:36:40 is a misfire (the user: there is nowhere in
  the mouth a car can stand unseen for 17 s); the car left then and ending it 3 s later
  was right. A fix treating it as a roll-back (710e2477) was rejected and reverted.
- 12:38:54 S car stood 60 s at B Box-1/B Box-2, then backed out to HuoShih (12:40:05-21)
  with no 0x00 stop: its B Box-0/A Box-2 reports were 2 boxes behind its front box, so
  they made a new car. Not caused by the 60 s limit (same with the limit removed). The
  rear-box fix in 710e2477 was reverted with the rest; to be agreed with the user.
- Arterial stops live: 20 (4 at HuoShih, all false: stray A CL2 of cars driving in;
  16 at GuiLan; see the 10/29 note: most "GuiLan back-outs" are southbound cars rocking
  at the exit, not checked case by case here).
- Start options, replay of 10/24-10/28 (464 S exits): countdown at A Box-1 vs A Box-2:
  red <= 2 s before the exit 4 vs 17 cars, never green; 0x02/0x03 red +9% (10/28:
  +170 s). Northbound candidates reaching C/D/E Box-2 (473): 92% were cars, 8% nothing;
  Box-2 leads the activation by a median 1 s (same second 42%).

## B3_log_2026-10-29.txt and 10-30 (engine 730ab509, backing_stop On)

- Cameras: every stage >= 96% (10/29 A CL2 96%), 10/30 every stage >= 99%. No outages.
- Every trip seen. Checked at the exit LINE only, every car left under red - but a check
  at the moment a southbound car reaches C/D/E Box-1 found cars ended too early at the
  GuiLan exit: the car crossed C/D CL1, stayed at the exit (C/D/E Box-2 reporting), rolled
  back over C/D CL2 and went out later under green/countdown: 10/28 09:41:01, 11:26:58;
  10/29 09:41:51, 10:38:40, 14:28:35; 10/30 09:57:44, 10:34:13 (program ends a S car 3 s
  after C/D CL1 without Box-1, whatever Box-2 says). The user agreed: do not end it
  while Box-2 reports it; a C/D CL2 then = either the S car rolling back or a new N car
  (the exit is two cars wide): keep both until later messages decide.
- One line message used for two cars (a car "crossed X backwards" + a new car of the
  other direction from the same message): 10/27 6, 10/28 4, 10/29 9, 10/30 2.
- GuiLan "back-out" stops: 10/29 11 (8 were S cars rocking at the exit, 1 real-looking
  11:29:11, 1 unclear, 1 false); 10/30 7 (3 rocking S / false N cars, 2 false, 2
  real-looking 10:18:59, 10:59:25). HuoShih: 10/30 13:10:45 false (car made from an A
  CL1 misfire took a standing N car's A Box-1/A Box-2).
- 10/30 09:46:23: D CL1 1 s after the first car's C CL1 was the second car's crossing;
  pairing it with the first car shifted every exit by one car (red ~35 s too long).
- 10/30 12:22:59: S car backed out of the mouth (reached A Box-2, never A CL1) to
  HuoShih with no 0x00 stop (stops only for a car that had been past A CL1).

## 2026-11-01: engine 6958870f (agreed GuiLan exit / HuoShih mouth rules) and B3_log_2026-10-31.txt

- New rules, replayed 10/26-10/31 with the PC settings: no southbound car reaches C/D/E
  Box-1 under green (7 cases on 10/28-10/30 before); one line message used for two cars
  21 -> 3 (left: B lines, 10/28 11:04:45, 10/29 12:53:47, 10/30 14:33:13). Cost: every
  southbound car ends gone_s (3 s) after it stops moving: 0x02/0x03 red +410-550 s/day.
- Southbound end at GuiLan needs C/D Cross-Line-1 (or Box-1 after a car that had crossed
  rolled back over Cross-Line-2): C/D/E Box-1 alone ended cars still in the lane in a
  first try (10/27 10:17:48, 10/30 15:18:55: Box-1 from GuiLan traffic).
- 10/31 (PC 730ab509, no restart): cameras >= 98%. Cameras B/C/D silent until 07:38 (E
  07:32), so a car at 07:32:29 was seen by A only; B also missed a car at 07:59:22 and
  fired alone (B Box-0/B Box-1, no car on A or C/D/E) 5 times 08:05-08:35. Five fast
  southbound cars (08:33:47, 09:21:52, 10:01:43, 10:07:33, 11:28:27): front at B Box-0/
  B Box-1 while the rear still reported A Box-1 in the same second -> A Box-1 made a new
  car that took the car's own A Cross-Line-1 (lost after 25 s). A rear-box rule (a box just
  behind the boxes a car covers is that car) removes them, no real exit warned later in
  10/26-10/31 - waiting for the user's decision.

## 2026-11-20: B3_log/decisions 2026-11-15 (01:27-09:34) and 2026-11-16 (14:18-23:34), engine f8d41076

- The program stopped 11/15 09:34:09 (camera log and decisions end together; no ERROR, no
  Stop, no V22 switch an hour later, so the process or the PC stopped) and started again
  11/16 14:18:06 (car numbers from #1). Live: every exit under red (11/15 3 S + 3 N, 11/16
  50 S + 122 N). 6958870f was installed. No lane car 23:45-00:14 in any log 10/26-11/16.
- Rear-box rule (built in, f8d41076), replay 10/26-10/31, 11/15, 11/16: 13 phantom cars
  fewer (10/28 3, 10/29 2, 10/31 5, 11/16 3 = the PC's "lost" cars 16:53:23, 18:49:07,
  20:47:44), 0x02/0x03 red -185 s in total, same lights at every real exit, also with every
  F Box-0 message deleted. ~65 close-following southbound pairs in these days.
- 12:40 leftover proposal ("seen outside" ends a car backing out), tested in a copy only:
  10/28 12:40:21-12:40:46 (HuoShih) and, if also at GuiLan, 10/27 08:52:25-08:52:46 are
  the only light changes in 10/26-11/16.

## B3_log 2026-11-20 and 2026-11-21 (6958870f, then f8d41076 from 11/21 05:50)

- 161 S / 161 N (11/20), 123 S / 124 N (11/21). Every stage >= 95% except A CL1 86% / 88%
  (>= 98% at the end of October; camera A's angle was changed since). A B1 99%.
- 11/20 09:37:03-05: camera A missed a whole southbound car (A B1, A CL1, A B2) and B CL1
  missed it too; only B boxes (no car is made from them) until C CL1 -> it left under
  0x02/0x03 countdown/green. The only real exit not under red in these two days.
- 15 "left the mouth" cars: F B0 -> A B1 -> F B1/F B2 within ~2 s (HuoShih traffic brushing
  A Box-1), ~6 s of 0x02/0x03 red each. 21 possible northbound cars, all resolved right
  (13 confirmed, 8 dropped). HuoShih stops 3, all false (car hesitating in the mouth).
- GuiLan keep-both gap: S car rolled back into Box-2 by box, C/D CL2 1-2 s later -> normal
  N car (11/21 10:10:52, 10:49:41: 0x00 red ~54 s).
- F Box-0 moved ~13:45-14:00 on 11/21. 11/21 13:07:18-57: a northbound car went out to F
  Box-2, came back into A Box-1/A Box-2 for 27 s without F Box-0, went out again.
- Daily restart 11/21 00:00:02-00:00:14 (dark ~12 s). A stop/start 11/21 05:49:55-05:50:16.

## 2026-11-23 (Monday, F Box-0 at its new place all day; live program 1c81bcfb)

- 201 S / 201 N trips (+7 both lines, 6 unclear). Every stage >= 98% (A CL2 98%, B B0 S
  99%, C/D CL1 S 100%); F B0 before 201/201 southbound entries. Per camera: D B1 S 15%,
  C B1 N 29%, D B1 N 33% (the others carry the stage).
- Order: A CL1 fires ~1 s after A Box-2 (median -2 s vs -3 s to B CL1); 3 times it came
  1-2 s after the car was already at B Box-1/B Box-2 and, with the car's own F B0 / A B1,
  made a phantom southbound car lost after 25 s (13:20:31, 14:10:48, 14:35:57).
- Live: 200 S + 201 N real exits, 1 flagged (18:21:23 fast northbound car in the 0x00-red
  all-red, safe). Daily restart 00:00:02-00:00:05. No operator change that day.
- Northbound roll-backs at HuoShih (A CL2, out to F B2, back into A Box-2/B Box-0/B Box-1,
  out again): 12:55:30, 14:09:45, 22:14:44; 10:19:49 ambiguous (A CL1 at 10:19:52).
- Northbound cars backing out at GuiLan kept ~22 s after their GuiLan stop ended (11:08:34,
  11:21:47, 11:22:32). Southbound roll-back into E Box-2 then C/D CL2 8 s later (11:00:54).
- Silences: B-E 21:16-22:10 with no lane traffic (A/F only HuoShih traffic): normal.

## 2026-11-24 / 11-25 (live program c0414021 since 11/24 05:40, fade 20 s since 05:42)

- 11/24: 302 S / 301 N trips (+15 both lines). A CL1 88% (37 misses; suspect 14:45:59,
  works again 14:59:10), A CL2 95%; camera A missed two whole southbound cars (12:09:41,
  14:09:19; at 14:09 B CL1 missed too -> left at GuiLan under green, live). Others ~100%.
- 11/25: 263 S / 261 N trips. A CL1 100%; camera C weak all day: C CL1 72%, C CL2 77%
  (D CL1 99%, D CL2 100% carry the stage); 11:31:21 C/D/E missed a southbound car at GuiLan.
- Live real exits: 11/24 301+301, 11/25 262+261. Flags: fast northbound all-red (safe);
  11/24 14:09:24 the camera-A-missed car (dangerous); 11/24 14:07:22 jam (0x00 red at
  exit second); 11/24 13:13:45 and 11/25 10:53:06 are southbound back-outs over A CL2
  (no 0x00 stop: no A CL1), not northbound exits.
- Roll-back revivals live: 11/24 10:19:40, 11:42:33, 16:10:42, 17:29:01; 11/25 11:44:07.

## 2026-11-26 (live c0414021; the user checked IP-CAM-A and IP-CAM-C on site)

- 239 S / 242 N trips (+8 both lines). Every stage 100% except B B0 99% and A CL2 97%
  (S: A CL1 100% again, camera C lines back up; whole-car misses: none).
- Live: 239 + 242 real exits, flags only fast northbound all-red (safe).
- 11/24 09:32 recount (the user): 4 southbound cars (4 A CL1, 4 B CL1); the 5th program car
  came from car 3 waiting at F Box-0 taking car 2's A Box-1 while car 2 was in the mouth.
- The user proposes switching A Box-2 off (same spot as B Box-0). If done, add a dated
  config_history line and drop A:B2 for later logs.

## 2026-11-27 (live 58c99d12 from 01:28:52; A Box-2 still on that day, switched off 11/28 03:38)

- 175 S / 179 N trips (+11 both lines). Every stage >= 97%: A CL2 97% (5 misses), F B0, A CL1,
  B B0, B B1 99%; 13:58:52 one southbound trip without A CL1/B B0/B B1 (nose-in pattern).
- Live: 175 + 179 real exits, 1 flag (17:30:51 fast northbound all-red, safe).
- For logs from 11/28 03:38 on: run the script with --drop A:B2.

## 2026-11-28 (Saturday; f18909da until 03:38, 58c99d12 after; A Box-2 off from 03:38)

- Correction: 11/27 ran f18909da (installed 11/27 01:28:52), not 58c99d12.
- 95 S / 95 N trips (+4 both lines), run with --drop A:B2. Every stage 100% except A CL2 98%
  and C/D/E B1 (S) 99%; A CL1 100% (95/95) after A Box-2 was switched off. No A Box-2
  message at all after 03:38. Live: 95 + 95 real exits, 0 flagged.

## 2026-11-29 (Sunday; c9fa65e3 from 08:24:46; A Box-2 off)

- 18 S / 18 N trips (very light). Every stage 100% except B CL1 17/18 (21:54:21). A CL1 18/18.
- Live: 18 + 18 real exits, 0 flagged.

## 2026-11-30 (Monday; c9fa65e3; A Box-2 off)

- 231 S / 228 N trips (+6 both lines). A CL1 99% (229/231) on a busy day with A Box-2 off
  (11/24, also busy, was 88%); A CL2 98%; all other stages >= 99%.
- Live: 230 + 227 real exits; one flag: 15:00:11 northbound exit under 0x00 red / 0x01 red
  after the car was unseen 22 s and dropped (fade 20 s).

## 2026-12-01 (Tuesday; c9fa65e3; A Box-2 off)

- 204 S / 205 N trips (+9 both lines). A CL1 203/204, A CL2 202/205; every other stage
  >= 99%. Live: 204 + 205 real exits, flags only fast northbound all-red (safe).

## 2026-12-02 (Wednesday; c9fa65e3 - c3cdb4e5 only from 12/03 00:00; A Box-2 off)

- 245 S / 248 N trips (+13 both lines). A CL1 243/245, A CL2 245/248; all other stages
  >= 98%. Live: 245 + 248 real exits; flags: fast northbound all-red (safe) and the
  13:47-13:50 queue at the GuiLan exit (car standing 3.5 min in C Box-2; out at 13:50:35
  with GuiLan in its 2 s countdown).

## 2026-12-03 (Thursday; c3cdb4e5 from 00:00; A Box-2 off)

- 195 S / 198 N trips (+7 both lines). A CL1 194/195, B B0 S 194/195, C/D CL1 194/195, C/D
  CL2 196/198, A CL2 193/198; all others 100%. Live: 194 + 198 real exits, flags only fast
  northbound all-red (safe).

## 2026-12-04 (Friday; 419808ec from 00:00; A Box-2 off)

- 179 S / 177 N trips (+4 both lines). A CL1 178/179, B B0 S 178/179, B CL1 178/179, C/D CL1
  178/179, A CL2 176/177; all other stages 100%. B-E silent 07:04-07:54 (no lane traffic).
- Live: 178 + 177 real exits, flags only fast northbound all-red (safe).

## 2026-12-05 (Saturday; 5892fd88 from 00:00; A Box-2 off)

- 84 S / 85 N trips (+1 both lines, 1 unclear: 14:57:53 southbound nose-in backed out).
  Every stage 100% except C/D CL1 83/84 and A CL2 84/85.
- Live: 83 + 85 real exits, 0 flagged.

## 2026-12-06 (Sunday; 7a91685c from 00:00; A Box-2 off)

- 24 S / 23 N trips (+1 unclear: 11:22:04 B Box-0 only, a nose-in backing out). Every
  stage 100% except F B0 23/24. Live: 24 + 23 real exits, flags only fast northbound
  all-red (safe).

## 2026-12-07 (Monday; 9fddc0dd from 00:00; A Box-2 off)

- 242 S / 247 N trips (+14 both lines, 8 unclear). Every stage 100% except A CL2 241/247.
- Live: 242 + 247 real exits; flags: 17:01:42 fast northbound all-red (safe) and 10:45:35
  a southbound car out under the GuiLan countdown after standing ~65 s in the GuiLan exit
  (60 s limit released 0x02/0x03 2 s before).

## 2026-12-08 (Tuesday; 9fddc0dd; A Box-2 off)

- 219 S / 218 N trips (+6 both lines, 1 unclear). Every stage 100% except C/D CL1 217/219
  and A CL2 215/218. Live: 217 + 218 real exits, flags only fast northbound all-red (7x,
  safe).

## 2026-12-09 (Wednesday; 63f6537d; A Box-2 off)

- 255 S / 263 N trips (+16 both lines, 4 unclear), the busiest day so far. B B0 (S)
  252/255, C/D CL1 252/255, A CL2 257/263; all other stages 100%. 10:26-10:46 jam at the
  GuiLan exit. Live: 252 + 263 real exits, flags only fast northbound all-red (safe).

## 2026-12-10 (Thursday; 39f36e99; A Box-2 off)

- 238 S / 249 N trips (+19 both lines, 3 unclear). B B0 235/238 (S) and 247/249 (N), C/D
  CL1 235/238 (D CL1 97%), A CL2 245/249; others >= 99%. Jam at the GuiLan exit
  10:22-11:04. Live: 235 + 248 real exits; one flag: 12:10:53 a car released by rule u
  pulled out under GuiLan green (accepted by the user).

## 2026-12-11 (Friday; 4700b8ff; A Box-2 off)

- 263 S / 259 N trips (+17 both lines, 7 unclear), the busiest day so far. Every stage 100%
  except A CL2 249/259 (96%, 1-2 misses an hour, no outage; lowest A CL2 since 11/30).
  Live: 263 + 259 real exits, flags only fast northbound all-red (safe).

## 2026-12-12 (Saturday; 4700b8ff; A Box-2 off)

- 141 S / 141 N trips (+4 both lines, 2 unclear). Every stage 100% except B B0 (S)
  140/141 and C/D CL2 140/141. Live: 141 + 141 real exits, flags only fast northbound
  all-red (safe).

## 2026-12-13 (Sunday; 626d1eba from 00:00; A Box-2 off)

- 26 S / 29 N trips (1 unclear), very light. Every stage 100%. Live: 26 + 29 real exits,
  0 flagged.

## 2026-12-14 (Monday; 626d1eba; A Box-2 off)

- 291 S / 290 N trips (+14 both lines, 8 unclear), the busiest day so far. Every stage 100%
  except A CL2 285/290. Live: 290 + 290 real exits, one fast northbound all-red flag (safe).

## 2026-12-15 (Tuesday; b5e36c65 from 00:00; A Box-2 off)

- 173 S / 177 N trips (+5 both lines, 9 unclear). A CL1 171/173, B B0 (S) 172/173, A CL2
  172/177 (97%); all other stages 100%. Program restart at 23:32:49. Live: 173 + 177 real
  exits, 0 flagged.
