# Drillwright

**Open-source toolkit for specialised cybersecurity training data and SLM inference.**

Cisco’s [Antares](https://huggingface.co/fdtn-ai) SLMs and [Foundation-Sec](https://huggingface.co/fdtn-ai) models give the community strong open weights. Drillwright is the workshop around them: collect discipline-scoped examples, export fine-tune-ready JSONL, and run local inference against any OpenAI-compatible endpoint (Ollama, vLLM, llama.cpp, Hugging Face TGI).

Built by [SanRa](https://sanra.co.uk). MIT licensed.

## Why

General security models still need **sub-discipline** data — AppSec localisation, DFIR triage, detection engineering, cloud IAM, threat intel, GRC, red-team tradecraft, AI security. Drillwright gives each discipline a pack (schema + system prompt + task templates), then a single CLI for collect → export → infer → evaluate.

## Install

```bash
pip install -e .
# or
pip install git+https://github.com/ibrahimmukherjee-boop/drillwright.git
```

## Quick start

```bash
# List discipline packs
drillwright packs

# Collect a labelled example (interactive)
drillwright collect --discipline appsec_vuln_loc

# Import a folder of raw notes into a dataset
drillwright ingest ./notes --discipline dfir --out ./data/dfir.jsonl

# Export chat-format SFT JSONL
drillwright export ./data/dfir.jsonl --format sft --out ./data/dfir.sft.jsonl

# Infer with a local OpenAI-compatible server (e.g. Ollama + Foundation-Sec / Antares)
export DRILLWRIGHT_BASE_URL=http://127.0.0.1:11434/v1
export DRILLWRIGHT_MODEL=foundation-sec
drillwright infer --discipline threat_intel --prompt "Summarise this advisory for SOC triage: ..."

# Score a labelled set
drillwright evaluate ./data/samples/appsec_vuln_loc.sample.jsonl --discipline appsec_vuln_loc
```

## Discipline packs

| Pack | Focus |
|------|--------|
| `appsec_vuln_loc` | Vulnerability localisation (Antares-style file ranking) |
| `dfir` | Incident triage & evidence hypotheses |
| `detection_eng` | Detection rules & false-positive reasoning |
| `cloud_security` | Cloud IAM / misconfig analysis |
| `threat_intel` | Indicator & campaign synthesis |
| `grc` | Control mapping & risk language |
| `red_team` | Attack-path reasoning (defensive / purple-team use) |
| `ai_security` | Prompt injection, agent abuse, model risk |

Packs live in `drillwright/packs/*.yaml`. Add your own and `drillwright packs` will pick them up.

## Inference backends

Drillwright speaks the OpenAI Chat Completions API:

| Backend | Example |
|---------|---------|
| Ollama | `DRILLWRIGHT_BASE_URL=http://127.0.0.1:11434/v1` |
| vLLM | `DRILLWRIGHT_BASE_URL=http://127.0.0.1:8000/v1` |
| llama.cpp server | `DRILLWRIGHT_BASE_URL=http://127.0.0.1:8080/v1` |

Point `DRILLWRIGHT_MODEL` at whatever name your server exposes (Foundation-Sec, Antares, or a fine-tune).

## Dataset record shape

```json
{
  "id": "appsec-001",
  "discipline": "appsec_vuln_loc",
  "task": "localise",
  "input": { "advisory": "...", "repo_tree": "..." },
  "output": { "ranked_files": ["src/auth/session.py"], "rationale": "..." },
  "meta": { "source": "lab", "license": "internal", "pii": false }
}
```

## Safety

Drillwright is for **defenders and researchers**. Red-team packs are framed for purple-team / detection improvement. Do not use collected offensive material unlawfully. Strip secrets and PII before sharing datasets.

## Website

https://sanra.co.uk/drillwright/

## License

MIT — see [LICENSE](LICENSE).
