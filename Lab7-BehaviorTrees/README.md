# Lab 7: Implementing Behavior Trees with Python for Autonomous Agents

**Course:** BDA403-6N Agentic AI | **Class:** 6BDA | **Total Marks:** 10 | **Mode:** Individual  
**Scenario:** Campus Delivery Robot (`py_trees` 2.6.0 + Graphviz)

---

## Folder Contents
- `lab7_behavior_trees.ipynb` — Self-contained, executed notebook covering Tasks 1–5
- `outputs/tree_diagram.png` — Clean Behavior Tree diagram
- `outputs/tree_structure.txt` — Unicode tree printout
- `outputs/scenario_a_normal.txt` — 20-tick log for Case (a) Normal Delivery
- `outputs/scenario_b_low_battery.txt` — Tick log for Case (b) Low Battery at Start
- `outputs/scenario_c_obstacle.txt` — Tick log for Case (c) Obstacle on the Path

---

## Lab Tasks & Implementation

1. **Task 1 — Basic Tree (`Selector` + `Sequence`):**
   - **Conditions:** `BatteryOK`, `ParcelAvailable`, `PathClear`
   - **Actions:** `GoToDock`, `PickParcel`, `MoveToDestination`, `DeliverParcel`, `ReturnToDock`
   - **Root:** `Selector("Robot_Root", memory=False)` prioritizes `LowBattery_Recharge` over `Delivery_Mission`.
2. **Task 2 — Shared Blackboard:**
   - Stores `battery`, `parcel_status`, `obstacle`, `robot_position`, and `distance_remaining` on the `py_trees` blackboard (no global variables).
   - `MoveToDestination` returns `RUNNING` across 3 waypoints and reduces `battery` by `8%` each tick.
3. **Task 3 — Decorators:**
   - `Inverter` (`Invert_BatteryOK`): flips `BatteryOK` `FAILURE` (`battery < 20%`) into `SUCCESS` to trigger `GoToDock`.
   - `Retry` (`Retry_Route`, `num_failures=4`): keeps navigation `RUNNING` when `PathClear` fails due to an obstacle.
   - `OneShot` (`Run_Delivery_Once`, `ON_SUCCESSFUL_COMPLETION`): keeps the finished mission in `SUCCESS` for remaining ticks.
4. **Task 4 — Tick Loop & Visualisation:**
   - Runs `tree.tick()` in a loop (`20 ticks`, `0.5s` apart) and prints `py_trees.display.unicode_tree(tree.root, show_status=True)` after each tick.

![Campus Delivery Robot Behavior Tree](outputs/tree_diagram.png)

```text
[o] Robot_Root
    [-] LowBattery_Recharge
        -^- Invert_BatteryOK
            --> BatteryOK
        --> GoToDock
    -^- Run_Delivery_Once
        {-} Delivery_Mission
            --> ParcelAvailable
            --> PickParcel
            -^- Retry_Route
                [-] Navigate_To_Room
                    --> PathClear
                    --> MoveToDestination
            --> DeliverParcel
            --> ReturnToDock
```

---

## Task 5 — Test Scenarios & BT vs FSM Comparison

| Case | Initial State | Observed Behaviour | Final State | Log |
| :--- | :--- | :--- | :--- | :--- |
| **a) Normal Delivery** | `battery=85%`, `obstacle=False` | Picks parcel (Tick 1), moves 3 steps (`RUNNING`), delivers (Tick 3), docks (Tick 4), `OneShot` holds `SUCCESS` through Tick 20 | `49%`, `delivered`, `Charging Dock` | [`scenario_a_normal.txt`](outputs/scenario_a_normal.txt) |
| **b) Low Battery** | `battery=12%`, `obstacle=False` | `Invert_BatteryOK` triggers `GoToDock` (Ticks 1–2 → `100%`), then `Selector` switches to `Delivery_Mission` (Ticks 3–6) | `64%`, `delivered`, `Charging Dock` | [`scenario_b_low_battery.txt`](outputs/scenario_b_low_battery.txt) |
| **c) Obstacle on Path** | `battery=85%`, `obstacle=True` | `PathClear` fails on Ticks 1–2; `Retry_Route` returns `RUNNING` until obstacle clears on Tick 3, then completes by Tick 6 | `49%`, `delivered`, `Charging Dock` | [`scenario_c_obstacle.txt`](outputs/scenario_c_obstacle.txt) |

### BT vs FSM Comparison (174 words)
In **Case (a) normal delivery**, `BatteryOK` passed (`85%`), so the root `Selector` skipped `LowBattery_Recharge` and executed `Delivery_Mission`. `PickParcel` collected the parcel, `MoveToDestination` ran for three ticks (`85% → 59%` battery), `DeliverParcel` completed delivery at Tick 3, and `ReturnToDock` docked the robot at Tick 4 (`49%` battery), where `OneShot` held `SUCCESS` through Tick 20. In **Case (b) low battery (`12%`)**, `BatteryOK` failed, `Invert_BatteryOK` flipped it to `SUCCESS`, and `GoToDock` preempted delivery on Ticks 1–2 to recharge to `100%` before the `Selector` switched to `Delivery_Mission` on Tick 3. In **Case (c) obstacle on the path**, `PathClear` failed on Ticks 1–2, but `Retry_Route` returned `RUNNING` instead of aborting; once the alternate route cleared on Tick 3, delivery resumed and succeeded by Tick 6.

A **behavior tree** is far easier to extend than a **finite state machine (FSM)** because nodes are modular and decoupled via the blackboard. Adding a new priority (e.g., emergency stop or multi-parcel pickup) only requires inserting a subtree under the `Selector` or `Sequence`, whereas an FSM requires wiring new transitions across existing states.
