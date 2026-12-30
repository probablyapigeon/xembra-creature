# Xembra United Extended

A Windows terminal companion that speaks aloud, learns definitions, and explains simple conclusions from what you teach it. Native mode runs locally with Qwen off.

## Run on Windows

Use 64-bit Python 3.12 on a Windows PC with AVX2 support. Allow several GB of free disk space and an internet connection for setup.

1. Clone this repo or extract its ZIP.
2. Run **Setup.cmd** once. It creates a virtual environment, installs dependencies, verifies six public downloads and builds the English ConceptNet index. The largest download is approximately 562 MB.
3. Run **Start Xembra United.cmd**. Use one window at a time so sessions don't overwrite each other's state. Type `bye` to quit.

If setup stops on a checksum mismatch, check whether the upstream file changed. The script will not install an unverified download. For manual setup from PowerShell in the repository folder:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: -r requirements.txt
.\.venv\Scripts\python.exe prepare_resources.py
.\.venv\Scripts\python.exe -X utf8 xembra_creature.py
```

## First conversation

Enter one line at a time.

```text
plim means a sleepy pigeon
Pip is a plim
Pigeons are birds
Birds can fly
Can Pip fly?
Why?
Pip cannot fly
Can Pip fly?
```

Xembra follows the chain from Pip to birds. A direct exception overrides the inherited ability. Try `solve 2x + 3 = 11` followed by `show steps`.

| Command | What it does |
| --- | --- |
| `/mind`, `/engines`, `/timeline` | Inspect internal state and recent routes |
| `/bond`, `/emotion`, `/identity`, `/goals`, `/kernel` | Inspect simulated traits and diagnostics |
| `/world`, `/dream` | Inspect the text-derived scene and dream state |
| `/words`, `/memory`, `/links` | Inspect saved lessons |
| `/forget Pip` | Remove definitions and direct lessons whose subject is Pip |
| `/paste` then `/end` | Read a passage. Put the closing command on its own line |
| `/summary`, `/clear notes` | Review or discard session reading notes |
| `/math`, `/steps` | See examples or review the previous calculation |
| `/chat on`, `/chat off` | Toggle optional local Ollama fallback using `qwen3:4b-instruct` |

## Expanded systems

See [the 100-module inventory](MODULES.md) for the 64 connected modules and 36 archived alternatives. Type /systems in the terminal.

| Try | Result |
| --- | --- |
| /growth or /energy | Inspect energy, simulated growth, memory depth, tone and the QT vector |
| /reflect then /thought | Run one reflection and inspect its inner thought |
| /auto on or /auto off | Opt into one reflection on eligible conversation turns, or stop. Off at startup |
| /recall and /journal | Read session echoes and recent memory summaries |
| /interests and /vocabulary | Inspect recent longer words and a reflection on explicitly taught vocabulary |
| /style warm then /story | Generate a short stylized reaction. Use /style for choices |
| /scene and /self | Describe the inferred scene or identity |
| /veridis | Preview Veridis Quo with a spectrum display |
| /simulate | Advance a separate fictional simulation one step |

New energy, style, growth and numeric cognitive state persist across restarts. Session echoes and generated thoughts do not. Reflection can adjust simulated personality. It does not turn generated text into a taught fact.

## How it works

The speaking creature combines seven governors with identity, learning, personality drift, goals, dreams, world state and kernel diagnostics. Native conversation uses rules, a dependency parser, a local semantic encoder and a SQLite knowledge graph. It understands a subset of English. Hypotheses and semantic matches can be wrong. The emotional state is a simulation. Speech uses Windows SAPI.

Data stays under `%LOCALAPPDATA%\XembraUnited`. This is a fresh profile. Saved lessons may include your original sentences. The database also stores traits, emotional cues and recent state summaries. Reading notes last for the session. Optional chat sends prompts and recent context to the local Ollama endpoint. Keep your database private.

## Tests

After setup, run the following from PowerShell. These scripts use temporary or in-memory lesson databases.

```powershell
.\.venv\Scripts\python.exe test_expanded.py
.\\.venv\\Scripts\\python.exe test_united.py
.\.venv\Scripts\python.exe test_xembra_native.py
.\.venv\Scripts\python.exe test_xembra_math.py
```

## External resources

The installer retrieves these separately. See [resources.json](resources.json) for URLs and SHA-256 checksums. Check the terms of each resource for your use.

- [Webster’s Unabridged Dictionary](https://www.gutenberg.org/ebooks/29765) from Project Gutenberg.
- [Princeton WordNet](https://wordnet.princeton.edu/license-and-commercial-use) via NLTK.
- [ConceptNet](https://conceptnet.io/) by Robyn Speer and contributors, [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). The installer selects English relationships and normalizes case from the [English essentials dataset](https://huggingface.co/datasets/openworld-domains/conceptnet-full-en-essentials).
- [UDPipe English EWT UD 2.5](https://ufal.mff.cuni.cz/udpipe/1/models) via the [UD 2.5 archive](https://github.com/jwijffels/udpipe.models.ud.2.5). Review model restrictions before commercial use.
- [Sentence Transformers all-MiniLM-L6-v2](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2) quantized ONNX encoder and tokenizer.

