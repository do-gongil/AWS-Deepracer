# AWS-Deepracer

![Python](https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white)
![NumPy](https://img.shields.io/badge/NumPy-013243?style=flat-square&logo=numpy&logoColor=white)
![AWS DeepRacer](https://img.shields.io/badge/AWS-DeepRacer-FF9900?style=flat-square)
![Result](https://img.shields.io/badge/2025%20Championship-Qualifier%2025th%20%C2%B7%20Final%2011th-FFB000?style=flat-square)

English · [한국어](README.ko.md)

Competition code for AWS DeepRacer.
The optimal racing line for each track (coordinates, target speed, segment time) is embedded in the reward function, and the reward is computed from line deviation, speed difference, heading, and projected lap time.

**Result:** 2025 Chuncheon AWS DeepRacer Championship - Team T.V. - **25th in the qualifier, 11th in the final.**

## Demo

### Final — Smile Speedway

https://github.com/user-attachments/assets/9c1f7fce-4877-4409-a1b3-1ebe5970a81f

640×480 · 21 s · [original file](media/dh-best.mp4)

### Qualifier — Spain track

https://github.com/user-attachments/assets/fc6d0c31-de34-4c06-9008-8e11ec8a58fc

640×480 · 27 s · [original file](media/aws_%EC%98%88%EC%84%A0.mp4)

### Racing line — qualifier Spain track · final Smile Speedway

![Qualifier Spain track racing line](analysis/raceline_spain.png)
![Final Smile Speedway racing line](analysis/raceline_smile_speedway.png)

### Racing line · target speed (A to Z Speedway analysis)

![Racing line](analysis/raceline.png)
![Target speed per segment](analysis/speed.png)

## How it works

The flow of `Reward.reward_function` in `qualifier_spain/` · `final_smile_speedway/reward_function.py`. The two files share the same structure; only the `racing_track` array and the time constants differ.

```mermaid
flowchart LR
    TRACK["racing_track<br/>[x, y, speed, time] 84 points / 257 points"]
    P["DeepRacer params<br/>x, y, heading, speed<br/>steps, progress, track_width"] --> NEAR["closest_2_racing_points_index<br/>2 closest racing line points"]
    TRACK --> NEAR
    NEAR --> DIST["dist_to_racing_line<br/>distance reward"]
    NEAR --> SPD["difference from optimal speed<br/>speed reward"]
    NEAR --> DIR["racing_direction_diff<br/>direction difference &gt; 30° → 1e-3"]
    NEAR --> TIME["projected_time<br/>projected lap time → step reward"]
    DIST --> SUM["reward sum"]
    SPD --> SUM
    TIME --> SUM
    DIR --> SUM
    P -->|"progress == 100"| FIN["finish reward"]
    FIN --> SUM
    SUM -->|"all_wheels_on_track == False → 1e-3"| OUT["reward"]
```

## Folder structure

```
AWS-Deepracer/
├── qualifier_spain/
│   └── reward_function.py         Qualifier — Spain track racing line, 257 points
├── final_smile_speedway/
│   ├── reward_function.py         Final (last version) — Smile Speedway racing line, 84 points
│   ├── rnd2_reward.py             Final round 2 — obstacle avoidance reward
│   └── dh_reward.py               Simple baseline reward
├── tools/
│   └── visualization.py           Plots the racing_track array
├── analysis/                      2 per-track racing line PNGs · 6 PNGs of the A to Z Speedway analysis
├── media/                         2 driving video mp4 files
├── LICENSE
└── .gitignore, .gitattributes
```

## Reward functions

The qualifier and the final use **different tracks, so the reward functions differ.** They are not interchangeable. The final track had 3 obstacles on it (outer lane at 25% of the track, inner lane at 50%, outer lane at 75%).

### `qualifier_spain/reward_function.py` — Qualifier
- 534 lines, qualifier period 2025-09-06 to 09-12
- Embeds the **257-point** optimal racing line for the **Spain track**
- `class Reward` structure. Each point is `[x, y, speed, timeFromPreviousPoint]`
- Finds the 2 racing line points closest to the current position and computes the reward from deviation distance, speed difference, and heading

### `final_smile_speedway/reward_function.py` — Final (last version)
- 359 lines, final period 2025-09-13 to 09-19
- Embeds the **84-point** optimal racing line for **Smile Speedway** (the qualifier line is 3x finer)
- Same `class Reward` structure as the qualifier, but the line resolution and speed profile were recomputed

### `final_smile_speedway/rnd2_reward.py` — Final round 2 (obstacles)
- 208 lines, 2025-09-15
- Not racing line following, but an **obstacle avoidance** reward function based on `objects_location`
- For the round with 3 static obstacles placed on the track

### `final_smile_speedway/dh_reward.py` — Simple version
- 48 lines, 2025-09-14
- Minimal implementation using only `all_wheels_on_track` · distance from the center line · speed · heading. For baseline comparison

### Parameters

Constants and weights hardcoded in the code. Copied as-is from each file.

**Racing line following** — `qualifier_spain/reward_function.py`, `final_smile_speedway/reward_function.py` (same constants in both files; only the racing line array differs)

| Constant / condition | Value | Role |
|---|---|---|
| Base reward | `1` | Starting value at every step |
| `DISTANCE_MULTIPLE` | `1` | Weight of the racing line distance reward `max(1e-3, 1 − dist / (track_width·0.5))` |
| `SPEED_DIFF_NO_REWARD` | `1` | Speed reward is 0 if the difference from the optimal speed exceeds this value (m/s). Within it, `(1 − (diff/1)²)²` |
| `SPEED_MULTIPLE` | `2` | Speed reward weight |
| `REWARD_PER_STEP_FOR_RAPID_TIME` / `_FASTEST_TIME` | `1` | Upper bound of the step reward based on projected lap time |
| `STANDARD_TIME` | `37` s | Reference lap time the model achieves easily |
| `RAPID_TIME` / `FASTEST_TIME` | `27` s | Target lap time |
| `REWARD_FOR_RAPID_TIME` / `_FASTEST_TIME` | `1500` | Finish reward when `progress == 100`: `max(1e-3, −1500/(15·(37−27)) · (steps − 37·15))` |
| Step rate | `15` steps/s | Converts `steps` → elapsed time |
| Direction difference cutoff | `> 30°` | Reward `1e-3` if the heading differs too much from the racing line direction (spins, etc.) |
| Low speed cutoff | `> 0.5` m/s | Reward `1e-3` if this much slower than the optimal speed |
| Off track | `all_wheels_on_track == False` | Final reward `1e-3` |

(Only the names differ: `FASTEST_*` in the qualifier file, `RAPID_*` in the final file.)

**`final_smile_speedway/rnd2_reward.py`** — weighted average of stepwise scores per item

| Item | Range → score | Weight |
|---|---|---|
| Immediate failure | `is_crashed` / `is_offtrack` / wheels off track → returns `1e-3` | — |
| Center line keeping (`distance_from_center / track_width`) | ≤0.1 → 2.5, ≤0.25 → 2.0, ≤0.4 → 1.5, ≤0.5 → 1.0, otherwise 0.1 | `3.0` |
| Direction alignment (waypoint direction − heading) | ≤10° → 2.0, ≤15° → 1.5, ≤25° → 1.0, otherwise 0.5 | `2.5` |
| Speed | 2.4–3.5 → 2.0, 1.8–2.4 → 1.5, 1.2–1.8 → 1.2, >3.5 → 1.0, <1.2 → 0.8 | `2.0` |
| Obstacle (distance to the next obstacle in the same lane) | <0.5 m → 1e-3, <1.0 → 0.3, <1.5 → 0.6, <2.0 → 1.2, otherwise 2.0. Other lane 1.8, on exception 1.5 | `5.0` |
| Steering | ≤10° → 1.5, ≤20° → 1.2, ≤26° → 1.0, otherwise 0.7 | `1.5` |
| Progress | ≥97% → 3.0, ≥90 → 2.0, ≥75 → 1.5, ≥50 → 1.2, ≥25 → 1.0, otherwise 0.5 | `1.0` |
| Normalization | Weighted sum ÷ `15.0` | — |
| Progress multiplier | >90% ×1.3, >75% ×1.15, >50% ×1.05 | — |
| High-speed safety bonus | Speed ≥2.5 and center ratio ≤0.2 and obstacle score ≥1.5 → ×1.2 | — |
| Clamp | `[1e-3, 20.0]` | — |

**`final_smile_speedway/dh_reward.py`**

| Item | Value | Role |
|---|---|---|
| Base reward | `1.0` | Starting value |
| Off track | Wheels off track → returns `1e-3` | — |
| Center line | `+ 1.5 − (distance_from_center / (track_width/2))^(1/4)` | Adds more the closer to the center (formula from the third-party `matthew.py`) |
| `SPEED_THRESHOLD` | `2.9` m/s | `+2.0` if at or above |
| `DIRECTION_THRESHOLD` | `10.0°` | `+1.0` if the difference between waypoint direction and heading is smaller than this, otherwise reward `×0.7` |

## Analysis

`analysis/` — A to Z Speedway track analysis (2025-08)

| File | Description |
|---|---|
| `raceline_spain.png` | Qualifier Spain track racing line (colored by target speed). Track borders from `Spain_track.npy` in [deepracer-race-data](https://github.com/aws-deepracer-community/deepracer-race-data) |
| `raceline_smile_speedway.png` | Final Smile Speedway racing line (colored by target speed) and the 3 obstacle positions. Track borders from `2022_summit_speedway_ccw.npy` in the same repository |
| `a_to_z_track_waypoints.png` | Track waypoint distribution |
| `a_to_z_record_line.png` | Recorded driving line |
| `raceline.png` | Computed optimal racing line |
| `speed.png` | Target speed per segment |
| `s_v_action.png` | Action space (steering angle × speed) |
| `s_v선도.png` | s-v diagram |

## Tools

`tools/visualization.py` — plots the `racing_track` array embedded in the reward function with matplotlib. Used to visually check the racing line and segment speeds.

## Not in this repository

| Item | Reason |
|---|---|
| 4 trained models `*.tar.gz` (87MB) | Size. Can be regenerated by retraining |
| `RaceLine_Speed_ActionSpace.ipynb` / `.py` | **Third-party** — ai-castle course material. The original is [dgnzlz/Capstone_AWS_DeepRacer](https://github.com/dgnzlz/Capstone_AWS_DeepRacer/tree/master/Compute_Speed_And_Actions), which contains an Eric Koch (2014) copyright notice |
| `matthew.py` | **Third-party** — USYD 2020 Qualifier, Team IndestruciRacer (Matthew Suntup, Georgia Markham, Ashan Abey) |
| `Tandetzky.py` | **Third-party** — reward function published in the DeepRacer community |
| `Reward_Signal_Design_for_Autonomous_Racing.pdf` | Copyrighted paper |
| Track waypoint `.npy` | Available from [aws-deepracer-community/deepracer-race-data](https://github.com/aws-deepracer-community/deepracer-race-data/tree/main/raw_data/tracks) |

## Notes

- The `class Reward` structure of the reward functions follows the racing line following template widely used in the DeepRacer community. The per-track racing line coordinates, speed profiles, and weights were computed and tuned by me.
- The third-party notebook linked above was used to compute the optimal racing line. This repository contains **only its output (the coordinate arrays)**, inside the reward functions.

## License

Code I wrote is MIT — see `LICENSE`. The third-party materials under "Not in this repository" above and the parts taken from them (the racing line computation notebook, the center line formula in `dh_reward.py`, etc.) follow the terms of their original authors and are not covered by MIT.
