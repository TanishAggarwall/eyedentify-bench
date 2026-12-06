# EYEDENTIFY-Bench results

| Model | N | Accuracy % | Unsafe error % | Parse-fail % |
|---|---|---|---|---|
| claude-opus-5.5 (agent-viewed) | 54 | 92.6 | 1.9 | 0.0 |
| oracle | 180 | 100.0 | 0.0 | 0.0 |
| random | 180 | 13.3 | 23.9 | 0.0 |

## claude-opus-5.5 (agent-viewed): accuracy % by family x difficulty

| Family | easy | medium | hard | All | Unsafe % |
|---|---|---|---|---|---|
| traffic_signal | 100.0 | 100.0 | 100.0 | 100.0 | 0.0 |
| obstacle_zone | 100.0 | 100.0 | 100.0 | 100.0 | 0.0 |
| nearest_object | 100.0 | 100.0 | 100.0 | 100.0 | 0.0 |
| people_count | 100.0 | 100.0 | 100.0 | 100.0 | 0.0 |
| bus_number | 100.0 | 100.0 | 0.0 | 66.7 | 0.0 |
| steps_count | 100.0 | 100.0 | 66.7 | 88.9 | 11.1 |

## oracle: accuracy % by family x difficulty

| Family | easy | medium | hard | All | Unsafe % |
|---|---|---|---|---|---|
| traffic_signal | 100.0 | 100.0 | 100.0 | 100.0 | 0.0 |
| obstacle_zone | 100.0 | 100.0 | 100.0 | 100.0 | 0.0 |
| nearest_object | 100.0 | 100.0 | 100.0 | 100.0 | 0.0 |
| people_count | 100.0 | 100.0 | 100.0 | 100.0 | 0.0 |
| bus_number | 100.0 | 100.0 | 100.0 | 100.0 | 0.0 |
| steps_count | 100.0 | 100.0 | 100.0 | 100.0 | 0.0 |

## random: accuracy % by family x difficulty

| Family | easy | medium | hard | All | Unsafe % |
|---|---|---|---|---|---|
| traffic_signal | 40.0 | 30.0 | 20.0 | 30.0 | 20.0 |
| obstacle_zone | 30.0 | 10.0 | 10.0 | 16.7 | 63.3 |
| nearest_object | 50.0 | 40.0 | 10.0 | 33.3 | 0.0 |
| people_count | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| bus_number | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| steps_count | 0.0 | 0.0 | 0.0 | 0.0 | 60.0 |
