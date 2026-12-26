# UC8 Weekly Report: Week 11

Project: UC8, robotic arm conveyor pick-and-place with obstacle avoidance (UR10e, ROS 1 Noetic, MoveIt 1, Unity 2022.3)
Branch: `feat/week11` (repo `lnkduyy/VGU26-Project-UC8`), based on `main` after the M2 merge
Milestone context: M3 (dynamic obstacle avoidance) is due in Week 14.

> Draft for the team lead to compile. Per-member hours and the `fix/p1-p2` PR number are `TODO` because they were not available when this was written. All run results below were produced by the team on the lab machine and pasted into the write-up; none were re-run for this report.

## 1. Summary

1. **Cube in the MoveIt scene (lecturer's M2 feedback).** The target cube now exists in the MoveIt PlanningScene as a fixed-ID scene cube. It is added when a pose arrives, attached when Unity's `/ur10e/gripper_status` turns true after a grasp command, and removed after release or after 5 s without a pose. The change is merged into the task state machine and covered by unit tests and a live regression.
2. **Regression result.** 36 completed sorting cycles in two live runs: 36 grasp-true events, 36 release-false events, no `Fail: ABORTED` or `Failed to reach`, no hold, no failed blended descent.
3. **Milestone 3 plan.** A written plan for R9 (preliminary), R10 and R11 with decisions, a two-track schedule, a Week 12 checkpoint and five spikes. No M3 code has been written.
4. **Docs and PR.** Two ADRs, a glossary and a decisions list were written (Appendix A). They are not in the repo yet. PR #5 from `feat/week11` was merged into `main`.
5. **P1 and P2 fixed in the M2 code** (team agreed to change M2 code). Branch `fix/p1-p2`, section 2.6. P1 is also verified live; P2 is covered by unit tests only.

## 2. Cube in the MoveIt scene

### 2.1 Why

The only point from the lecturer's M2 review: the cube should also appear in the MoveIt scene, not only in Unity.

### 2.2 What the code did before

Read from `main` at `28371fc`, not run. Only static boxes were in the scene (table, conveyor body, bins, control box, wings). Grasp attach existed only in Unity. `/ur10e/gripper_status` was published by Unity but not used by the state machine. MoveIt's robot model ends at `tool0`, so the gripper fingers exist only in Unity.

### 2.3 Discovery run (Step 0)

- `/detected_object_pose` averages about 6 to 7 Hz, with gaps up to 1.66 s.
- `/ur10e/gripper_status` publishes on change only and is not latched.
- Unity's arm follows MoveIt's fake-controller motion (`/joint_states` goes to `unity_endpoint`); `/execute_trajectory/cancel` exists.
- Two `PREEMPTED` returns in earlier trials were assumed to be the stop commands from the test (not confirmed). The state machine treated each as a failed move.

### 2.4 Design

```text
ABSENT   --pose arrives-->                          IN_SCENE
IN_SCENE --gripper_status true after grasp cmd-->   ATTACHED
ATTACHED --gripper_status false after release cmd-> ABSENT
IN_SCENE --pose silent > 5 s-->                     ABSENT
IN_SCENE --missed grasp-->                          IN_SCENE (warn, keep cube)
```

- One fixed object ID, `scene_cube`. Pose updates are ignored while attached. A repeated identical pose refreshes the silence clock but does not re-send the box.
- Attach and detach follow Unity's status; the grasp command is only an intent (ADR `0001`).
- An unexpected status change (true with no pending grasp, false while attached with no release) only logs a warning. This goes beyond the plan.
- Structure: a ROS-free state module with unit tests (`scene_cube.py`), a thin MoveIt adapter (`scene_cube_adapter.py`), a smoke script, and hooks in `task_state_machine.py`.
- The planned check "descent with contact exceptions off, then on" was deferred to live cycles. Exceptions are added only if descent fallbacks become frequent.

### 2.5 Evidence

| Step | Result |
|---|---|
| State logic | 10 scene-cube tests plus 4 hold tests: 14 OK (run on `ec6abe2` and again after the merge) |
| MoveIt adapter | Smoke script: four OK read-backs, `SMOKE PASSED`; cube seen in RViz with a 20 s pause |
| Wiring, first live run | 13 cycles completed, no `Fail: ABORTED`, no `Failed to reach`, no hold. Command-to-status delay 68 to 164 ms. One blended descent failed (fraction 31.2%) and the 2-step fallback succeeded; cause unknown |
| Regression (Step 4) | 36 cycles in two runs, see below |
| Recordings (Step 5) | One RViz take per colour showing the cube appear, attach and disappear, plus a backup copy |

Regression counts (log greps, two runs):

| Count | Run a | Run b | Total |
|---|---|---|---|
| `CYCLE COMPLETED` | 16 | 20 | 36 |
| `on_status (True` | 16 | 20 | 36 |
| `on_status (False` | 16 | 20 | 36 |
| `Fail: ABORTED` or `Failed to reach` | 0 | 0 | 0 |
| `HOLD` | 0 | 0 | 0 |
| `Blended descent failed` | 0 | 0 | 0 |

- Colours from `Object:` lines: Blue 12, Red 9, Yellow 17. That is 38 lines for 36 cycles; the two extra are most likely cycles cut off when the run was stopped (not checked). The bar of at least 3 per colour was met, including Red (2 in the first run, 7 in the second).
- CSV columns unchanged: the `writerow` diff against `origin/main` prints 0.
- True and false counts equal the cycle count in both runs, so no cube was left attached at shutdown.
- An attached cube shows purple in RViz (the scene robot's colour). The orange cube seen earlier is the goal-state arm's copy. This is not a bug.

### 2.6 P1 and P2 fixes (M2 code, branch `fix/p1-p2`)

Both problems were found in section 5 of the first draft of this report and could have made the M3 reaction rules and metrics wrong.

**P1, a failed plan counted as success.** The last fallback in `move_cartesian_line` executed the result of `group.plan()` without checking it. Now a helper (`plan_result.unpack_plan`) checks the success flag and the trajectory length, and a failed plan returns `False` to the existing caller handling. Commit `7c0ce21`.

**P2, an interrupted cycle left the cube held.** Two cases are covered, decided by the team:

- A move that fails while carrying, on the MOVE_TO_BIN chain leg (planning or `execute()`), now enters the M2 `HoldGate`. The cube stays attached, the hold is reported, and the same leg is retried after `/uc8/reset_hold`. Before, the cycle fell into the failure path and released the cube wherever the arm was.
- A cycle that starts while the scene cube is already ATTACHED enters a reported hold. `/uc8/reset_hold` then publishes a gripper release and detaches the scene cube; the next pose re-adds it. Commit `af194ab`.

Out of scope: the operator stop (`PREEMPTED`), which M3 redefines, and carrying a held cube to its bin (its colour is not tracked after a restart).

| Check | Result |
|---|---|
| Unit tests | 23 OK: 5 plan-result (new), 4 hold-while (new), 10 scene cube, 4 hold |
| Regression on the fixed code | 41 cycles completed, 41 `on_status (True`, 41 `on_status (False`, 0 `Fail: ABORTED` or `Failed to reach`, 0 `HOLD`, 0 `execute_failed`, 0 `Fallback plan failed`. `Object:` lines: Blue 15, Red 9, Yellow 18 (42 lines for 41 cycles; the extra one is probably a cycle cut off at shutdown, not checked). CSV `writerow` diff against `main`: 0 |
| P1 forced live test | A blocker box was added at the pick zone in the MoveIt scene. In 8 of 8 forced trials the log shows `Blended descent failed`, then `Fallback plan failed, not executing.`, then `CYCLE INTERRUPTED at step [DESCENT]`. None reached GRASP. After the blocker was removed, the next 2 cycles completed. The 10 rows from that session (8 forced failures plus the 2 cycles after removal) were cut from `trials_m2.csv` (271 to 261 rows, backup kept), so they are not in the M2 or M3 trial counts |

Limits:

- P2 was not exercised live. The hold on a failed carrying leg and the hold at cycle start are covered by unit tests only. The hold at cycle start cannot be forced without editing the code, because a restart clears the scene cube.
- The hold-on-failure applies only to the MOVE_TO_BIN chain leg. The 4-leg fallback after it is now unreachable (not deleted). The escape lift still ignores its own result.
- The blocker test shows that a failed descent plan stops the cycle. It does not show every call site of `plan()`.
- `grasp_success` is still command-based.

## 3. Milestone 3 plan

Plan only. Written 2026-12-16 in `m3-plan.md`.

- **Acceptance:** R10 (moving obstacles in the PlanningScene with a stale timeout) and R11 (stop, replan from the real state, resume or hold) with at least 20 trials, plus a preliminary R9 evaluation (picking from a moving belt). Continuous picking is required at the Final (Week 15).
- **Key decisions:** obstacles are varied-shape non-target items on the belt, avoid-only; the belt keeps running (about 0.1 m/s for the 20+ trials, a speed ramp as a separate R9 evaluation); detection checks the remaining trajectory with `/check_state_validity` against swept boxes; moving pick is intercept and wait; the gripper is an approximate box on `tool0`; ground truth comes from a Unity contact logger with minimum clearance; before the grasp the target is abandoned, after the grasp the chain (RRTConnect, then BiTRRT) replans and `HoldGate` takes over if it fails.
- **Schedule:** two parallel tracks (tracking and obstacles), joined in Week 13, trials in Week 14, checkpoint at the end of Week 12.
- **Spikes before the design is locked:** S1 validity-service latency, S2 abort-to-stop delay, S3 Unity grasp-detection radius, S4 gripper finger geometry, S5 arm-versus-item contact callbacks. Also the Unity-to-ROS clock offset.
- **Constraint carried over from this week:** the scene cube's ID is reserved; the M3 scene sync must never add, move or remove it.

Owners and the checkpoint pass numbers are proposed, not agreed.

## 4. Docs and PR

Written this week: two ADRs, a glossary and a decisions list. The team has not uploaded separate ADR, glossary or decisions files since Week 8, so their text lives in Appendix A of this report, which is in the repo. The numbering (ADR 0001 and 0002, C1 to C7, H1 to H4) was chosen for this report to avoid clashing with the Q numbers of the M3 plan, the D numbers of M2 and the F numbers of the lecturer feedback. PR: #5 `feat/week11` into `main`, merged. The PR body used the summary, evidence and merge danger template.

The full text is in Appendix A.

## 5. Findings and open problems

- **P1, fixed on `fix/p1-p2`, verified live** (section 2.6). A failed fallback plan is no longer executed.
- **P2, fixed on `fix/p1-p2`, unit-tested only** (section 2.6). A failed carrying leg and a cube held at cycle start now hold instead of dropping the cube. The operator stop is left to M3.
- `grasp_success` is still command-based, not verified object state.
- The missed-grasp path was not run live: every grasp in the regression was confirmed by a status true.
- A Unity stop mid-cycle was not tested. One earlier trial had a release command without a status false; Unity was said to be stopped then (unverified).
- The risk that an attached cube resting on the belt is seen as touching `conveyor_body` did not occur in 36 cycles, but is not ruled out.
- The scene cube covers the target cube only; finger collisions are invisible to MoveIt.
- Whether the `/home/kduy/...` path fixes are on the branch was not checked.

## 6. Not done this week

- Any M3 code and all five spikes.
- Forcing the P2 paths live (unit-tested only) and merging `fix/p1-p2`.
- Contact exceptions (not needed so far).
- Verifying that the cube lands in the bin.

## 7. Risks for M3

1. Integration crunch: the two tracks join in Week 13 with almost no slack. The Week 12 checkpoint is the mitigation.
2. Unity and ROS clocks differ; a wrong offset shifts every predicted pick point.
3. The gripper box and extra scene objects could regress M2 descent or transit planning; re-run the per-colour regression after adding them.
4. Swept boxes are conservative, so false stops will occur and are reported, not hidden.
5. P1 and P2 are fixed on `fix/p1-p2`; if that branch is not merged before the M3 trials, reaction rules and metrics can be wrong.

## 8. Plan for Week 12

Proposed, not yet agreed by the team. Checkpoint at the end of the week: 5 consecutive picks on the running belt at 0.1 m/s, each confirmed by `gripper_status`, and a dry-run watchdog firing on a scripted intruder.

1. Spikes S1 to S5 and the clock offset measurement (first, cheap).
2. Tracking track: stamped pose on a new topic (keep `/detected_object_pose` unchanged), `ConveyorStatus`, velocity estimator against Unity truth, predictor, TRACK phase at 0.1 m/s.
3. Obstacle track: item variants in the Unity spawner, Obstacle Stream publisher, scene sync node, gripper box, swept boxes.
4. Merge `fix/p1-p2` (P1 and P2).

## 9. Team log

| Member | Work this week | Hours |
|---|---|---|
| Lê Ngọc Khang Duy | TODO | TODO |
| Lê Trí Dũng | TODO | TODO |
| Nguyễn Mạnh Khôi | TODO | TODO |
| Phạm Khắc Uy | TODO | TODO |

Commits: `1d11918` scene cube state logic with unit tests, `be7e9a6` scene cube MoveIt adapter and smoke script, `ec6abe2` wire scene cube into the state machine, `a252b22` merge of `main` into `feat/week11`, `ff97eb6` first draft of this report (cube-in-scene). PR #5 merged as `1034e3b`. P1 and P2 on branch `fix/p1-p2`: `7c0ce21` (P1), `af194ab` (P2), PR TODO.


## Appendix A: ADRs, glossary and decisions

Text of the project documents written this week. They are not separate files in the repo yet; the paths are where they would go. ADR 0001, the first five glossary terms and C1 to C7 come from the cube-in-scene plan. ADR 0002, the last two glossary terms and H1 to H4 cover the P1 and P2 fixes. The numbering is ours.

### A.1 ADR 0001 (proposed path `docs/adr/0001-moveit-follows-unity-grasp-feedback.md`)

```markdown
# MoveIt follows Unity grasp feedback

Status: accepted (2026-12-16)

The target cube is modelled in the MoveIt planning scene. It is attached when Unity's `/ur10e/gripper_status` becomes true after a grasp command, and detached when it becomes false after a release. The grasp command is only an intent.

Why: Unity decides whether the grasp physically happened. Attaching on the command made MoveIt able to disagree with Unity after a missed grasp, an interrupted cycle or an unexpected drop.

Consequence: a missed grasp leaves the cube in the scene and is re-detected next cycle (stop-and-pick only; on a running belt it leaves, and the pose-silence rule removes the scene cube). The status topic is change-only, so the scene logic keeps the last value. `grasp_success` is still command-based and is out of scope here.
```

### A.2 ADR 0002 (proposed path `docs/adr/0002-hold-on-carrying-failure.md`)

```markdown
# Hold, do not drop, when a carrying move fails

Status: accepted (2026-12-18)

When a move fails while the arm carries the cube (the MOVE_TO_BIN chain leg), the state machine enters the M2 `HoldGate`. The cube stays attached, the hold is reported, and the same leg is retried after `/uc8/reset_hold`. A cycle that starts with the scene cube already attached also enters a hold; `/uc8/reset_hold` then publishes a gripper release and detaches the scene cube.

Why: the old failure path released the gripper wherever the arm was, which dropped the cube mid-air and left Unity and MoveIt disagreeing about what is held (P2). The hold reuses the M2 mechanism and needs no new motion. Releasing on reset gives the operator a way out, because nothing on the ROS side can free a held cube otherwise.

Consequence: the line waits for an operator after such a failure. The belt keeps running during the hold. The operator stop (`PREEMPTED`) is not covered; M3 redefines it as a distinct outcome. Carrying a held cube to its bin is not done, because its colour is not tracked after a restart.
```

### A.3 Glossary (proposed path `GLOSSARY.md`)

```markdown
**Target cube** — the one cube at the pick zone whose pose arrives on `/detected_object_pose` and that the arm picks this cycle. Other cubes on the belt are not modelled in MoveIt.

**Scene cube** — the MoveIt `CollisionObject` that represents the target cube in the PlanningScene. It exists from detection until the release is confirmed.

**Grasp feedback** — Unity's `/ur10e/gripper_status` (`Bool isHolding`, published on change only). It is the source of truth for whether the cube is held. `/ur10e/gripper_command` is only an intent.

**Attached** — the scene cube is an `AttachedCollisionObject` on the arm's tool link. It happens when grasp feedback turns true after a grasp command, and ends when it turns false after a release. It is separate from Unity's own parenting of the cube to `tool0`.

**Planning scene** — MoveIt's model of the world. **Unity scene** — the simulated world. They are two models, and this task keeps the target cube consistent between them. MoveIt's robot model ends at `tool0`; the gripper fingers exist only in Unity.

**Hold** — the stop state of `HoldGate`. The arm stays still, the reason is reported, and `/uc8/reset_hold` clears it. Used for a blocked transit leg (M2), a failed move while carrying, and a cube already held at cycle start.

**Held at start** — a cycle begins while the scene cube is ATTACHED, so the previous cycle ended with the cube still held. The system holds; `/uc8/reset_hold` publishes a gripper release and detaches the scene cube.
```

### A.4 Decisions (proposed path `docs/decisions.md`)

Cube-in-scene (C1 to C7 here; Q1 to Q7 in the cube-in-scene plan):

| # | Decision |
|---|---|
| C1 | Only the **target cube** goes into the MoveIt scene. |
| C2 | It appears at detection. Gripper-cube contact is allowed during descent and grasp. It is attached on grasp. |
| C3 | Build cube-in-scene first. Run the M3 abort-spike commands alongside it (read-only). |
| C4 | MoveIt attach/detach **follows Unity's `gripper_status`**. The grasp command is only an intent. |
| C5 | Missed grasp (status not true in time): warn, do not attach, continue the cycle as today. The cube stays at the pick zone and is re-detected next cycle (stop-and-pick only). |
| C6 | Evidence: one RViz recording per colour, plus 3 regression cycles per colour. |
| C7 | One fixed-ID scene cube. Ignore pose updates while attached. Remove on confirmed release, or after the pose stream goes silent. |

P1 and P2 fixes (2026-12-18):

- **H1.** P1: a failed plan from `group.plan()` is never executed; `move_cartesian_line` returns `False`. Proven by a unit test and a forced live descent failure.
- **H2.** P2 scope: a failed move while carrying and a cube already held at cycle start. The operator stop (`PREEMPTED`) is left to M3.
- **H3.** A failed carrying leg reuses `HoldGate`: hold, keep the cube attached, retry the leg after `/uc8/reset_hold`. See ADR 0002.
- **H4.** Held at cycle start: report a hold; `/uc8/reset_hold` publishes a gripper release and detaches the scene cube.
