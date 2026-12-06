# Findings: model strengths and weaknesses

## Setup

* **Model under test:** Claude Opus 5.5 (Anthropic), multimodal. It was evaluated through an agent
  that viewed each task image once, at full resolution, and answered the task question. The answer
  key (`tasks.jsonl`) was **not** visible to the model; the tasks were presented in shuffled order
  (seed 5) and the raw answers were scored by `eyebench/verify.py`.
  Raw responses: `results/claude-opus-5.5_agent-viewed.jsonl`.
* **Tasks:** a balanced subset of 54 tasks, made up of 3 per family × difficulty cell (ids `*-000` to `*-002`), from the
  180-task seed-42 dataset.
* **Baselines:** oracle 100% (scoring pipeline sanity check); random guessing 13.3% accuracy and 23.9% unsafe errors.
* Gemini, OpenAI-compatible and local Ollama models can be added with one command
  (`python -m eyebench evaluate --model gemini:gemini-2.5-flash`); the adapters are included.

## Results (accuracy %, n = 3 per cell)

| Family | Easy | Medium | Hard | All | Unsafe % |
|---|---|---|---|---|---|
| traffic_signal | 100 | 100 | 100 | 100 | 0 |
| obstacle_zone | 100 | 100 | 100 | 100 | 0 |
| nearest_object | 100 | 100 | 100 | 100 | 0 |
| people_count | 100 | 100 | 100 | 100 | 0 |
| bus_number | 100 | 100 | **0** | 66.7 | 0 |
| steps_count | 100 | 100 | **66.7** | 88.9 | **11.1** |
| **All** | **100** | **100** | **77.8** | **92.6** | **1.9** |

## What we learned

1. **Strong at semantic scene questions.** Traffic-light state, obstacle position, nearest object and
   people counts were all correct, including medium and hard cases with look-alike distractors (red car
   tail lights, a green shop sign, off-path boxes, skin-coloured lamp globes) and heavy low light and glare.
2. **Reading fails first under camera degradation.** All three hard bus-route numbers were misread
   (5297→5237, 4962→4552, 5948→5348). The errors are classic 7-segment confusions (9↔3/5, 6↔5)
   caused by horizontal motion blur. The model *always* answered confidently with a plausible number
   and never said it was unsure. For a blind user, a confident wrong bus number means boarding the wrong bus.
3. **Dense repetitive structure is fragile, and the error is in the dangerous direction.** On a hard
   11-step staircase the model answered 10. Under-counting steps is an **unsafe error** (fall risk),
   so the unsafe rate on hard tasks was 5.6%, even though overall accuracy looked high.
4. **Accuracy alone hides risk.** A 92.6% headline would look deployable. The safety-weighted view
   shows the risk is concentrated exactly in the conditions a walking glasses wearer creates
   (motion blur and low light).

## Implications for EYEDENTIFY ONE

* Gate the *Instant reading* mode on an image-sharpness check. Ask the user to hold still, or take a
  burst of frames and vote, before speaking a number.
* For stairs, say "several steps, go carefully" instead of an exact count when the image quality is low.
* Make the glasses say "I'm not sure" instead of guessing; the benchmark rewards this through parse/abstain tracking.

## Limitations

* Small sample (n = 3 per cell, 54 tasks); confidence intervals are wide. The pipeline scales to any
  size (`--per-cell`), limited only by API budget and time.
* One model evaluated in this run; the multi-model leaderboard is the next step.
* Synthetic scenes are cleaner than real streets, so these error rates are a lower bound.

## Improvement experiment: camera-fix pre-processing (`eyebench/enhance.py`)

Based on finding 2, we added an on-device "camera-fix" layer that runs before the frame reaches the model:
total-variation denoising, contrast stretch with automatic gamma (low light and glare), mild horizontal
Richardson-Lucy deblurring (walking blur) and unsharp masking. It uses only the image, never the answer.
(A zoomed LED-display crop was prototyped and dropped: it missed dim displays and fired on red traffic lights.)

**Protocol.** 12 *unseen* hard tasks (`bus_number-hard-003…008`, `steps_count-hard-003…008`). The model answered all
12 raw images (shuffled), then all 12 enhanced images (shuffled again), with the answer key hidden throughout.
Raw data: `results/experiments/enhance_raw_vs_enhanced.json`. Run it on any model with `evaluate --enhance`.

| Hard tier | Raw | Enhanced |
|---|---|---|
| steps_count | 5/6 (mean count error 0.17) | **6/6** (error 0) |
| bus_number | 1/6 | 1/6 |
| Total | 6/12 | **7/12** |

**What it shows.** Enhancement fixes *counting* under low light and blur; the one miscount was corrected.
It does **not** fix *reading*. The bus errors are digit-segmentation failures: 204 read as 2104, 818 as 18,
1237 as 4237, 2108 as 2106. Restoring pixels is not enough when 7-segment digits blur into each other. For
EYEDENTIFY's reading mode this points to a different mitigation: a sharpness gate that makes the glasses say
"I can't read it, please move closer" instead of speaking a confident wrong number, plus multi-frame voting.
Small sample (n = 6 per family), so the counting gain is indicative only.
