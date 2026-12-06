# Validation evidence

All logs are in `logs/`. Reproduce with `python -m eyebench demo`, `python -m eyebench validate`, `pytest -q`.

## 1. Generation (seed 42, 10 tasks per family x difficulty)

* Accepted: **180**, rejected: **0**, time: 5.78 s on CPU.
* Answer distribution per family: see `tasks/generation_log.json`.
* `python -m eyebench validate` re-checks every stored clean image: **180/180 pass** (`logs/validate.log`).

## 2. A real bug caught by the validator (documented manual fix)

In pipeline v1 the medium/hard staircase handrails were drawn on top of the steps. Where a handrail crossed
a riser it split the riser band into two pieces, so the pixels showed more steps than the generator recorded.
The validator rejected these tasks automatically:

| Cell | Seed | Generator answer | Pixel answer | Validator note |
|---|---|---|---|---|
| steps_count/medium | 3777504772 | 4 | 6 | 6 riser bands |
| steps_count/medium | 4093341909 | 4 | 6 | 6 riser bands |
| steps_count/medium | 1498859227 | 4 | 6 | 6 riser bands |
| steps_count/medium | 899095864 | 4 | 6 | 6 riser bands |

Because only 4-step scenes were affected, the rejections would also have **biased the dataset** (no medium task
with answer 4). Fix: handrails are now drawn before the steps (`scenes.steps_count`). After the fix: 0 rejections.
This is the only manual change made to the pipeline's output logic; no individual task was hand-edited.

## 3. Mutation testing (`python -m eyebench selftest`, `logs/mutation_report.json`)

| Mutant class | Mutants | Killed |
|---|---|---|
| M1 | 72 | 72 |
| M2 | 72 | 72 |
| M3 | 1 | 1 |
| M4 | 1 | 1 |
| M5 | 1 | 1 |
| P | 6 | 6 |

* **M1 wrong answer key:** the stored answer is replaced with a different valid answer; the validator must reject it.
* **M2 tampered image:** the target pixels are altered (lamp switched off, obstacle removed/added, nearest object deleted, extra head or riser painted, LED display blanked); the validator must reject it.
* **M3** the oracle must score exactly 100%. **M4** an always-wrong model must score exactly 0%.
* **M5 broken scorer:** a scorer that ignores the answer is shown to give credit to wrong answers, so the M4 check would catch it.
* **P** parser checks (synonyms, markdown, number words, ambiguous answers rejected).

**Mutation score: 153/153 (100%).**

## 4. Baselines (sanity check of the scoring pipeline)

| Model | Accuracy | Unsafe error rate |
|---|---|---|
| oracle (returns verified answer) | 100.0% | 0.0% |
| random guess | 13.3% | 23.9% |

## 5. Unit tests

`pytest -q`: 33 passed (`logs/pytest.log`). These cover determinism, validator agreement, factory output, mutation score, parser and unsafe rules.
