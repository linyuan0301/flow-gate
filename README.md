# Flow Gate

Flow Gate is a terminal-based personal productivity dashboard that tracks your **flow state** throughout the day.

It asks three quick questions, computes a **Flow Score**, maintains a **Social Balance** meter, and renders everything in a clean Rich-powered TUI — including a Braille sparkline of your recent scores.

## Install

```bash
pip install rich
```

No other third-party dependencies.

## Usage

```bash
python main.py
```

- If today has no records, you're taken straight to the input flow.
- Otherwise the dashboard is shown first; press **r** to log a new state.

### Controls

| Key | Action |
|-----|--------|
| `r` | Record a new state |
| `q` | Quit |
| `c` | Clear today's data |

## Flow Score Formula

```
flow_score = (base_score + continuity_bonus - fragmentation_penalty) × energy_multiplier
```

Clamped to **0–100**.

### base_score

| Activity   | Base |
|------------|------|
| deep_work  | 70   |
| creative   | 65   |
| social     | 50   |
| shallow    | 40   |
| rest       | 30   |

### continuity_bonus

`+5` for every complete 25-minute block in the current session, capped at `+20`.

### fragmentation_penalty

`−15` if the **previous** recorded session lasted fewer than 10 minutes (frequent switching signal).

### energy_multiplier

| Energy (1–5) | Multiplier |
|--------------|------------|
| 1            | 0.60       |
| 2            | 0.75       |
| 3            | 1.00       |
| 4            | 1.15       |
| 5            | 1.30       |

## Social Balance

A value in **−100 to +100** stored per session:

| Activity       | Δ balance |
|----------------|-----------|
| social         | −20       |
| rest           | +15       |
| deep_work      | +5        |
| creative       | +5        |
| shallow        | 0         |

Rendered as a color-coded bar: red = social debt, green = recovered.

## Data

Records are saved to `~/.flow-gate/data.json`. Each entry contains:

```json
{
  "timestamp": "2026-04-14T09:30:00",
  "activity_type": "deep_work",
  "energy": 4,
  "minutes_since_switch": 50,
  "flow_score": 85.1,
  "social_balance": 5.0
}
```

History is never deleted — only today's records can be cleared via `[c]`.
