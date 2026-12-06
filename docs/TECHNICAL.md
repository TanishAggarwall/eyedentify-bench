# Technical explanation: EYEDENTIFY-Bench

## 1. Problem and practical impact

Assistive smart glasses (such as our EYEDENTIFY ONE prototype) increasingly hand camera frames to a
general vision-language model (VLM) and read its answer aloud. For a blind user a wrong answer is not
a cosmetic error: "the light is green" when it is red, or "the path is clear" when a bin is in the way,
can cause injury. Public VLM benchmarks use clean, well-framed photos, while photos taken by blind
users are often blurry, dark or poorly framed (VizWiz, Gurari et al., CVPR 2018). We therefore built
a factory that produces **glasses-view tasks with verified answers under realistic camera conditions**
and reports a **safety-weighted** error rate, not just accuracy.

## 2. Image family and task design

Image family: synthetic first-person street scenes (sky, buildings, footpath/road, objects). Six task
families map onto EYEDENTIFY's assistive modes (see README table). Each question is phrased the way
the glasses would ask the model, with a strict answer format so answers can be checked automatically.

## 3. Design decisions

| Decision | Why |
|---|---|
| Procedural rendering with Pillow, not generative image models | Ground truth is known by construction and the images are fully reproducible from a seed; a diffusion model cannot guarantee that the light is really red. |
| Exact reserved RGB colours, no anti-aliasing | Lets an independent validator recover the answer from pixels alone. |
| Validate on the clean render, then degrade | Degradations are deliberately lossy; the answer is defined by the clean scene, as for a human annotator who sees the real world. |
| Look-alike distractors with pixel-distinct colours | The model sees a confusable object (tail light vs red lamp), but the ground truth stays exact. |
| Reject-and-regenerate instead of manual fixes | Keeps the pipeline fully automatic; every rejection is logged. |
| Strict answer formats + tolerant parser (synonyms, number words, markdown) | Models are not penalised for "Center" vs "centre", but ambiguous answers ("red or green") count as wrong. |
| Unsafe Error Rate | Accuracy hides which mistakes matter; this metric counts only the errors that endanger a blind user. |
| Plain HTTPS adapters (requests) | No SDK version conflicts; any OpenAI-compatible endpoint works. |

## 4. Variation strategy

* 6 families × 3 difficulty levels; per-task random seed controls layout, colours, counts, sizes, positions and degradation parameters.
* Medium/hard add semantically confusable distractors, not just noise.
* Difficulty also changes the *reasoning* required: hard `nearest_object` removes the size cue (only vertical position encodes depth); hard `steps_count` uses low-contrast risers; hard `bus_number` uses 3–4 small digits next to a printed phone number.
* Answer distributions are logged in `tasks/generation_log.json` so no answer dominates.
* Duplicate images are removed by SHA-256 hash.

## 5. Validation

See `docs/VALIDATION.md`. In summary: every accepted task passed the pixel validator; `validate` re-checks the stored
dataset (180/180); mutation testing kills 153/153 mutants; the oracle scores exactly 100% and an always-wrong model 0%; 33 pytest tests pass.

## 6. Assumptions and limits

* Synthetic scenes are simpler than real streets; the benchmark measures *perception under controlled conditions*, which gives a lower bound on real-world failure.
* "Closest" is defined by ground contact point (lower in the image = closer), the standard monocular depth cue for objects on a flat ground plane.
* The unsafe definitions are our team's judgement for blind pedestrian navigation and are configurable in `verify.py`.

## 7. Reused components and tools (declared)

* Libraries: Pillow (rendering), NumPy, SciPy (`ndimage.label` for connected components), requests, pytest.
* Model evaluated in the submitted run: Claude Opus 5.5 (Anthropic), answering blind from the images (see FINDINGS.md for protocol).
* Model adapters included: Google Gemini via the Generative Language API (free tier); optional local models through Ollama (e.g. LLaVA); adapters for OpenAI-compatible and Anthropic APIs.
* Development: the pipeline was written with AI coding assistance (Anthropic Claude); all code was run and verified by the team.
* No code was reused from the EYEDENTIFY app; this is a separate project.
