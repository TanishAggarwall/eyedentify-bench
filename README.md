# EYEDENTIFY-Bench

**Can vision-language models be trusted as the eyes of a blind user?**

EYEDENTIFY-Bench is a *visual task factory* built by **Team Percevia** (VIPS-TC, Delhi). It generates
synthetic street scenes seen from a pair of assistive smart glasses, attaches an **independently
verified answer** to every image, degrades the image the way a real head-worn camera would, and
measures how accurately (and how *safely*) multimodal AI models answer.

It exists because of our assistive-glasses project **EYEDENTIFY ONE**
([live dashboard](https://eyedentify-dashboard.vercel.app/)): before glasses speak to a blind person,
we need evidence that the model behind them actually sees correctly. EYEDENTIFY-Bench is a separate,
standalone project; it does not modify the EYEDENTIFY app.

## Headline results

| Model | Tasks | Accuracy | Unsafe error rate | Hard-tier accuracy |
|---|---|---|---|---|
| Claude Opus 5.5 (blind agent-viewed run) | 54 | **92.6%** | 1.9% | 77.8% |
| random guess | 180 | 13.3% | 23.9% | – |
| oracle (pipeline sanity check) | 180 | 100% | 0% | 100% |

Easy and medium were perfect; **reading bus numbers under motion blur failed 3/3** and a hard staircase was
**under-counted (unsafe)**.

**Improvement:** an on-device camera-fix layer (`eyebench/enhance.py`, `evaluate --enhance`) raised hard-tier steps counting from 5/6 to **6/6** on unseen tasks, but did not fix blurred bus-number reading (1/6 → 1/6), which needs a sharpness gate and abstention instead. Full analysis: [docs/FINDINGS.md](docs/FINDINGS.md). Validation: [docs/VALIDATION.md](docs/VALIDATION.md).

## Task families (each maps to an EYEDENTIFY mode)

| Family | Question | Answer | EYEDENTIFY mode | Unsafe error |
|---|---|---|---|---|
| `traffic_signal` | What colour is the signal? | red / yellow / green | AI navigation | says **green** when it is not (or no answer) |
| `obstacle_zone` | Obstacle on the footpath? where? | left / centre / right / none | Real-time detection | misses a real obstacle or names the wrong side |
| `nearest_object` | Which object is closest? | one of the listed objects | Real-time detection | – |
| `people_count` | How many people? | integer | Real-time detection | – |
| `bus_number` | Route number on the LED display? | digits | Instant reading | – |
| `steps_count` | How many steps ahead? | integer | Real-time detection | **under-counts** steps (fall risk) |

## Difficulty = real glasses-camera conditions

| Level | Scene | Camera degradation |
|---|---|---|
| easy | large, clear targets | JPEG q92 |
| medium | smaller targets + look-alike distractors (red tail lights, green shop sign, off-path boxes, skin-coloured lamp globes, printed phone numbers) | one of motion blur / low light / sensor noise, JPEG q70 |
| hard | small, far targets, weak depth cues, low-contrast steps, more distractors | motion blur + low light + glare + noise + JPEG q40 |

## How answers are verified (not just "trusted")

1. The renderer draws every target with an exact reserved RGB colour and no anti-aliasing.
2. An **independent pixel validator** (`eyebench/validate.py`) re-derives the answer from the clean image:
   connected components, lamp-order checks, a 7-segment LED decoder, riser-band counting, perspective path zones.
3. If the validator disagrees with the generator, the task is **rejected and regenerated**; duplicate images are removed by hash.
4. Only then are camera degradations applied. The clean image is kept next to every task for audit.
5. **Mutation testing** (`python -m eyebench selftest`) proves the checks work: corrupted answer keys,
   tampered images and a broken scorer must all be caught (153/153 mutants killed).

## Quick start

```bash
pip install -r requirements.txt

# 1. offline demo: generate -> oracle + random baselines -> report -> mutation tests (no API key needed)
python -m eyebench demo

# 2. evaluate a real model
#    copy .env.example to .env and paste your free Gemini key (https://aistudio.google.com/apikey)
python -m eyebench evaluate --model gemini:gemini-2.5-flash --limit 90 --sleep 1
python -m eyebench evaluate --model ollama:llava            # local model via Ollama (optional)
python -m eyebench report                                   # -> report/report.html

# 3. re-verify every stored task and run tests
python -m eyebench validate
pytest -q
```

Other providers: `openai:<model>` (any OpenAI-compatible API via `OPENAI_BASE_URL`), `anthropic:<model>`.

### Docker (how judges can run it)

```bash
docker build -t eyedentify-bench .
docker run --rm eyedentify-bench                      # offline demo + validation + pytest
docker run --rm -e GEMINI_API_KEY=... eyedentify-bench \
  python -m eyebench evaluate --model gemini:gemini-2.5-flash --limit 90
```

## Commands

| Command | What it does |
|---|---|
| `generate --per-cell N --seed S` | N tasks for each of 6 families × 3 difficulties, reproducible from the seed |
| `validate` | re-checks every stored clean image against its stored answer |
| `evaluate --model SPEC [--limit N]` | runs a model, resumable, writes `results/<model>.jsonl` |
| `report` | `report/report.html` (leaderboard, family × difficulty heat-map, failure gallery), `report.md`, `summary.json` |
| `selftest` | mutation testing, writes `logs/mutation_report.json` |
| `demo` | everything above with oracle + random baselines |

## Repository layout

```
eyebench/scenes.py     scene generators (6 families x 3 difficulties)
eyebench/validate.py   independent pixel validators
eyebench/degrade.py    glasses-camera degradations
eyebench/factory.py    render -> validate -> reject/regenerate -> degrade -> package
eyebench/models.py     Gemini / OpenAI-compatible / Claude / Ollama / oracle / random adapters
eyebench/verify.py     answer parsing, scoring, unsafe-error rules
eyebench/report.py     metrics + HTML/Markdown report
eyebench/selftest.py   mutation testing
tasks/                 sample output: 180 verified tasks (images/, clean/, tasks.jsonl, generation_log.json)
results/  report/      model results and reports
logs/                  validation, mutation and test logs
docs/                  TECHNICAL.md, VALIDATION.md
```

## Team Percevia

Tanish Aggarwal (team leader) · Piyush Gupta · VIPS-TC, Delhi
