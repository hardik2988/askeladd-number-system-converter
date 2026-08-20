# Askeladd — Number System Conversion Agent

Askeladd is a professional conversational Streamlit application for converting and validating binary, octal, decimal, and hexadecimal numbers. It combines deterministic arithmetic with a rule-based language parser, a voice-enabled chat interface, and clear step-by-step working.

## Highlights

- Conversational typed and voice input
- Lightweight CSS-only 3D number-system animation
- Animated 3D equivalence cards with hover depth and responsive motion
- Accessible sky-blue visual theme
- User-selectable light and dark modes through Streamlit settings
- Binary, octal, decimal, and hexadecimal conversion
- Digit validation with precise feedback
- Expandable, auditable conversion steps
- Follow-ups such as “convert the same number to binary”
- Persistent per-session chat history
- Native Streamlit interface and maintainable theme configuration
- No LLM or API key required for calculations

## Setup

```bash
python -m pip install -r requirements.txt
```

## Run

```bash
streamlit run app.py
```

Streamlit normally opens the application at `http://localhost:8501`.

## Appearance

Users can switch between the sky-blue light theme and the deep-blue dark theme from **⋮ → Settings → Theme** in the running application. The 3D number-system animation adapts to both modes.

## Example requests

- `Convert 101101 to decimal`
- `Convert 255 from decimal to hexadecimal`
- `Convert 7A from hexadecimal to binary`
- `Is 10201 a valid binary number?`
- `Convert the same number to octal`
- `Explain the last answer`

## Architecture

```text
Typed or voice input
        ↓
Rule-based intent parser
        ↓
Base-specific validation
        ↓
Deterministic conversion engine
        ↓
Step generator and chat renderer
```

Every non-decimal-to-non-decimal conversion uses decimal as a transparent bridge. This keeps the algorithm reliable and makes its working easy to explain.

## Voice input

Voice recording is built into the chat composer. Speech transcription uses Google's recognizer through the `SpeechRecognition` package, so it requires internet access. All typed calculations continue to work if transcription is unavailable.

## Project structure

```text
converter_agent_professional/
├── .streamlit/
│   └── config.toml          # Professional application theme
├── app.py                   # Streamlit chat experience
├── conversion_logic.py      # Validation, algorithms, and steps
├── parser.py                # Natural-language intent parser
├── requirements.txt
└── README.md
```

## Author

Built by **Hardik**.
