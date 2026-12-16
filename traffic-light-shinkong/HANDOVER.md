# ShinKong B3 smart traffic light: handover (as of 2026-11-01)

This file carries everything agreed in the first Claude account's sessions (10/19 to 11/01),
so the work can continue in another account. **Claude: read this whole file first, then
`smart_B3_engine.py`, then `.claude/skills/b3-camera-log-analysis/SKILL.md` and
`references/results-history.md`, before you answer the user.**

Branch with the latest work: `claude/traffic-light-cycle-refactor-4isbz8`.

---

## 1. The user's working rules (binding, in the user's own words)

1. **Since 11/26 (replaces the old "ask before any fix" rules):** "From now on, for this
   Traffic light smart control project, I will let you decide if a new rule/code build is
   necessary or not ... if you feel this change/modify is necessary, then build the code, I
   will update to the B3's PC, after then I will update the daily log, let's see how it
   works." "If you need my help/clarification, use Bold, Big font to let me know!"
2. "If adding a new rule or modifying the code to address a single specific case ends up
   negatively impacting other scenarios, then such a change might not be necessary."
3. "Your response should continue our previous discussion first before starting the new
   log analysis. For the new log analysis, discuss each False/Alarm item based on the time
   the event occurred; avoid repeating points that have already been mentioned."
4. "You can send me the updates of .py file once the changes are verified."
5. "Don't make any work-around for this kind of IP-CAM's bug (Cross-Line misfired)."

How the user likes to work:
- Short, direct answers and simple commands (PowerShell on the B3-PC).
- Judge each decision by what the program could know **at that moment**, not with
  hindsight from later messages. Where two explanations are physically possible, keep both
  until later messages decide (the user's "keep both possibilities").
- Use the user's own names: A Box-1, C Cross-Line-2, C/D/E Box-2, 0x00, 0x02/0x03, ...
- The user checks facts on site. When they say a message was a misfire, it was a misfire.
- Verify every change by replaying all logs before sending a file (section 9).

## 2. Site and hardware

| Item | Detail |
|---|---|
| Light 0x00 | HuoShih arterial |
| Light 0x01 | Lane exit at HuoShih (for northbound cars leaving the lane) |
| Lights 0x02/0x03 | GuiLan arterial |
| Light controller | ETH-to-RS485 at 192.168.7.161:1111 |
| B3-PC | 192.168.7.170, runs the smart program; cameras POST to http://192.168.7.170:8100/IP-CAM-A ... -F |
| Cameras | A .164, B .165, C .162, D .167, E .163, F .166 (all 192.168.7.x) |
| Avoid | ports 8000 and 8200 on 127.0.0.1 (the ASUS LED board suite) |

The connecting lane runs between HuoShih (north end) and GuiLan (south end).
**Southbound (S)** = HuoShih -> lane -> GuiLan. **Northbound (N)** = GuiLan -> lane -> HuoShih.

Lane width: the HuoShih side is **one car wide** (A Box-1 to B Box-1). The GuiLan side, from
C/D/E Box-2 up to B Box-1, is **two cars wide** (cars can pass each other).

### Spot map (engine `SPOT`, numbers grow southbound)

| Spot | Zones |
|---|---|
| 0 | F Box-0 (HuoShih side, outside) |
| 1 | A Box-1 |
| 2 | A lines (A Cross-Line-1 = S, A Cross-Line-2 = N) |
| 3 | A Box-2 / B Box-0 |
| 4 | B Box-1 |
| 5 | B lines |
| 6 | B Box-2 |
| 7 | C/D/E Box-2 (the GuiLan exit) |
| 8 | C/D lines (C/D Cross-Line-1 = S out, C/D Cross-Line-2 = N in) |
| 9 | C/D/E Box-1 (GuiLan side, outside) |

Box spots (0,1,3,4,6,7,9). MOUTH {S:3, N:7}, OUTSIDE {S:1, N:9}, EXIT_LINE {S:8, N:2}.
Arterial boxes: A Box-0 (HuoShih, selects z1/z2), C/D Box-0 (GuiLan, selects x1/x2).
F Box-1 / F Box-2 / E Box-0 are recorded only.

## 3. Files in this repo

| Path | What |
|---|---|
| `traffic-light-shinkong/traffic_light_smart_B3.py` | The program on the B3-PC (GUI, HTTP camera server on port 8100, RS485 output). Unchanged since d07ea59b. |
| `traffic-light-shinkong/smart_B3_engine.py` | The decision engine (all the rules). Also replays a log: `python smart_B3_engine.py --replay B3_log_1024.txt` |
| `traffic-light-shinkong/traffic_light_cli_V21_modified_for_ShinKong.py` | The fixed-cycle program (V22), used at B4 and as the fallback cycle. |
| `traffic-light-shinkong/install_autostart.ps1` | Registers a Scheduled Task (default name "ShinKong Traffic Light", default script = the V22 file). |
| `traffic-light-shinkong/tools/` | Replay and safety checks used to verify every change (section 9). |
| `traffic-light-shinkong/data/` | Put the logs here (not in git, see `data/.gitignore`). |
| `.claude/skills/b3-camera-log-analysis/` | The camera-log analysis skill (script, config, results history). |

## 4. What runs on the B3-PC

- Scheduled Task **"ShinKong Traffic Light B3"**, started with uv's Python 3.14 `pythonw`.
- Restart after copying a new file:
  ```powershell
  Stop-ScheduledTask -TaskName "ShinKong Traffic Light B3"
  Start-ScheduledTask -TaskName "ShinKong Traffic Light B3"
  ```
- **Installed:** b5e36c65 from 12/15 00:00; 626d1eba 12/13-12/14; 4700b8ff 12/11-12/12; 39f36e99 12/10; 63f6537d 12/09; 9fddc0dd 12/07-12/08; 7a91685c 12/06 00:00; 5892fd88 12/05 00:00; 419808ec 12/04 00:00; c3cdb4e5 12/03 00:00; c9fa65e3 11/29 08:24-12/02; 58c99d12 11/28 03:38 (A Box-2 switched off at the
  same time); f18909da 11/27 01:28:52; c0414021 11/24 05:40 (fade_to_s 20 s since 11/24
  05:42:06); 1c81bcfb on 11/23; f8d41076 11/21 05:50-11/22; 11/20 still ran 6958870f.
  Tell the versions apart by their own messages (whichver.py cannot separate close builds).
- **Latest file:** see the commit table (section 11); to install.
- **Watchdog / 00:00 restart** set up by the user 11/21 (restart seen 11/21 00:00:02-14,
  lights dark ~12 s). 1-min check, 2 s pause and DontShowUI suggested, not confirmed.
- **11/15 stop:** the program stopped 11/15 09:34:09 and was started again 11/16 14:18:06
  (no Python error, no Stop, no V22 switch logged: the process or the PC stopped). Proposed
  to the user 11/19, waiting: a 5-minute watchdog trigger on the task, a daily 00:00
  restart task, automatic sign-in / BIOS power-on / Windows Update restart settings, and
  Event Viewer commands to find the cause.
- The program writes the camera log `B3_log_YYYY-MM-DD.txt` (same format as HTTP_Server.py)
  and its decisions `B3_decisions_YYYY-MM-DD.txt`. The user uploads both for analysis.

### Settings on the PC (differ from the defaults where marked *)

| Setting | PC | Meaning |
|---|---|---|
| x1 / x2 | 3 / 2 | 0x02/0x03 countdown, GuiLan arterial busy / empty |
| z1 / z2 | 3 / 2 | 0x00 countdown, HuoShih arterial busy / empty |
| w | 2 | 0x00 red -> 0x01 green |
| y | 3 | 0x02/0x03 red after the last southbound car left |
| u * | 3 (default 2) | 0x01 green countdown after the last northbound car left |
| v * | 2 (default 0) | 0x01 red -> 0x00 green |
| south_start | A Box-1 | southbound countdown starts at A Box-1 (user's choice, not A Box-2) |
| backing_stop * | On (since 10/27 09:36) | stop the arterial behind a car backing out |
| backing_clear_s | 3 | release after F Box-0 / GuiLan boxes |
| max_red | 60 | a car that does not move holds the lights at most 60 s ("parked") |
| max_red_exit | 20 | ... a southbound car with C/D/E Box-1 reporting (front in the GuiLan intersection), rule u (new setting, default used) |
| gone_s | 3 | car ends this long after its exit line with no further movement |
| hold_s / fade_to_s | 5 / 20 * (25 before 11/24) | silent car keeps its score / fades to the cut-off |
| occupied_s | 2.5 | a box counts as occupied this long after its last message |
| quiet_from / quiet_to | 22 * / 8 | no silence alarm 22:00-08:00 (user set 22 long ago, told 11/23) |
| silent_alarm_min | 60 | fixed cycle (V22) if no camera sends for 60 min in the daytime |

## 5. How the engine decides (short)

- A car (Vehicle) is `candidate` -> `active` -> `leaving` -> `ended` (or `cancelled`).
- Each camera message is given to one car by rank:
  0 = the box the car is in (within occupied_s), 1 = just ahead (1-2 boxes),
  2 = straddle just behind (-1, or -2 when backing), 3 = an ended car lingering
  (LINGER_S 5 s) or standing (STAND_S 30 s, e.g. a northbound car waiting at A Box-1).
- Other timings: RETREAT_S 3 (front quiet while a box behind reports = moved back),
  MULTI_CAMERA_S 3 (C and D report one GuiLan crossing up to 2 s apart: one crossing),
  ORPHAN_S 6 (a car first seen on a line adopts recent unexplained boxes).
- Countdowns: southbound starts 0x02/0x03 countdown at A Box-1 (south_start); northbound
  starts the 0x00 countdown at C/D Cross-Line-2 (agreed, not at C/D/E Box-2).
- backing_stop: a car that had passed its entry line and backs out stops the arterial
  behind it (0x00 at HuoShih via ArterialStop; 0x02/0x03 at GuiLan), released by F Box-0
  (+ backing_clear_s) or F Box-1/F Box-2 at HuoShih, C/D/E Box-1 at GuiLan.

### Rules added in 6958870f (agreed 11/01)

1. **Southbound end at GuiLan** (`_south_gone`): do not end while C/D/E Box-2 still shows
   the car; after C/D Cross-Line-1 (and Box-1 if seen) end it when there has been no
   movement and nothing at C/D/E Box-2 for gone_s (3 s). Box-1 alone never ends a car
   (it ended cars still in the lane: 10/27 10:17:48, 10/30 15:18:55), except after a car
   that had crossed rolled back over Cross-Line-2.
2. **Roll-back at the GuiLan exit**: back to Box-2 without Cross-Line-2 = still the same
   car, not ended. Back over C/D Cross-Line-2 = keep both possibilities: the southbound
   car rolled back (its crossing is undone, `before_back` saved) **and** a *possible*
   northbound car (`possible_of`). The possible car is confirmed by B Box-2 or deeper,
   dropped by `_possible_gone`, and never starts an arterial stop. If the possible car is
   confirmed, the southbound car's crossing is restored.
3. **One-car-wide HuoShih mouth** (`_in_mouth`): while a car is in A Box-1/A Box-2/B Box-0,
   an A line there is that car, not a new car (path "(again)").
4. **C/D copy** (`_also_crossing`): the second camera's report of the same GuiLan crossing
   goes to the southbound car right behind only if it is at C/D/E Box-2 (`_ahead == 1`).
5. **Standing southbound car revived** (`_revive`) by its Box-2 at the exit.
6. **Parked car (stood 60 s) that moves again**: a box just behind it (`_behind_rear`) is
   that car moving backwards (rank 2), event "stood 60 s and moves again: backwards".

Verified on 10/26-10/31 with the PC settings: no southbound car reaches C/D/E Box-1 under
green (7 cases before); every northbound exit under 0x00 red; one message used for two
cars 21 -> 3 (left: B lines, 10/28 11:04:45, 10/29 12:53:47, 10/30 14:33:13). Cost:
0x02/0x03 red +410-550 s per day.

## 6. Decisions agreed with the user (keep them)

- Southbound countdown starts at **A Box-1**, not A Box-2 (user's choice; replay: never
  green at an exit, 0x02/0x03 red +9%).
- Northbound countdown stays at **C/D Cross-Line-2**, not C/D/E Box-2 (the user asked on
  10/28; replay: 8% of Box-2 candidates were nothing, Box-2 leads only ~1 s).
- Northbound end: kept as it was (A Cross-Line-2 / A Box-1, gone_s), incl. the STAND_S
  rule for a car waiting at A Box-1 to turn into HuoShih.
- **Keep the 60 s limit** (max_red). The user: "once it moves again, it is a new car and
  your program has to decide which way it will go". The 60 s limit was shown NOT to be
  the cause of the 10/28 12:40 case. **Except (12/08, the user):** a southbound car standing
  with C/D/E Box-1 reporting has its front in the GuiLan intersection, seen from every
  side, so 0x02/0x03 turning green is not unsafe: it is released after 20 s (rule u).
- **Rule t is kept** (the user, 12/08), although close to the rule declined on 11/21.
- **B-line keep-both (rule w, the user asked 12/12):** a B Cross-Line crossed while a car
  of the other direction is just past it is not a full new car (the user: a northbound car
  over B Cross-Line-2 blocks the one-car-wide part, so a southbound car with no A
  Cross-Line-1 before is unlikely); it is a possible car decided by the next messages.
  Not "no car at all": B Cross-Line-2 entries saved real northbound cars twice (12/10
  10:58:02, 11:23:04) after the GuiLan keep-both had wrongly dropped them.
- **No arterial stop for a mouth-only car** (a car that reaches A Box-2 but never passed
  A Cross-Line-1 and backs out to HuoShih: 10/30 12:22:59, 10/31 12:17:11, 13:26:48).
- **Keep-both** only at the GuiLan C/D Cross-Line-2 (roll-back vs new northbound car) and
  for C/D pairing; **not** at HuoShih.
- **C/D pairing**: the user agrees to pair C and D only within 1 s (3 s apart can be two
  cars). Done as keep-both: C and D within MULTI_CAMERA_S (3 s) are one crossing for the
  first car, and the second report is also given to a southbound car right behind it at
  C/D/E Box-2 (10/30 09:46:23: a 1 s D CL1 was the second car).
- A car is treated as backing out only if the program can clearly tell it is reversing out.
- **No workaround for Cross-Line misfires** (rejected fix 710e2477, reverted in 7396c169).
- The rejected 10/29 fixes (16:36 roll-back, 12:40 rear-box) were reverted; do not bring
  them back without asking.

## 7. Facts the user confirmed on site

- **F Box-1** is triggered by the car *behind* (at F Box-0 too) turning right, never by
  the car turning in.
- 10/28 16:36:40 A Cross-Line-1 at a northbound exit was a **misfire** (nowhere in the
  mouth can a car stand unseen for 17 s); ending the car then was right.
- Cars rocking at the GuiLan exit are **turning around** (reverse, then turn right), not
  backing out of the lane. Most "GuiLan back-out" stops on 10/29-10/30 were such cars.
- The IP-CAMs have **no "one crossing per vehicle" option**.
- The user will **adjust camera A's angle** on site (log after that still to come).
- **F Box-0** (12/05): moved so northbound cars leaving the lane toward F Box-2 do not
  trigger it, but it still fires for a northbound car turning toward F Box-1 (A Box-1 ->
  F Box-0 -> F Box-1) and for a southbound car backing out the way it nosed in. Only exits
  toward F Box-2 (A Box-1 -> A Cross-Line-2 -> A Box-1 -> F Box-2) avoid it.

## 8. Open questions (waiting for the user's decision: do NOT implement)

1. ~~Rear-box rule~~: **agreed 11/20, built in (f8d41076)**. A box just behind the boxes
   a car still covers is its own tail (lowest rank). Replay 10/26-11/16: 13 phantom cars
   fewer, same lights at every real exit, also with every F Box-0 message removed.
2. **Keep-both on the B Cross-Lines** (the 3 remaining one-message-two-cars cases above).
3. ~~10/28 12:40 leftover~~: the "seen outside = backed out" rule was **declined by the
   user 11/21** (one special case, not worth a rule). Do not bring it back.
4. **Camera B in the morning** (07:30-08:40 on 10/31): B/C/D silent until 07:38 (E 07:32),
   B missed a car at 07:59:22, B fired alone 07:41:57 and 5 times 08:05-08:35.
5. A log **after camera A's angle is adjusted**.
6. **Northbound car rolling back at HuoShih** (asked 11/21). Today a northbound car that has
   ended at HuoShih is never revived: A Box-2/B Box-0 after its end is "no car fits", A Box-1
   after a pause makes a new southbound car. Possible cases: 10/28 15:16:08, 10/29 08:38:15,
   10/31 12:35:12. The user moved F Box-0 (11/21) so exiting / rolling-back northbound cars
   do not trigger it; F Box-0 came before 841 of 844 southbound entries (old position), F
   Box-1/F Box-2 followed only 608 of 910 northbound exits. Moved around 13:45-14:00 on 11/21
   (last northbound exit seen by F Box-0 13:44:55; after it 1 of 29). Example 11/21 13:07:18-
   57 (northbound car out to F Box-2, back in A Box-1/A Box-2 27 s, out again; read as a
   southbound car, 0x00 green). Idea: such a report holds 0x00 for that northbound car too
   (keep both with the southbound car). Waiting for weekday logs with the new F Box-0.
7. **Lost limit** (fade_to_s 25 s): the user wants 3 s (11/21). Replay 10/26-11/16 with hold
   2 / fade 3: 458 cars lost (28 today), 22 real exits under green; 11/16 alone: 24 lost, 13
   of 171 real trips had a 3-4 s silence. 10 s / 15 s: one unsafe exit (10/28 10:09:14, a car
   silent 15 s in the old blind spot between B Box-2 and C/D/E Box-2). Advised: keep 25 s
   until logs with the new boxes show the longest silence of a real car. 20 s: same safety
   as 25 s on all logs; the user will set 20 s once 08999ed7 shows the Confidence boxes.
8. ~~Parked car moving back~~: **built 11/22 (ac9df112)**: its stop starts once it is two
   boxes back, or back in its entry mouth, whichever comes first (user's choice; a stop at
   the first move back gave a 60 s false 0x00 stop on 11/20 13:35:03).
9. ~~GuiLan keep-both gap~~: **built 11/22 (ac9df112, window 3 s since 1c81bcfb)**: a C/D
   Cross-Line-2 within 3 s after a southbound car's box showed it back in the exit from
   C/D/E Box-1 keeps both. Fixes 11/21 10:10:52 and 10:49:41, 10/28 15:23, 10/29 14:31,
   10/30 10:59.
10. **Camera A** missed a whole southbound car 11/20 09:37:03-05 (A Box-1, A CL1, A Box-2;
   B CL1 too). User 11/22: isolated case, record only and keep watching; no program change.
11. ~~GuiLan Box-1 rules~~ **built 11/23 (95eea501)**: a southbound car at C/D/E Box-1 with no
   C/D Cross-Line-1 ends once Box-1 and Box-2 are quiet 3 s, only if it reached C/D/E Box-2
   first (5 s / 8 s Box-1 time alone was rejected: 10/28 11:41 near-miss).
12. ~~GuiLan stop release~~ **built 11/23**: also when C/D/E Box-1 reported and Box-2 quiet 3 s.
13. ~~HuoShih mouth rule~~ **built 11/23**: a southbound candidate does not take a box a
   northbound car in the lane covers or has just behind it (11/21 12:03:45).
14. ~~Northbound roll-back at HuoShih~~ **built 11/23 (c0414021)**: A
   Box-2/B Box-0 3-30 s after a northbound car left at HuoShih, after a 3 s pause and with no
   F Box-0 since it left -> that car "possibly back" (holds 0x00/0x01) and a southbound
   possibility beside it; southbound deeper in -> drop the northbound; northbound boxes
   quiet 3 s -> it left again. 11/21 13:07: 0x00 red 13:07:31-13:08:04. 7 other times in 11
   days (real hesitations at the exit), ~7-10 s 0x00 red each; same lights at real exits.
   11/22 (F Box-0 moved all day): F Box-0 before 16/16 southbound entries, after 1/16
   northbound exits; F Box-1/F Box-2 after 15/16 northbound exits; no roll-back that day.
   11/23: real roll-backs at 12:55:30, 14:09:45, 22:14:44 (0x00 red while the car was back
   in the mouth, then out on HuoShih); 10:19:49 resolved as a southbound car by A CL1. The
   cancelled possibility now gives up its mouth boxes at once (else it hid the southbound
   car's back-out at 10:19:58).
15. **11/16 16:00:35** (not new, also live 6958870f and 730ab509): E Box-1 (GuiLan traffic)
   pulled southbound car #265 over C/D/E Box-2 into Box-1, so its own B Cross-Line-1 in the
   same second made car #266. Tested fix (ver/nojump): a southbound car does not jump over
   C/D/E Box-2 into Box-1. **Built 11/23 (c0414021).** It also ends 11/23 10:49:20's car
   (C Box-1 at 10:49:23) normally instead of lost after 25 s.
16. **11/22 log**: 21:04:23-22:06:42 no camera message at all, but the live program did not
   switch to V22 (replay with silent_alarm_min 60 does). Asked the user to check the
   silence setting. Camera A CL1 12/16 (75%) on 11/22 (86-88% on 11/20-21).
17. Agreed 11/23: look at new logs only; old logs are used only as a regression check.
18. **11/23 log, proposals waiting for the user** (all stages >= 98%, 200 S + 201 N exits,
   only fast-northbound all-red flags, 9 cars lost after 25 s in the new build vs 0-4 before):
   a. Northbound car backing out at GuiLan, GuiLan stop released by "C/D/E Box-1 quiet 3 s",
      but the car itself kept until lost (25 s more 0x00 red + 0x01 green): 11:08:34,
      11:21:47, 11:22:32. Cause: a Box-2 report right after the backwards Cross-Line-1 says
      "back in the lane", and "backed out" needs Box-1 still busy. Proposal: end the car when
      its GuiLan stop ends that way and nothing further in reported.
   b. 11:00:54: southbound car #382 rolled back from Box-1 (11:00:46) and stood in E Box-2;
      C/D Cross-Line-2 8 s later -> full northbound car, lost (27 s 0x00 red). Proposal: the
      keep-both "possible" car while that southbound car still stands in Box-2 after rolling
      back, not only within 3 s.
   c. Late A Cross-Line-1 (1-2 s after the car is already at B Box-1/B Box-2) plus the car's
      own F Box-0 / A Box-1 -> phantom southbound car, lost after 25 s (~15-25 s extra
      0x02/0x03 red): 13:20:31 (+13:20:56), 14:10:48, 14:35:57 (also 10/31 10:07:33,
      11/20 09:22:31). New since F Box-0 was moved (it now sees the car itself). Proposal:
      a southbound car made in the mouth within 3 s behind another one stays a mouth
      candidate until it reaches B Box-1 (dropped like a nose-in otherwise).
   d. Record only: 11:08:05 northbound phantom (previous car's B Box-2 tail + E Box-1/E Box-2
      GuiLan traffic; (a) would shorten it); 15:17 three cars meeting (B CL2 of one car
      confirmed another's possible car, ~23 s extra 0x00 red).
   **Tested together 11/24 (scratchpad ver/abc = c0414021 + a + b + c, script work/mkabc.py),
   waiting for the user:** a needs two more conditions (C/D/E Box-2 quiet 3 s; no line crossed
   in its direction since the stop began), else it ended a car that drove in again (11/20
   13:08:26) or still stood in C/D Box-2 (11/20 14:12:17). Result over 12 days: no
   interaction (the combined copy = the three single changes added, never at the same second),
   real exits and the no-F-Box-0 stress test identical, scenario tests no DANGER. Lost cars
   11/23 9 -> 2, 11/20 2 -> 0. Side effects: GuiLan green 3-4 s earlier at 11/23 09:51:44 and
   11/20 15:19:48 (the old code restarted a GuiLan stop right after releasing it); 11/21
   14:28:48 the car that backed out came in again as a new car (2 s countdown, out under 0x01
   green); a close convoy's second car counts at B Box-1 instead of A Box-1 (first car's red).

19. **11/24-11/25 logs (installed c0414021, fade 20 s) and the 11/26 build** (Claude decides
   now, rule 1): built a (with its two extra conditions), b, c from item 18, plus:
   - f: a southbound car that reached A Box-2/B Box-0 and backs out over A Cross-Line-2
     gets the 0x00 stop even if A Cross-Line-1 missed it (11/24 13:13:45 and 11/25
     10:53:06 backed onto HuoShih under 0x00 green; ~1-2 s of 0x00 red, 5-10 times a day).
   - i: B Box-0, B Box-1, B Box-2 in that order, unexplained, no northbound car -> a
     southbound car (camera A missed the whole car: 11/20 09:37:05, 11/24 14:09:17 left
     at GuiLan under green). B Box-0 + B Box-1 alone was 3 camera-B phantoms (10/31
     08:11:30, 08:35:13; 11/22 08:53:43), so all three are needed.
   - k: roll-back keep-both resolved as southbound only at B Cross-Line-1 or further; A
     Cross-Line-1 and B Box-1 come from the car rolling back too (the user's 11/23 10:19
     explanation; 11/24 17:29:02): GuiLan green at 10:19:59 instead of 10:20:25.
   Not built: e (end a backing-out southbound car on F Box-1/F Box-2 with the mouth quiet,
   the user's idea for 10:19) changed nothing on 14 days, k covers its case; h (a car that
   left keeps its box at C/D/E Box-1, fixes 11/24 10:23:05) made 11/25 10:52 13 s worse;
   g (A Cross-Line-1 while a car is in the mouth goes to it before a candidate, 11/24
   09:32:50) is a double-fired line = rule 5. Verified: 14 days, no rule interaction, real
   exits identical except the two dangerous ones fixed, scenario tests no DANGER, no-F-Box-0
   stress the same. Lost cars 11/23 9->1, 11/24 12->11, 11/25 8->5.
   Record only: 11/24 14:06-14:07 two-way jam (northbound car parked 60 s at B lines,
   0x00 green 14:07:12-21, out at 14:07:22 as 0x00 turned red); B Cross-Line-1 misfires
   while northbound cars pass (11/24 15:01:07, 16:45:29); camera A 11/24: A CL1 88%
   (suspect 14:45:59-14:59:10), whole cars missed 12:09:41 and 14:09:19; camera C 11/25:
   C CL1 72%, C CL2 77% (D covers); 11/25 11:31:21 C/D/E missed a car at GuiLan.

20. **11/26 log (still c0414021 that day) and the 11/27 build** (the user's suggestions):
   - m: a southbound car that never got past the mouth (no B Box-1, no B Cross-Line-1) is
     dropped 3 s after its last message, even after A Cross-Line-1 (the user: "verify a true
     southbound car with B CL-1"). 11/24 09:32: 4 real cars (4 A CL1, 4 B CL1) but car 3
     waiting at F Box-0 took car 2's A Box-1 at 09:32:31 -> one car too many (#199). Ends 8
     such phantoms 10-30 s earlier on 15 days.
   - j: a northbound candidate without C/D Cross-Line-2 is not made a car by B Box-2 less
     than 3 s after another northbound car was at B Box-2/B Cross-Line-2 (its tail; the
     user: "no 2nd C/D CL-2"). Fixes 11/25 09:52:33 (0x01 green 20 s less).
   - Not built: n (a southbound candidate may not take a mouth box a southbound car in the
     lane covers): right at 11/24 09:32 but wrong at 09:22:41 and 14:07 (a real second car's
     A Box-1 went to the first car and a northbound phantom followed).
   - A Box-2 out of HEALTH_ROUTE / SOUTH_ENTRY, so the user can switch A Box-2 off on
     IP-CAM-A (same spot as B Box-0) without an "A Box-2 suspect" alarm. When the user does,
     add a dated config_history line in the skill's config.json and drop A:B2 for later logs.
   Verified: 15 days, no interaction, real exits and no-F-Box-0 stress identical, scenario
   tests no DANGER. 11/26: 239 S + 242 N real exits, only fast-northbound all-red flags;
   left: B Cross-Line-1 misfires (16:26:51, 17:15:34; rule 5) and two-way meetings in the
   lane (10:29:42, 14:45:39, 18:13:17). 00:00:02 "fixed cycle: HTTP server not running" is
   the old instance stopping during the daily restart.

21. **11/27 log (f18909da, installed 11/27 01:28:52 - corrected by the user: not 58c99d12;
   live made a northbound car from B Box-2 at 14:24:33, which 58c99d12 would not) and the
   11/28 build:** 175 S + 179 N real exits, one flag (17:30:51 fast northbound all-red,
   safe); every camera stage >= 97% (A CL2 97%). Rule a fired 3 times as intended.
   - p: A Cross-Line-2 counts as a southbound car backing out also while the car is still
     placed at B Box-1 but its latest boxes are back in the mouth. 19:34:20 the line was
     ignored: no 0x00 stop for the car backing onto HuoShih, 0x02/0x03 red 20 s for nothing.
     Also 11/24 07:49 (0x00 stop now ends at F Box-2 instead of 18 s after the car left) and
     10:41 (stop 1 s earlier, 5 s shorter).
   - j improved: the late B Box-2 is not taken by the northbound candidate at all (it went to
     C/D/E side, then became a car 2 s later and stole the next real car's B Cross-Line-2 and
     exit: 14:24:33/14:24:44). Also prevents 11/23 11:08:05 completely.
   - Record only: B Cross-Line-1 misfire while a northbound car passed (16:23:49, rule 5);
     12:20:50 northbound car left with A Box-1 and A Cross-Line-2 both missed (20 s 0x00
     red); 11:18:30 two-way meeting; D Cross-Line-1 4 s after C Cross-Line-1 for one car
     makes an "unseen" southbound car (10:37:34, ~5 s red).
   - Skill config.json: config_history lines for the F Box-0 move (11/21) and A Box-2 off
     (11/28 03:38: use --drop A:B2 for later logs).
   Verified: 16 days, no interaction, real exits and no-F-Box-0 stress identical, scenario
   tests no DANGER (one backing scenario releases GuiLan 1 s later).

22. **11/28 log (Saturday; f18909da until 03:38, then 58c99d12; A Box-2 off from 03:38):**
   95 S + 95 N real exits, 0 flagged (live and replays). Every stage 100% except A CL2 98%,
   C/D/E Box-1 S 99%; A CL1 100% with A Box-2 off (one quiet day: judge on weekdays).
   10:44:20-23: a northbound car that had just left still "stood" at A Box-1 and took the
   next southbound car's A Box-1 and A Cross-Line-1; rule i made the car at B Box-2 (3 s
   later warning, exit under red). Lost: 11:37:01 B Cross-Line-2 1 s after a southbound
   car's B Cross-Line-1 (misfire, rule 5); 10:43:46 two-way meeting. No new rule.

23. **11/29 log (Sunday, very light; c9fa65e3 from 08:24:46):** 18 S + 18 N real exits, 0
   flagged (live and replay). Cameras fine (B CL1 missed once, 21:54:21; A CL1 18/18).
   08:36:30-39 a vehicle stood at A Box-1/B Box-0 without F Box-0 and left to HuoShih (F
   Box-2): counted as a southbound car, 9 s of 0x02/0x03 red; 19:53:16 a normal nose-in.
   No new rule.
   The user asked (11/30) why 08:36:28-32 A Box-1 did not start the car and why nose-ins get
   no 0x00 stop. Answer: F Box-0 at 08:36:20-23, then nothing for 3 s -> its candidate was
   dropped at 08:36:26 (candidate_s 3 s); A Box-1 from 08:36:28 had no F Box-0 before it, and
   A Box-1 alone does not start a car (HuoShih traffic brushes it); B Box-0 after A Box-1 did
   at 08:36:34. Nose-ins never had a stop: the stop is for a car that had been past A Cross-
   Line-1 / B Box-1 (or, since 11/26-11/28, backs over A Cross-Line-2 from A Box-2/B Box-0 or
   B Box-1); at GuiLan for a northbound car past C/D Cross-Line-2. A box-only back-out is seen
   only after its front box is quiet 3 s, when the car is already out (08:36:42 vs F Box-2 at
   08:36:41), so a stop there would only add HuoShih red. Decided: no change.

24. **11/30 log (Monday, busy; c9fa65e3):** 230 S + 227 N real exits; one flag. Cameras all
   >= 98% (A CL1 229/231 with A Box-2 off: good on a busy day). Rules a (2x), m (1x), f/p
   (A CL2 back-out stops, 5x) fired as intended. The scratchpad was wiped on 12/01; old logs
   must be uploaded again before the next all-day regression.
   - 14:59:30-15:00:11: a northbound car crossed C/D Cross-Line-2 at 14:59:30-31, then was
     unseen 22 s (between C/D/E Box-2 and B Box-2) -> lost after fade 20 s (14:59:52),
     0x00 green 14:59:57; it reported B Box-2 again at 14:59:55 but no car fits a lone B
     Box-2, so only B Cross-Line-2 at 15:00:07 made it a car: 0x00 red 15:00:09, car at A
     Box-1 15:00:10, out 15:00:11 under 0x01 red (1 s margin). Planned rule r: a lane box
     ahead of a car lost < 30 s ago that no other car explains brings that car back.
     Needs the old logs for the regression.
   - Record only: 14:43 dense southbound convoy with a car backing out and two northbound
     cars: 3 southbound cars lost (~20 s extra 0x02/0x03 red); 15:30:17 B Cross-Line-1
     misfire (rule 5); 17:41:07 and 14:51:58 northbound cars that left with B/A lines
     missed (20 s extra 0x00 red).

25. **12/01 log (c9fa65e3):** 204 S + 205 N real exits, flags only fast northbound all-red
   (safe). Cameras 99-100% (A CL1 203/204 with A Box-2 off). Rules: m 2x, a 1x, A CL2
   back-out stops 7x. No unseen-car case like 11/30 15:00 (rule r still wanted).
   - 14:29:41-14:30:30: southbound car #665 rocked over C/D Cross-Line-2 three times at the
     GuiLan exit; one possible northbound car was "confirmed" by B Box-2 at 14:29:46, the
     tail of northbound car #667 (out at 14:29:49) -> two phantoms lost after 20 s (~30 s
     extra 0x00 red). Planned: rule j also for possible cars (keep-both) - a B Box-2 less
     than 3 s after another northbound car was at B Box-2/B Cross-Line-2 does not confirm.
   - Record only: 11:29:01 one northbound car too many (#351/#353 shift), ~40 s extra 0x00
     red; 22:37:09 B Cross-Line-1 misfire while a northbound car passed (rule 5).
   - Waiting for the user's zip of the 10/26-11/29 logs to verify r and the j extension.

26. **12/02 build: rule r** (the user: replay only logs after A Box-2 off; 11/28-11/29 were lost
   in the reset, so 11/30 + 12/01, two busy weekdays): a box inside the lane (A Box-2/B Box-0,
   B Box-1, B Box-2) that no car explains, at or up to two boxes ahead of a car dropped as
   lost less than 30 s ago, brings that car back. 11/30 14:59:55: 0x00 stays red, out under
   0x01 green. Nothing else changes on 11/30/12/01 (also without F Box-0); scenario tests
   identical; made-up: unseen car comes back, a lost phantom is not revived by another car.
   Not built: rule j for possible cars - at 12/01 14:29 the B Box-2 reports (14:29:40-59)
   were most likely a southbound car waiting at B Box-2, so it only delayed the phantom by
   4 s and kept 0x02/0x03 red 6 s more at 14:28.

27. **12/02 log (still c9fa65e3 - corrected by the user: c3cdb4e5 runs from 12/03 00:00 TPE;
   a replay with c3cdb4e5 gives the same lights on 12/02) and the 12/03 build:** 245 S + 248 N real
   exits. Cameras >= 98% (A CL1 99%). Rules: m 3x, a 6x, A CL2 back-out stops 5x, roll-back
   2x, r 0x. 00:00:03 "fixed cycle: HTTP server not running" = the restart, harmless.
   - p fixed: 15:09:31 a southbound car at B Box-1 backed out over A Cross-Line-2, but A
     Box-1 and B Box-1 reported in the same second, so p (mouth report strictly newer)
     ignored the line: no 0x00 stop, 20 s of 0x02/0x03 red for nothing. Now the mouth report
     may be up to 1 s older. Only that moment changes on 11/30-12/02; checks identical.
   - 13:47:19-13:50:35: a car stood in C Box-2 (the GuiLan exit) 3.5 min, other southbound
     cars queued behind it (lost after 20 s, their boxes went to the first car). The 60 s
     limit released 0x02/0x03 at 13:48:12 and 13:49:48; when they pulled out at 13:50:35,
     GuiLan had only the 2 s countdown (GuiLan nearly empty then). Told the user; no change
     unless the user wants another limit for cars waiting in the GuiLan exit.
   - Record only: GuiLan-exit rocking southbound cars making possible northbound cars that
     fade after 20 s (10:30-10:31, 11:37-11:38): keep-both as designed.

28. **12/03 log (c3cdb4e5 from 00:00):** 194 S + 198 N real exits, flags only fast northbound
   all-red (safe). Cameras >= 97% (A CL1 99%, A CL2 97%). Rules: A CL2 back-out stops 5x,
   roll-back 1x (17:05:42, resolved), r 0x. 419808ec would change nothing on 12/03. Lost (3,
   ~20 s extra 0x02/0x03 red each): 11:14:54 A Cross-Line-1 and 16:31:16 B Cross-Line-1
   fired while northbound cars passed (misfires, rule 5); 15:27:51 a southbound and a
   northbound car passed each other, the northbound car's C/D/E Box-2 made the previous
   southbound car look rolled back, so it took the new car's C/D Cross-Line-1 (record).
   No new rule.

29. **12/04 build: rule q (asked by the user, an explicit exception to rule 5):** while a
   northbound car stands in the one-car-wide HuoShih mouth, A Cross-Line-1 makes no
   southbound car. "Stands in the mouth" = A Box-1/A Box-2/B Box-0 reported within 2.5 s
   and either in the lane after B Cross-Line-2 (the user's full series), or over A
   Cross-Line-2 but still standing at A Box-1. Not a car back after a roll-back. 12/03
   11:14:54: #382 had crossed A Cross-Line-2 at 11:14:44 but stood at A Box-1/B Box-0;
   the old 5 s linger had expired -> phantom, 46 s of 0x02/0x03 red; now none. Also 12/01
   14:23:12, 15:50:33, 15:58:14 (real car counted from its own A Box-1 3 s later).
   Two narrower drafts were wrong and fixed before building: without the A Cross-Line-2
   condition 12/01 14:06:47 (car left without the line, A Box-1 was the next southbound
   car) counted 8 s late; without the B Cross-Line-2 condition the no-F-Box-0 test put a
   southbound exit under green at 12/03 10:44:45 (a northbound car 1 s after D
   Cross-Line-2 had taken the southbound car's B Box-0) and the roll-back scenario lost
   2 s. Final: 11/30-12/03 real exits and no-F-Box-0 identical, scenarios identical.

30. **12/04 log (419808ec from 00:00):** 178 S + 177 N real exits, flags only fast
   northbound all-red (safe). Cameras >= 99% (A CL1 178/179, A CL2 176/177). Rules: m 2x
   (13:44:57 correct: car at A Box-1 + A Cross-Line-1 never went in), a 3x, A CL2 back-out
   stops 3x, roll-back 0x, r 0x. Lost (2): 10:42:21 a northbound car left without A
   Cross-Line-2 just as the waiting southbound car went in (camera miss; the program
   could not tell; 0x01 held ~25 s, safe); 15:52:32 B Cross-Line-1 fired while a
   northbound car passed (misfire, rule 5) -> phantom southbound car that later took the
   real one's trip, 0x02/0x03 red ~15 s extra. 11:10-11:11 a car stood 60 s in E Box-2 at
   the GuiLan exit (parked rule released it). B-E silent 07:04-07:54: no lane traffic.

31. **12/05 build: rule s (the user's 12/03 10:44:46 point):** at 10:44:42 a northbound
   car 1 s after D Cross-Line-2 (at C/D/E Box-2) took B Box-0/B Box-1 by jumping over a
   quiet B Box-2, because the ranking puts cars in the lane first; the southbound car at
   A Box-1 (#128) then had nothing past the mouth, its B Cross-Line-1 made a new car #131
   and m dropped #128. Now a northbound car jumping over a quiet B Box-2 (no message
   2.5 s) into B Box-1 comes last among the cars ahead, so a southbound car at A Box-1 /
   in the mouth takes it. A first draft (no jump at all) was wrong on 12/01 14:30:56: B
   Box-2 was busy with the leaving southbound car and the northbound car really was at B
   Box-1. Final: lights and events identical on 11/30-12/04, check.py the same, 23
   scenarios identical + new S1 (12/03 10:44 messages without F Box-0: one southbound car).

32. **12/05 log (5892fd88 from 00:00, Saturday):** 83 S + 85 N real exits, 0 flagged live.
   Cameras: every stage 100% except C/D CL1 83/84 and A CL2 84/85. 7a91685c would change
   nothing on 12/05. Rules: A CL2 back-out stops 5x, m/a/roll-back/r 0x. 09:57:56 the
   third of three southbound cars rocked at the GuiLan exit (C Cross-Line-1 and -2 in one
   second): a phantom exit car and a possible northbound car, both gone in 4 s, 0x00 red
   ~7 s (keep-both, as designed). Lost (1): 14:58:20, see item 33.

33. **12/06 build: rule t (mirror of rule a at HuoShih):** 12/05 14:57:59 a southbound car
   that had reached B Box-1 backed out: A Cross-Line-2 and B Box-0 in the same second (its
   front still in B Box-0), so "a message further in" said it did not back out; its 0x00
   stop then ended "seen outside at F Box-2" (14:58:03) but the car stayed in the lane
   until lost at 14:58:20 (0x02/0x03 red 17 s extra). Now, when a southbound car's
   HuoShih stop ends because it was seen outside (F Box-0 / F Box-1 / F Box-2), A Box-2/
   B Box-0 have been quiet gone_s, and since the stop began it neither crossed a line
   inwards nor reported past the mouth, the car is backed out. Verified: lights identical
   on 11/30-12/04, 12/05 only 14:58:06-14:58:22 (GuiLan green 17 s sooner); check.py the
   same; scenarios the same except "p S 10/28 12:40" (0x00 released at 86 s, not 90 s: the
   old engine re-armed a second stop for a car already seen at F Box-2) + new T1.
   rules_test.run() takes step/phase: T1 ticks once a second like the PC (with 0.5 s
   ticks the retreat rule ends that car anyway and the case does not show).

34. **12/06 log (7a91685c from 00:00, Sunday):** 24 S + 23 N real exits; flags only fast
   northbound all-red (18:48:14, 20:28:09, 20:45:49; car out 4 s after C/D Cross-Line-2,
   before 0x01 turned green; safe). Cameras 100% except F B0 23/24. 9fddc0dd would change
   nothing. Nothing lost. Record only: 5 "left the mouth" candidates (02:34, 18:02, 19:01,
   20:28, 20:46) were HuoShih cars passing straight, F Box-0 -> A Box-1 -> F Box-2 within
   0-2 s, each 0x02/0x03 red ~5 s; ending them on F Box-2 was not built (a car on HuoShih
   beside a real entering car can fire F Box-2, which would cut that car's warning).
   11:22:04-08 B Box-0 alone, then A Box-1 / A Cross-Line-2 / F Box-0: a nose-in backing
   out with A Box-1 and A Cross-Line-1 missed on the way in; no car made, nothing needed.
   20:44:05 A Cross-Line-1 and -2 in one second for a car driving in: held 3 s, back in at
   B Box-1, 0x00 red 2 s (as designed).

35. **12/07 log (9fddc0dd from 00:00, Monday):** 242 S + 247 N real exits. Cameras 100%
   except A CL2 241/247. Rules: a 4x, A CL2 back-out stops 4x, t/m/r/roll-back 0x.
   Lost (5, all safe): B Cross-Line-2 fired while southbound cars passed (10:39:11,
   11:02:48) and B Cross-Line-1 while northbound cars passed (11:16:59, 12:20:42):
   misfires, rule 5; 11:37:10 keep-both possible northbound car at a rocking GuiLan exit.
   **Flag 10:45:35:** southbound #313 stood ~65 s in the GuiLan exit (C Box-2, 10:44:29-
   10:45:34; E Box-1 busy the whole time); the 60 s limit released 0x02/0x03 (green
   10:45:33), the car pulled out at 10:45:35 during the new 3 s countdown, i.e. under
   GuiLan green. Same pattern as 12/02 13:47-13:50 and 12/04 11:10-11:11: every southbound
   car that stood 60 s in the GuiLan exit (3 in 11/30-12/07) was a real car waiting to
   merge, out 5-47 s after the release. Tested (not built): 180 s instead of 60 s for a
   southbound car in the GuiLan exit -> all three leave under GuiLan red; cost 0x02/0x03
   red +67 s (12/02), +45 s (12/04), +4 s (12/07); nothing else changes 11/30-12/07.
   **Asked the user** (the 60 s limit is their decision, section 6). **Answer (12/08):** not
   180 s; a car with C/D/E Box-1 reporting is in the intersection and seen from every side,
   so release it sooner, after 20 s (item 36).
   **Also asked:** rule t (item 33) is close to the "seen outside = backed out" rule the
   user declined on 11/21 (open question 3). **Answer: keep rule t.** It did nothing on
   12/07 because there every HuoShih stop ended with the car driving in again (4x) or
   already backed out the normal way (11:15:23); it only acts when the stop ends "seen
   outside" while the car is still held in the lane (12/05 14:58 only, so far).

36. **12/08 build: rule u (asked by the user):** a southbound car whose front is at C/D/E
   Box-1 (Box-1 reported within gone_s) and has not moved for max_red_exit (new setting,
   20 s) stops holding 0x02/0x03 ("has waited 20 s at C/D/E Box-1 (front in the GuiLan
   intersection, seen from every side)"), with or without C/D Cross-Line-1. While it stays
   in the GuiLan exit it then pulls out without taking the lights again (it was seen
   there); only if it moves back into the lane (B Box-2 or further) and comes forward
   again does it hold them as before. A car only in C/D/E Box-2 (blind spot) keeps 60 s
   (12/02 13:47-13:50 unchanged). 11/30-12/07: GuiLan green sooner at 11/30 13:53 (9 s),
   12/02 08:28 (13 s), 11:37 (21 s, a rocking car), 12/04 11:10 (34 s), 12/07 10:44 (40 s,
   and no red after #313 had left at 10:45:35); flags at real exits unchanged on every day
   (12/07 10:45:35 stays flagged by check.py: the car pulled out under GuiLan green, which
   the user accepts for a car seen in the intersection). 25 scenarios the same + new U1.

37. **12/08 log (9fddc0dd, Tuesday):** 217 S + 218 N real exits; flags only fast
   northbound all-red (7x, safe). Cameras 100% except C/D CL1 217/219, A CL2 215/218.
   63f6537d would change nothing. Rules: m 1x, A CL2 back-out stop 1x, t/a/r 0x.
   - 10:40:28 the southbound car's own second A Cross-Line-1 (it had crossed A
     Cross-Line-2 backwards at :25 and drove on) made #286 live, m dropped it 4 s later;
     the replay keeps it one car; no light change.
   - 13:53:46 southbound #647 lost 20 s (0x02/0x03 red ~20 s extra): a southbound and a
     northbound car passed, then a second A Box-1 / B Box-0 / A Cross-Line-1 / B
     Cross-Line-1 with no exit; unclear what it was (record only).
   - 14:35:07 two southbound cars 5 s apart: the first was ended 0 s before its C
     Cross-Line-1 (GuiLan traffic in E Box-1 counted as its Box-1), the second car's
     crossing then had no car (#769, "no camera saw it enter"); 0x02/0x03 red throughout.
   - 16:07:59 northbound #1000 lost 20 s (0x00 red ~18 s extra): item 38.

38. **12/09 build: rule v:** 12/08 16:07:56 two northbound cars 3 s apart; the first went
   B Box-2 -> B Box-1 -> B Box-0 and its B Cross-Line-2 came 1 s late, after its B Box-0,
   so the line went to the second car (at B Box-2, the line one step ahead); the second
   car's own B Cross-Line-2 at :59 then made a phantom. Now a B Cross-Line (either
   direction) within 2 s after a car in the lane went past the B lines without its own
   crossing is that car's late report, before any car behind it. 11/30-12/08: lights and
   events identical except 12/08 16:08:05-16:08:24 (no phantom, HuoShih green ~18 s
   sooner); flags the same; 26 scenarios the same + new V1.

39. **12/09 log (63f6537d, Wednesday, busiest so far):** 252 S + 263 N real exits; flags
   only fast northbound all-red (safe). Cameras >= 98% (B B0 S 252/255, C/D CL1 252/255,
   A CL2 257/263). 39f36e99 (rule v) would change only 14:12:34 (the same late B
   Cross-Line-2 pattern: no phantom, HuoShih green 6 s sooner). Rule u once (16:59:38,
   car out 2 s later, as intended).
   - 10:26-10:46 a jam at the GuiLan exit: southbound cars queued, rolled back over C/D
     Cross-Line-2 (possible northbound cars #380/#381 held HuoShih red ~40 s, keep-both as
     designed), northbound #393/#430 lost 20 s, #437 stood 60 s at C/D/E Box-2. Safe;
     record only.
   - 15:03:48 two southbound cars 7 s apart: C/D pairing gave the first car's D
     Cross-Line-1 also to the second; its real crossing at :55 then had no car. GuiLan
     red throughout (record).
   - 15:51:05 D Cross-Line-1 fired with D Cross-Line-2 for a northbound car coming in
     (misfire, rule 5): a 3 s phantom southbound exit.
   - 11:10:46 and 09:50:34: item 40 (11:10) / GuiLan-exit rocking (09:50, keep-both).

40. **12/10 build: rule s mirrored (s2):** 12/09 11:10:46 southbound #531 at B Box-1 took
   E Box-2 over a quiet B Box-2 (in-lane cars rank first) although a northbound car was at
   GuiLan about to come in; its own B Cross-Line-1 at :48 then made a phantom, GuiLan red
   ~20 s extra. Now a southbound car jumping over a quiet B Box-2 into C/D/E Box-2 comes
   last among the cars ahead, like the northbound jump into B Box-1 (rule s). Same cause
   found on 11/30 11:39:28 (phantom #457), 12/01 14:40:14 (phantom northbound car, then
   two northbound cars tracked 20-40 s late: HuoShih red ~70 s in a row) and 12/03
   16:31:15 (item 28 called the phantom a misfire: it was this). 11/30-12/09: those four
   fixed; 4 southbound cars end 1-2 s later (GuiLan red 1-2 s more); flags identical on
   every day; 27 scenarios the same + new "S2 S at B Box-1, N coming in at GuiLan".

41. **12/10 log (39f36e99, Thursday):** 235 S + 248 N real exits. Cameras >= 97% (D CL1
   97%, A CL2 245/249). 4700b8ff would change nothing on 12/10. Rule u 4x (3 in the
   10:22-11:04 GuiLan-exit jam). Flag (live): 12:10:53 southbound #692 crossed C
   Cross-Line-1 with its front in the intersection, waited ~28 s (GuiLan cars stood in
   D Box-0), released by rule u at 12:11:13 (GuiLan green 12:11:16), pulled out at
   12:11:22 under GuiLan green: the case the user accepted (12/08). Its D Cross-Line-1 at
   12:11:22 then made a phantom exit and a 3 s GuiLan countdown that was cancelled: item 42.
   Lost: 10:01:46 B Cross-Line-2 fired while a southbound car passed (misfire, rule 5);
   13:40:48 four southbound cars in a row, one exit not seen (GuiLan red 20 s extra);
   16:35:34 a northbound car rocked on the C/D lines (CL2, CL1 back, CL2 again 4-5 s
   later): its second crossing made a phantom, HuoShih red ~13 s extra. Not built: giving
   a re-crossing to the first car could hide a real second car (the dangerous failure).

42. **12/11 build: rule u follow-up:** a car released by rule u that is still in the GuiLan
   exit owns the other camera's C/D Cross-Line-1 when it pulls out, however long after its
   first crossing (before: only within 3 s). 11/30-12/10: only 12/10 12:11:22 changes (no
   phantom, no GuiLan countdown flash); flags the same; 28 scenarios the same + new U2.

43. **12/11 log (4700b8ff, Friday, busiest so far):** 263 S + 259 N real exits; flags only
   fast northbound all-red (safe). Cameras 100% except A CL2 249/259 (96%: 1-2 misses an
   hour all day, no outage; a missed A Cross-Line-2 only costs the 3 s A Box-1 end).
   00a13cf2 would change nothing on 12/11. No new rule; 00a13cf2 goes in on 12/13.
   Lost (10, all safe): B Cross-Line misfires while a car passed the other way (10:50:42,
   11:46:21, 15:57:01, 16:49:52; rule 5); keep-both possible northbound cars at a rocking
   GuiLan exit (10:40:39); queue / rocking at the GuiLan exit taking the next southbound
   car's exit (09:26:50 behind #183; 13:57:54: #941 revived by an incoming northbound
   car's E Box-2 took #943's C Cross-Line-1); 09:17:06 a northbound car crossed C/D
   Cross-Line-2 twice at the GuiLan entrance and backed out (same pattern as 12/10
   16:35:34, not built); 16:05:00 northbound exit without A Cross-Line-2. Phantom exits:
   10:49:12 D Cross-Line-1 3.0x s after C Cross-Line-1 of a car standing at the exit
   (just over the 3 s C/D pairing), 16:02:40 D Cross-Line-1 with D Cross-Line-2 for a
   northbound car (misfire). Rule u once (09:00:42, car out 1 s later).

44. **12/12 build: rule w, B-line keep-both (asked by the user):** 12/11 10:50:42, 15:57:01,
   16:49:52 B Cross-Line-1 while a northbound car that had just crossed B Cross-Line-2 was
   at B Box-1 / the B lines: the engine said "northbound car moving backwards" AND made a
   full southbound car (B Cross-Lines are entry lines, the backup for a missed A
   Cross-Line-1 / C/D Cross-Line-2; that was not keep-both). 11:46:21 the same the other
   way (B Cross-Line-2 1 s after a southbound car's B Cross-Line-1). 11/30-12/11: 19 such
   lines: all 8 southbound cars false (lost after 20 s, or 12/04 15:52:32 took a real car's
   trip 20 s later); of 11 northbound, 6 lost, 5 left at HuoShih, 2 of them real cars the
   GuiLan keep-both had wrongly cancelled (12/10 10:58:02, 11:23:04). Now: a possible car
   (possible_b), holding the lights; a car once two boxes past the B lines (southbound C/D/E
   Box-2, northbound B Box-0: B Box-2 / B Box-1 can be the rocking car's tail, first draft
   confirmed 10:50:45 and 15:57:06 wrongly); dropped once the other car went on its way
   (northbound into the mouth / southbound past B Box-2) and nothing ahead reported for
   gone_s (B Box-2 + C/D/E Box-2 / B Box-1 + B Box-0, any car's: a real car's box may go to
   the rocking car). Result 11/30-12/11: the 15 phantoms dropped in 3-8 s (red 4-9 s
   instead of ~23 s); every real northbound car confirmed and out with 0x01 green; 12/10
   10:57 the real car no longer blocked by a 60 s phantom (confirmed at B Box-2, out at
   10:58:07); flags identical on every day; 29 scenarios the same + W1-W3.

45. **12/12 log (4700b8ff, Saturday):** 141 S + 141 N real exits; flags only fast
   northbound all-red (safe). Cameras >= 99% (B B0 S 140/141, C/D CL2 140/141).
   626d1eba (from 12/13) would change only 11:11:50: B Cross-Line-2 1 s after a
   southbound car's B Cross-Line-1 (rule w case): the possible northbound car is dropped
   at 11:11:53 instead of fading at 11:13:00, and the real northbound car that came in at
   11:12:22 is confirmed at B Box-2 and out at 11:12:40 with 0x01 green (HuoShih green
   ~26 s sooner). Record only: 09:56:02 D Cross-Line-1 5 s after the C Cross-Line-1 of a
   car standing at the exit made a short phantom exit (GuiLan already red; as 12/11
   10:49:12). No new rule.

46. **12/13 log (626d1eba from 00:00, Sunday; first live day of rule w):** 26 S + 29 N real
   exits, 0 flagged live. Cameras 100%. No B-line keep-both case happened. 20:34:43 the
   HuoShih roll-back keep-both (rule k) resolved in 5 s as designed. 14:35:54-14:36:30 a
   southbound car stood ~35 s with its front in the GuiLan intersection (E Box-1 every
   second, E Box-2 now and then): ended, revived by E Box-2, ended, ... GuiLan green at
   14:36:08, countdown 14:36:10, red 14:36:12: item 47.

47. **12/14 build: rule x (follows the user's rule u reasoning):** a southbound car that has
   left and stands at C/D/E Box-1 is brought back into the GuiLan exit by a C/D/E Box-2
   message only once its Box-1 has gone quiet (last Box-1 more than 1 s before): while Box-1
   still reports its front is in the intersection, seen from every side, and the Box-2 is
   its rear (or a northbound car arriving). Box revivals happened 10-40 times a weekday,
   5-22 of them restarting a GuiLan countdown after the release; now 26->6 (12/07), 37->15
   (12/11). GuiLan red 55-115 s less per weekday (12/02, 12/07, 12/09, 12/11); phantom
   exits and lost cars unchanged; flags identical on all 14 days (11/30-12/13); 32
   scenarios the same + X1 (12/13 14:36 pattern).

48. **12/14 log (626d1eba, Monday, busiest so far):** 290 S + 290 N real exits; one flag, a
   fast northbound exit under all-red (safe). Cameras 100% except A CL2 285/290. First live
   rule w case: 10:06:27 B Cross-Line-2 1 s after a southbound car's B Cross-Line-1 -> a
   possible northbound car, dropped at 10:06:30; the southbound car left at 10:06:34 (as
   designed). b5e36c65 (rule x, from 12/15) on 12/14: box revivals 32 -> 12, GuiLan
   countdown restarts 19 -> 8, GuiLan red 85 s less, flags identical. Lost (record only):
   10:04:41 GuiLan keep-both possible northbound car at a busy exit, never confirmed (20 s
   HuoShih red); 17:06:01 after a northbound car's HuoShih roll-back (rule k) a car stood
   ~15 s in B Box-0..B Box-2 and went out over A Cross-Line-2 (the southbound car backing
   out or the northbound car leaving again: ambiguous), GuiLan red 20 s extra; 13:20:52 a
   short phantom exit. No new rule.

49. **12/15 log (b5e36c65 from 00:00, Tuesday; first live day of rule x):** 173 S + 177 N
   real exits, 0 flagged live. Cameras >= 97% (A CL1 171/173, B B0 S 172/173, A CL2
   172/177). Box revivals 6 (rule x). The program restarted at 23:32:49 without a stop
   line before it (last decision 22:48:14; asked the user whether that was them).
   Rule w once, 14:40:55, not cancelled: two southbound cars 3 s apart, the second rocked
   over B Cross-Line-2 at B Box-1; its later C/D/E Box-2 went to the first (leaving) car
   and its C Cross-Line-1 at 14:41:00 made a phantom exit, so it never "went on" and
   both it and the possible northbound car faded after 20 s (HuoShih red ~20 s extra).
   Not changed: dropping a possible northbound car without its partner going on could
   drop a real northbound car waiting at the B lines. 14:15-14:16 a queue at the GuiLan
   exit (southbound #673 lost, GuiLan red throughout). No new rule.

## 9. How to analyse a new log and verify a change

1. Upload: `B3_log_YYYY-MM-DD.txt` and `B3_decisions_YYYY-MM-DD.txt` (UTF-16 or UTF-8).
   Copy them into `traffic-light-shinkong/data/` (or a folder named by `B3_DATA`), keeping
   exactly those names.
2. Camera reliability: run the skill script (see SKILL.md):
   ```bash
   python .claude/skills/b3-camera-log-analysis/scripts/analyze_b3_log.py \
       traffic-light-shinkong/data/B3_log_2026-10-31.txt > /tmp/report.md
   ```
3. Program behaviour (from `traffic-light-shinkong/tools/`):
   ```bash
   python check.py live                 # live decisions: lights at every real exit
   python check.py ..                   # the same in a replay with the engine in ..
   python trace.py .. 2026-10-31 10:05:25 10:05:50 -t   # decisions + messages in a window
   python spans.py 2026-10-31 10:05:25 10:05:50         # raw zone activity in a window
   python summary.py OLD_DIR ..         # red seconds, cars, stops: old vs new engine
   python margins.py OLD_DIR ..         # exits that get less red warning with the new engine
   python rules_test.py ..              # scenario tests: no line may say DANGER
   ```
   OLD_DIR = a folder with an older engine, e.g.
   `mkdir -p /tmp/live && git show 730ab509:traffic-light-shinkong/smart_B3_engine.py > /tmp/live/smart_B3_engine.py`.
4. Before sending any changed .py file, replay all logs: check.py (every real exit at least
   as safe as the installed version), rules_test.py (no DANGER), the rule-interaction check
   (combined copy = the single changes added, scratchpad work/conflictn.py), and the
   light diff old vs new engine on every replayed day (only logs after A Box-2 was switched
   off, 11/28 03:38, are replayed; the user agreed 12/02).
   The no-F-Box-0 stress test is **discontinued** (the user, 12/05): F Box-0 also fires for
   northbound cars turning toward F Box-1 and for southbound back-outs (section 7), so a
   log without it is not a real failure to test against. Use such a copy only to reproduce
   a case the user points at.
5. Append a dated summary to `references/results-history.md`.
6. Report per the user's rule 3: first continue the open discussion, then each
   false/alarm item of the new log in time order, without repeating old points.

## 10. User-side to-do (as of 11/01)

- Register the B4 V22 autostart task (`install_autostart.ps1`, default script and name).
- Consider the signed python.org Python if Windows "Application Control policy has blocked
  this file" for uv's Python again.
- Adjust camera A's angle, then send a log.

## 11. Commit history of this period (engine)

| Commit | What |
|---|---|
| 83e8c00b | keep 0x00 red after a fast northbound car that left before 0x01 green |
| c735c00a | keep a waiting northbound car when the car before it stands at A Box-1 (STAND_S) |
| 730ab509 | F Box-0 straddle only at front 1; C/D pairing uses the path (**installed**) |
| 710e2477 | rejected by the user (16:36 roll-back, 12:40 rear-box) |
| 7396c169 | revert of 710e2477, with the user's approval |
| 6958870f | 11/01 agreed GuiLan exit / HuoShih mouth rules (installed by 11/15) |
| f8d41076 | 11/20 rear-box rule for every car in the lane (installed 11/21 05:50) |
| 08999ed7 | 11/21 shorter gone_s name (Confidence input boxes visible again) |
| ac9df112 | 11/22 parked car two boxes back; GuiLan keep-both after a box roll-back |
| 1c81bcfb | 11/22 keep-both window 3 s |
| 95eea501 | 11/23 GuiLan Box-1 rules + HuoShih mouth rule |
| c0414021 | 11/23 northbound roll-back at HuoShih + no jump into C/D/E Box-1 (installed 11/24) |
| f18909da | 11/26 rules a, b, c, f, i, k (item 19) |
| 58c99d12 | 11/27 rules m, j; A Box-2 out of the health check (item 20) (installed 11/28 03:38) |
| c9fa65e3 | 11/28 rule p, j improved (item 21) (installed 11/29 08:24) |
| c3cdb4e5 | 12/02 rule r (item 26) (installed 12/03 00:00 TPE) |
| 419808ec | 12/03 rule p same-second fix (item 27) (runs from 12/04 00:00) |
| 5892fd88 | 12/04 rule q (item 29) (runs from 12/05 00:00) |
| 7a91685c | 12/05 rule s (item 31) (runs from 12/06 00:00) |
| 9fddc0dd | 12/06 rule t (item 33) (runs from 12/07 00:00) |
| 63f6537d | 12/08 rule u (item 36) (runs from 12/09 00:00) |
| 39f36e99 | 12/09 rule v (item 38) (runs from 12/10 00:00) |
| 4700b8ff | 12/10 rule s mirrored (item 40) (runs from 12/11 00:00) |
| 00a13cf2 | 12/11 rule u follow-up (item 42) (never installed: superseded) |
| 626d1eba | 12/12 rule w, B-line keep-both (item 44) (runs from 12/13 00:00) |
| b5e36c65 | 12/14 rule x (item 47) (**latest**, runs from 12/15 00:00) |
| dbcfbabd, f499a3c0 | analysis notes (results-history.md) |

## 12. Mistakes made before (do not repeat)

- Making fixes without the user's approval (710e2477).
- Using one line message for two cars in an explanation (10/29 17:45:49: two cars cannot
  both cross A Cross-Line-1 in the same message).
- Contradicting yourself ("no car fits yet" vs "lost: no message for 25 s", 10/28 12:40).
- Checking safety only at the exit LINE: also check the moment a southbound car reaches
  C/D/E Box-1 (the cars that rolled back and left later).
- Counting rocking southbound cars as "GuiLan back-outs"; they are turning around.
- Judging with hindsight what the program could not know at that moment.
- Calling a rule "confirmed" from a replay (12/10): a log only confirms the engine that
  produced it; a replay of it with a newer engine is a test, not a confirmation.
