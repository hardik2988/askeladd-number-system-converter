"""Professional Streamlit interface for the Number System Conversion Agent."""

from __future__ import annotations

import hashlib
import io

import speech_recognition as sr
import streamlit as st

from conversion_logic import BASES, ConversionError, convert, is_valid_in_base
from parser import parse_query


APP_NAME = "Askeladd"
AUTHOR_NAME = "Hardik"
BASE_LABELS = {
    "binary": "Binary",
    "octal": "Octal",
    "decimal": "Decimal",
    "hexadecimal": "Hexadecimal",
    "hex": "Hexadecimal",
}
BASE_SUBSCRIPTS = {
    "binary": "₂",
    "octal": "₈",
    "decimal": "₁₀",
    "hexadecimal": "₁₆",
    "hex": "₁₆",
}
EXAMPLE_PROMPTS = {
    ":material/calculate: Binary to decimal": "Convert 101101 to decimal",
    ":material/swap_horiz: Decimal to binary": "Convert 255 to binary",
    ":material/hexagon: Hexadecimal to decimal": "Convert 7A to decimal",
    ":material/fact_check: Validate a number": "Is 10201 a valid binary number?",
}


st.set_page_config(
    page_title=f"{APP_NAME} · Number system agent",
    page_icon=":material/calculate:",
    layout="wide",
    initial_sidebar_state="expanded",
)


def initialize_state() -> None:
    """Initialize all per-user state in one place."""
    st.session_state.setdefault("messages", [])
    st.session_state.setdefault("last_result", None)
    st.session_state.setdefault("last_audio_hash", None)
    st.session_state.setdefault("show_steps_automatically", True)


def reset_conversation() -> None:
    """Clear the current conversation while keeping UI preferences."""
    st.session_state.messages = []
    st.session_state.last_result = None
    st.session_state.last_audio_hash = None


def add_message(role: str, kind: str, content: str, **data) -> None:
    """Append a renderable message to chat history."""
    st.session_state.messages.append(
        {"role": role, "kind": kind, "content": content, "data": data}
    )


def friendly_base_name(base_name: str) -> str:
    return BASE_LABELS.get(base_name, base_name.title())


def formatted_number(value: str, base_name: str) -> str:
    return f"{value}{BASE_SUBSCRIPTS.get(base_name, '')}"


def render_3d_number_orbit() -> None:
    """Render a lightweight CSS-only 3D hero animation."""
    st.html(
        """
        <style>
          .askeladd-scene {
            position: relative;
            min-height: 300px;
            display: grid;
            place-items: center;
            overflow: hidden;
            perspective: 900px;
            border: 1px solid var(--st-border-color, rgba(14, 125, 196, 0.22));
            border-radius: 24px;
            background:
              radial-gradient(circle at 50% 44%, rgba(125,211,252,.34) 0 8%, rgba(56,189,248,.18) 28%, transparent 55%),
              linear-gradient(145deg, var(--st-secondary-background-color, #E5F4FF), var(--st-background-color, #F6FBFF));
            box-shadow: inset 0 1px 0 rgba(125,211,252,.35), 0 24px 60px rgba(2,132,199,.14);
          }

          .askeladd-scene::before,
          .askeladd-scene::after {
            content: "";
            position: absolute;
            width: 190px;
            height: 190px;
            border-radius: 50%;
            filter: blur(45px);
            opacity: .42;
          }

          .askeladd-scene::before {
            top: -95px;
            right: -55px;
            background: #38bdf8;
          }

          .askeladd-scene::after {
            bottom: -110px;
            left: -55px;
            background: #7dd3fc;
          }

          .askeladd-orbit-system {
            position: relative;
            width: 210px;
            height: 210px;
            display: grid;
            place-items: center;
            transform-style: preserve-3d;
            animation: askeladd-float 5s ease-in-out infinite;
            z-index: 2;
          }

          .askeladd-core {
            position: absolute;
            width: 102px;
            height: 102px;
            display: grid;
            place-items: center;
            border-radius: 50%;
            color: #ffffff;
            background:
              radial-gradient(circle at 32% 24%, #e0f2fe 0 5%, #38bdf8 24%, #0284c7 66%, #075985 100%);
            box-shadow:
              inset -12px -16px 26px rgba(3,105,161,.45),
              inset 8px 8px 20px rgba(255,255,255,.48),
              0 18px 38px rgba(2,132,199,.34),
              0 0 48px rgba(56,189,248,.44);
            transform: translateZ(34px);
          }

          .askeladd-core span {
            font: 700 36px/1 Inter, system-ui, sans-serif;
            letter-spacing: -.04em;
            text-shadow: 0 3px 12px rgba(3,105,161,.45);
          }

          .askeladd-core small {
            position: absolute;
            bottom: 22px;
            font: 700 8px/1 Inter, system-ui, sans-serif;
            letter-spacing: .18em;
            opacity: .82;
          }

          .askeladd-ring {
            position: absolute;
            inset: 9px;
            border: 1px solid rgba(3,105,161,.42);
            border-radius: 50%;
            transform-style: preserve-3d;
            box-shadow: 0 0 18px rgba(14,165,233,.18);
          }

          .askeladd-ring.one {
            animation: askeladd-spin-one 12s linear infinite;
          }

          .askeladd-ring.two {
            inset: 28px;
            border-color: rgba(14,165,233,.58);
            animation: askeladd-spin-two 9s linear infinite reverse;
          }

          .askeladd-ring.three {
            inset: 47px;
            border-style: dashed;
            border-color: rgba(2,132,199,.42);
            animation: askeladd-spin-three 7s linear infinite;
          }

          .askeladd-tag {
            position: absolute;
            z-index: 3;
            padding: 7px 10px;
            border: 1px solid rgba(14,125,196,.2);
            border-radius: 999px;
            color: var(--st-text-color, #075985);
            background: color-mix(in srgb, var(--st-background-color, #ffffff) 84%, transparent);
            box-shadow: 0 10px 24px rgba(2,132,199,.15);
            backdrop-filter: blur(8px);
            font: 700 10px/1 Inter, system-ui, sans-serif;
            letter-spacing: .12em;
            animation: askeladd-tag-float 4s ease-in-out infinite;
          }

          .askeladd-tag.bin { top: 38px; left: 25px; }
          .askeladd-tag.oct { top: 48px; right: 24px; animation-delay: -.9s; }
          .askeladd-tag.dec { bottom: 42px; left: 31px; animation-delay: -1.8s; }
          .askeladd-tag.hex { bottom: 33px; right: 27px; animation-delay: -2.7s; }

          .askeladd-shadow {
            position: absolute;
            bottom: 35px;
            width: 124px;
            height: 22px;
            border-radius: 50%;
            background: rgba(3,105,161,.22);
            filter: blur(12px);
            animation: askeladd-shadow-pulse 5s ease-in-out infinite;
          }

          @keyframes askeladd-float {
            0%, 100% { transform: translateY(5px) rotateX(-5deg) rotateY(-7deg); }
            50% { transform: translateY(-9px) rotateX(5deg) rotateY(8deg); }
          }

          @keyframes askeladd-spin-one {
            from { transform: rotateX(66deg) rotateZ(0deg); }
            to { transform: rotateX(66deg) rotateZ(360deg); }
          }

          @keyframes askeladd-spin-two {
            from { transform: rotateY(68deg) rotateZ(0deg); }
            to { transform: rotateY(68deg) rotateZ(360deg); }
          }

          @keyframes askeladd-spin-three {
            from { transform: rotateX(58deg) rotateY(48deg) rotateZ(0deg); }
            to { transform: rotateX(58deg) rotateY(48deg) rotateZ(360deg); }
          }

          @keyframes askeladd-tag-float {
            0%, 100% { transform: translateY(0) translateZ(20px); }
            50% { transform: translateY(-7px) translateZ(35px); }
          }

          @keyframes askeladd-shadow-pulse {
            0%, 100% { transform: scale(.9); opacity: .46; }
            50% { transform: scale(1.15); opacity: .25; }
          }

          @media (prefers-reduced-motion: reduce) {
            .askeladd-orbit-system,
            .askeladd-ring,
            .askeladd-tag,
            .askeladd-shadow {
              animation: none !important;
            }
          }

          @media (max-width: 720px) {
            .askeladd-scene { min-height: 250px; }
            .askeladd-orbit-system { transform: scale(.88); }
          }
        </style>
        <div class="askeladd-scene" role="img" aria-label="Animated 3D number-system orbit">
          <div class="askeladd-shadow"></div>
          <div class="askeladd-tag bin">BIN · ₂</div>
          <div class="askeladd-tag oct">OCT · ₈</div>
          <div class="askeladd-tag dec">DEC · ₁₀</div>
          <div class="askeladd-tag hex">HEX · ₁₆</div>
          <div class="askeladd-orbit-system">
            <div class="askeladd-ring one"></div>
            <div class="askeladd-ring two"></div>
            <div class="askeladd-ring three"></div>
            <div class="askeladd-core"><span>A</span><small>ASKELADD</small></div>
          </div>
        </div>
        """
    )


def render_3d_conversion_strip() -> None:
    """Show equivalent values as animated 3D cards on the empty state."""
    st.html(
        """
        <style>
          .askeladd-conversion-deck {
            position: relative;
            display: flex;
            align-items: center;
            justify-content: center;
            gap: 14px;
            min-height: 154px;
            padding: 18px 20px;
            overflow: hidden;
            perspective: 1000px;
            border: 1px solid var(--st-border-color, #B9DDF5);
            border-radius: 20px;
            background:
              linear-gradient(120deg, transparent, rgba(56,189,248,.10), transparent),
              var(--st-secondary-background-color, #E5F4FF);
            box-shadow: inset 0 1px 0 rgba(125,211,252,.25);
          }

          .askeladd-conversion-deck::before {
            content: "";
            position: absolute;
            inset: -70% -20%;
            background: linear-gradient(110deg, transparent 42%, rgba(125,211,252,.22) 50%, transparent 58%);
            animation: askeladd-sheen 7s ease-in-out infinite;
          }

          .askeladd-base-card {
            position: relative;
            z-index: 2;
            width: 116px;
            min-height: 92px;
            padding: 14px;
            border: 1px solid color-mix(in srgb, var(--st-primary-color, #087FCE) 28%, transparent);
            border-radius: 16px;
            color: var(--st-text-color, #102A43);
            background:
              linear-gradient(145deg, color-mix(in srgb, var(--st-background-color, #ffffff) 92%, #7dd3fc), var(--st-background-color, #ffffff));
            box-shadow:
              0 16px 28px rgba(2,132,199,.15),
              inset 0 1px 0 rgba(255,255,255,.3);
            transform-style: preserve-3d;
            transform: rotateX(9deg) rotateY(-9deg) translateZ(0);
            animation: askeladd-card-drift 5s ease-in-out infinite;
            transition: transform .35s ease, box-shadow .35s ease;
          }

          .askeladd-base-card:nth-of-type(3) {
            animation-delay: -1.2s;
            transform: rotateX(9deg) rotateY(9deg);
          }

          .askeladd-base-card:nth-of-type(5) { animation-delay: -2.4s; }
          .askeladd-base-card:nth-of-type(7) {
            animation-delay: -3.6s;
            transform: rotateX(9deg) rotateY(9deg);
          }

          .askeladd-base-card:hover {
            transform: translateY(-9px) rotateX(0) rotateY(0) scale(1.035);
            box-shadow: 0 24px 42px rgba(2,132,199,.22), 0 0 24px rgba(56,189,248,.14);
          }

          .askeladd-base-card .system {
            display: block;
            margin-bottom: 11px;
            color: var(--st-primary-color, #087FCE);
            font: 700 9px/1 Inter, system-ui, sans-serif;
            letter-spacing: .16em;
          }

          .askeladd-base-card .value {
            display: block;
            font: 700 22px/1.05 'JetBrains Mono', ui-monospace, monospace;
            letter-spacing: -.04em;
            transform: translateZ(20px);
          }

          .askeladd-base-card .meaning {
            display: block;
            margin-top: 8px;
            opacity: .62;
            font: 500 9px/1 Inter, system-ui, sans-serif;
          }

          .askeladd-deck-arrow {
            position: relative;
            z-index: 2;
            color: var(--st-primary-color, #087FCE);
            font: 600 20px/1 system-ui, sans-serif;
            animation: askeladd-arrow-pulse 2.2s ease-in-out infinite;
          }

          @keyframes askeladd-card-drift {
            0%, 100% { translate: 0 3px; }
            50% { translate: 0 -5px; }
          }

          @keyframes askeladd-arrow-pulse {
            0%, 100% { opacity: .32; transform: translateX(-2px); }
            50% { opacity: 1; transform: translateX(3px); }
          }

          @keyframes askeladd-sheen {
            0%, 18% { transform: translateX(-55%); }
            65%, 100% { transform: translateX(55%); }
          }

          @media (max-width: 850px) {
            .askeladd-conversion-deck {
              flex-wrap: wrap;
              gap: 10px;
            }
            .askeladd-deck-arrow { display: none; }
            .askeladd-base-card { width: min(42%, 150px); }
          }

          @media (prefers-reduced-motion: reduce) {
            .askeladd-conversion-deck::before,
            .askeladd-base-card,
            .askeladd-deck-arrow {
              animation: none !important;
            }
          }
        </style>
        <div class="askeladd-conversion-deck" role="img" aria-label="Equivalent values displayed as animated three-dimensional number-system cards">
          <div class="askeladd-base-card">
            <span class="system">BINARY</span>
            <span class="value">1010₂</span>
            <span class="meaning">Base 2</span>
          </div>
          <span class="askeladd-deck-arrow">→</span>
          <div class="askeladd-base-card">
            <span class="system">OCTAL</span>
            <span class="value">12₈</span>
            <span class="meaning">Base 8</span>
          </div>
          <span class="askeladd-deck-arrow">→</span>
          <div class="askeladd-base-card">
            <span class="system">DECIMAL</span>
            <span class="value">10₁₀</span>
            <span class="meaning">Base 10</span>
          </div>
          <span class="askeladd-deck-arrow">→</span>
          <div class="askeladd-base-card">
            <span class="system">HEXADECIMAL</span>
            <span class="value">A₁₆</span>
            <span class="meaning">Base 16</span>
          </div>
        </div>
        """
    )


def transcribe_audio(audio_bytes: bytes) -> str:
    """Transcribe WAV audio with SpeechRecognition's Google recognizer."""
    recognizer = sr.Recognizer()
    with sr.AudioFile(io.BytesIO(audio_bytes)) as source:
        recognizer.adjust_for_ambient_noise(source, duration=0.3)
        audio_data = recognizer.record(source)
    return recognizer.recognize_google(audio_data)


def resolve_previous_number(parsed: dict) -> dict:
    """Resolve phrases such as 'convert the same number to binary'."""
    if parsed.get("reference") != "last_result":
        return parsed

    previous = st.session_state.last_result
    if previous is None:
        return parsed

    parsed = parsed.copy()
    parsed["number"] = previous["result"]
    parsed["from_base"] = previous["to_base"]
    return parsed


def process_query(user_text: str, *, source: str = "typed") -> None:
    """Run one query through the parser and deterministic conversion engine."""
    cleaned_text = user_text.strip()
    if not cleaned_text:
        return

    add_message("user", "text", cleaned_text, source=source)
    parsed = resolve_previous_number(parse_query(cleaned_text))

    if parsed["intent"] == "convert":
        if not parsed.get("number") or not parsed.get("from_base"):
            add_message(
                "assistant",
                "notice",
                "I need a previous conversion before I can use “the same number.”",
                level="info",
            )
            return

        try:
            result, steps, decimal_value = convert(
                parsed["number"], parsed["from_base"], parsed["to_base"]
            )
        except (ConversionError, KeyError) as error:
            add_message(
                "assistant",
                "notice",
                str(error),
                level="error",
            )
            return

        conversion_data = {
            "number": parsed["number"].upper(),
            "from_base": parsed["from_base"],
            "to_base": parsed["to_base"],
            "result": result,
            "steps": steps,
            "decimal_value": decimal_value,
        }
        st.session_state.last_result = conversion_data
        add_message(
            "assistant",
            "conversion",
            "Conversion complete",
            **conversion_data,
        )
        return

    if parsed["intent"] == "validate":
        base = parsed["from_base"] or "binary"
        number = parsed["number"] or ""
        valid = is_valid_in_base(number, BASES[base])
        add_message(
            "assistant",
            "validation",
            "Validation complete",
            number=number.upper(),
            base=base,
            valid=valid,
        )
        return

    if parsed["intent"] == "explain":
        previous = st.session_state.last_result
        if previous is None:
            add_message(
                "assistant",
                "notice",
                "There is no conversion to explain yet. Try one of the examples below first.",
                level="info",
            )
        else:
            add_message(
                "assistant",
                "explanation",
                "Here is the complete working for the last conversion.",
                **previous,
            )
        return

    if any(word in cleaned_text.lower() for word in ("hello", "hi", "hey")):
        add_message(
            "assistant",
            "notice",
            "Hello! Give me a number, its source system, and the system you want to convert it to.",
            level="info",
        )
        return

    add_message(
        "assistant",
        "help",
        "I could not identify a complete conversion request.",
    )


def render_steps(steps: list[str]) -> None:
    for index, step in enumerate(steps, start=1):
        st.markdown(f"**{index}.** {step.strip()}")


def render_assistant_message(message: dict) -> None:
    """Render rich assistant responses from serializable history."""
    kind = message["kind"]
    data = message.get("data", {})

    if kind == "conversion":
        source_name = friendly_base_name(data["from_base"])
        target_name = friendly_base_name(data["to_base"])
        st.markdown(
            f"Converted **{source_name}** to **{target_name}** successfully."
        )
        with st.container(border=True):
            left, arrow, right = st.columns(
                [1, 0.18, 1], vertical_alignment="center"
            )
            with left:
                st.caption(f"Input · {source_name}")
                st.subheader(formatted_number(data["number"], data["from_base"]))
            with arrow:
                st.markdown(":material/arrow_forward:", text_alignment="center")
            with right:
                st.caption(f"Result · {target_name}")
                st.subheader(formatted_number(data["result"], data["to_base"]))

            if data["from_base"] != "decimal" and data["to_base"] != "decimal":
                st.caption(f"Decimal bridge value: {data['decimal_value']}₁₀")

        with st.expander(
            "View step-by-step working",
            icon=":material/format_list_numbered:",
            expanded=st.session_state.show_steps_automatically,
        ):
            render_steps(data["steps"])
        st.caption("You can say “explain” or ask me to convert the same number again.")
        return

    if kind == "validation":
        base_name = friendly_base_name(data["base"])
        if data["valid"]:
            st.success(
                f"“{data['number']}” is a valid {base_name.lower()} number.",
                icon=":material/check_circle:",
            )
        else:
            allowed = "0123456789ABCDEF"[: BASES[data["base"]]]
            st.error(
                f"“{data['number']}” is not valid in {base_name}. "
                f"Allowed digits: {', '.join(allowed)}.",
                icon=":material/error:",
            )
        return

    if kind == "explanation":
        st.markdown(message["content"])
        with st.container(border=True):
            st.markdown(
                f"**{formatted_number(data['number'], data['from_base'])}** "
                f"→ **{formatted_number(data['result'], data['to_base'])}**"
            )
            render_steps(data["steps"])
        return

    if kind == "help":
        st.warning(message["content"], icon=":material/help:")
        st.markdown(
            "Try **“Convert 7A from hexadecimal to binary”**, "
            "**“Is 10201 valid binary?”**, or **“Explain the last answer.”**"
        )
        return

    level = data.get("level", "info")
    renderer = {"error": st.error, "warning": st.warning}.get(level, st.info)
    icon = ":material/error:" if level == "error" else ":material/info:"
    renderer(message["content"], icon=icon)


def render_message(message: dict) -> None:
    role = message["role"]
    avatar = ":material/person:" if role == "user" else ":material/smart_toy:"
    with st.chat_message(role, avatar=avatar):
        if role == "user":
            st.markdown(message["content"])
            if message.get("data", {}).get("source") == "voice":
                st.caption(":material/mic: Voice message")
        else:
            render_assistant_message(message)


initialize_state()


with st.sidebar:
    st.subheader(":material/tune: Workspace")
    st.caption("A focused number-system assistant for Digital Electronics.")
    st.button(
        "New conversation",
        icon=":material/add_comment:",
        type="primary",
        width="stretch",
        on_click=reset_conversation,
    )
    st.toggle(
        "Open working automatically",
        key="show_steps_automatically",
        help="Show calculation steps immediately after each conversion.",
    )

    with st.container(border=True):
        st.markdown("**Supported systems**")
        with st.container(horizontal=True, gap="small"):
            st.badge("BIN", color="blue")
            st.badge("OCT", color="violet")
            st.badge("DEC", color="green")
            st.badge("HEX", color="orange")

    with st.expander("How the agent works", icon=":material/account_tree:"):
        st.markdown(
            "1. Understands your request\n"
            "2. Validates every digit\n"
            "3. Converts through decimal\n"
            "4. Explains every calculation"
        )

    with st.container(border=True):
        st.markdown("**Appearance**")
        current_theme = st.context.theme.type or "light"
        theme_icon = ":material/dark_mode:" if current_theme == "dark" else ":material/light_mode:"
        st.badge(
            f"{current_theme.title()} mode",
            icon=theme_icon,
            color="blue",
        )
        st.caption("Change it from the top-right menu: ⋮ → Settings → Theme")

    st.caption(":material/verified_user: Deterministic calculations · No API key")
    st.caption(":material/mic: Voice transcription requires internet access")
    st.caption(f":material/code: Built by **{AUTHOR_NAME}**")


header_copy, header_visual = st.columns(
    [1.05, 0.95], gap="large", vertical_alignment="center"
)
with header_copy:
    st.title(f":material/calculate: {APP_NAME}")
    st.markdown("### Understand number systems, not just the final answer.")
    st.caption(
        "Convert and validate binary, octal, decimal, and hexadecimal values "
        "with clear, auditable working."
    )
    with st.container(horizontal=True, gap="small"):
        st.badge("Conversational", icon=":material/chat:", color="blue")
        st.badge("Step by step", icon=":material/format_list_numbered:", color="green")
        st.badge("Voice enabled", icon=":material/mic:", color="violet")

with header_visual:
    render_3d_number_orbit()


if not st.session_state.messages:
    st.space("small")
    render_3d_conversion_strip()
    st.space("small")
    with st.container(border=True):
        st.subheader("What would you like to convert?")
        st.caption("Choose an example or write your own request below.")
        selected_example = st.pills(
            "Example prompts",
            list(EXAMPLE_PROMPTS),
            label_visibility="collapsed",
            key="example_prompt",
            width="stretch",
        )
        if selected_example:
            process_query(EXAMPLE_PROMPTS[selected_example])
            st.rerun()


for chat_message in st.session_state.messages:
    render_message(chat_message)


prompt = st.chat_input(
    "Ask: Convert 7A from hexadecimal to binary",
    accept_audio=True,
    submit_mode="disable",
    key="main_chat_input",
)

if prompt:
    if isinstance(prompt, str):
        process_query(prompt)
        st.rerun()

    typed_text = (prompt.text or "").strip()
    if typed_text:
        process_query(typed_text)
        st.rerun()

    if prompt.audio:
        audio_bytes = prompt.audio.getvalue()
        audio_hash = hashlib.sha256(audio_bytes).hexdigest()
        if audio_hash != st.session_state.last_audio_hash:
            st.session_state.last_audio_hash = audio_hash
            with st.spinner("Listening to your request…"):
                try:
                    transcript = transcribe_audio(audio_bytes)
                    process_query(transcript, source="voice")
                except sr.UnknownValueError:
                    add_message(
                        "assistant",
                        "notice",
                        "I could not understand that recording. Please try again or type the request.",
                        level="warning",
                    )
                except sr.RequestError:
                    add_message(
                        "assistant",
                        "notice",
                        "Voice transcription is temporarily unavailable. Typed conversion still works normally.",
                        level="error",
                    )
            st.rerun()
