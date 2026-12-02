import gradio as gr
import os
from groq import Groq

from google.colab import userdata


# Groq API
client = Groq(api_key=userdata.get('GROQ_API_KEY'))

# Groq LLM
def ask_groq(question):

    if not question or question.startswith("Error:"):
        return "Please try speaking again."

    response = client.chat.completions.create(
        model="openai/gpt-oss-120b",
        messages=[
            {
                "role": "system",
                "content": "Reply briefly in plain text suitable for speaking."
            },
            {
                "role": "user",
                "content": question
            }
        ]
    )

    return response.choices[0].message.content


# Speech-to-text
listen_js = """
() => new Promise((resolve) => {

    const SpeechRecognition = window.SpeechRecognition
        || window.webkitSpeechRecognition;

    if (!SpeechRecognition) {
        resolve("Error: Browser not supported.");
        return;
    }

    window.speechSynthesis.cancel();

    const recognition = new SpeechRecognition();

    recognition.lang = "en-SG";

    recognition.onresult = (event) => {
        resolve(event.results[0][0].transcript);
    };

    recognition.onerror = (event) => {
        resolve("Error: " + event.error);
    };

    recognition.onend = () => resolve("");

    recognition.start();
})
"""


# Text-to-speech
speak_js = """
(text) => {

    if (!text) return;

    window.speechSynthesis.cancel();

    const speech = new SpeechSynthesisUtterance(text);

    speech.lang = "en-SG";
    speech.rate = 1.0;

    window.speechSynthesis.speak(speech);
}
"""


# Gradio Interface
with gr.Blocks() as demo:

    gr.Markdown("# AI Voice Assistant with Groq")

    question = gr.Textbox(label="Recognised Text", lines=3)

    answer = gr.Textbox(label="Groq AI Response", lines=5)

    speak = gr.Button("🎤 Start Speaking", variant="primary")

    replay = gr.Button("🔊 Replay Answer")

    clear = gr.Button("Clear Text")

    speak.click(
        fn=None,
        outputs=question,
        js=listen_js
    ).then(
        fn=ask_groq,
        inputs=question,
        outputs=answer
    ).then(
        fn=None,
        inputs=answer,
        outputs=[],
        js=speak_js
    )

    replay.click(
        fn=None,
        inputs=answer,
        outputs=[],
        js=speak_js
    )

    clear.click(
        lambda: ("", ""),
        outputs=[question, answer]
    )

if_name_=='_main_':
  demo.launch(server_name = '')

