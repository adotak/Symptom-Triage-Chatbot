"""MediGuide in the browser, with voice input."""

import logging

import gradio as gr
from dotenv import load_dotenv

from triage_core import Conversations, build_prompt
from triage_helpers import UNAVAILABLE, emergency_notice, split_message

load_dotenv()
logger = logging.getLogger("mediguide")
conversations = Conversations()


async def chat_fn(message, history, request: gr.Request):
    text, files = split_message(message)
    if not text and not files:
        yield "Please provide your symptoms as text or an audio recording."
        return

    # Shown at once and without the AI, so it appears even if the AI is slow or offline.
    notice = emergency_notice(text)
    if notice:
        yield notice

    try:
        if not history:  # "Clear" starts a new conversation for the agent too
            await conversations.end(request.session_hash)
        agent = await conversations.get(request.session_hash)
        reply = await (await agent.chat(build_prompt(text, files))).text()
    except Exception as error:  # any provider failure must still leave the patient with advice
        logger.error("Could not answer: %s", type(error).__name__)  # never log what the patient wrote
        reply = UNAVAILABLE
    yield f"{notice}\n\n{reply}" if notice else reply


async def end_chat(request: gr.Request):
    await conversations.end(request.session_hash)


with gr.Blocks(title="MediGuide") as demo:
    gr.ChatInterface(
        fn=chat_fn,
        multimodal=True,
        textbox=gr.MultimodalTextbox(
            show_label=False,
            placeholder="Describe your symptoms, or record them",
            sources=["microphone", "upload"],
            file_types=["audio"],
        ),
        title="🩺 MediGuide",
        description=(
            "Describe your symptoms in English, Urdu, Pashto, Sindhi, Punjabi or Balochi to find out how urgent they "
            "are. In an emergency, don't wait for a reply: go to the nearest hospital or call Rescue 1122."
        ),
        api_visibility="private",
    )
    demo.unload(end_chat)


if __name__ == "__main__":
    demo.launch(theme=gr.themes.Soft())
