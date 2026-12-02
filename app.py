import os

import gradio as gr
from groq import (
    APIConnectionError,
    APIStatusError,
    AuthenticationError,
    Groq,
    RateLimitError,
)


# 从运行环境读取密钥，不要把密钥写进代码
api_key = os.environ.get("GROQ_API_KEY", "").strip()

client = (
    Groq(api_key=api_key, timeout=30.0, max_retries=1)
    if api_key
    else None
)


# 调用 Groq 回答问题
def ask_groq(question):
    question = (question or "").strip()

    if not question:
        return "Error: Please speak or type a question first."

    if question.startswith("Error:"):
        return question

    if client is None:
        return (
            "Error: Set GROQ_API_KEY in your runtime environment, "
            "then restart the app."
        )

    try:
        response = client.chat.completions.create(
            model="openai/gpt-oss-120b",
            messages=[
                {
                    "role": "system",
                    "content": (
                        "Reply briefly in plain text suitable for speaking."
                    ),
                },
                {
                    "role": "user",
                    "content": question,
                },
            ],
        )

        text = (response.choices[0].message.content or "").strip()

        return text or "Error: The model returned an empty answer."

    except AuthenticationError:
        return (
            "Error: Invalid Groq API key. "
            "Update GROQ_API_KEY and restart the app."
        )

    except RateLimitError:
        return "Error: Groq rate limit reached. Please wait and try again."

    except APIConnectionError:
        return "Error: Could not connect to Groq. Please try again."

    except APIStatusError as error:
        return (
            f"Error: Groq returned HTTP {error.status_code}. "
            "Check the service status, model access and account permissions."
        )


# 浏览器语音转文字
listen_js = """
() => new Promise((resolve) => {
    const SpeechRecognition =
        window.SpeechRecognition || window.webkitSpeechRecognition;

    if (!SpeechRecognition) {
        resolve(
            "Error: Speech recognition is unavailable. "
            + "Try Chrome or type a question."
        );
        return;
    }

    if (!window.isSecureContext) {
        resolve(
            "Error: Open this app using HTTPS or localhost "
            + "to use the microphone."
        );
        return;
    }

    if ("speechSynthesis" in window) {
        window.speechSynthesis.cancel();
    }

    const recognition = new SpeechRecognition();

    recognition.lang = "en-SG";
    recognition.continuous = false;
    recognition.interimResults = false;

    recognition.onresult = (event) => {
        resolve(event.results[0][0].transcript);
    };

    recognition.onerror = (event) => {
        resolve("Error: Speech recognition failed: " + event.error);
    };

    recognition.onend = () => {
        resolve("Error: No speech recognised. Please try again.");
    };

    try {
        recognition.start();
    } catch (error) {
        resolve(
            "Error: Could not start speech recognition. Please try again."
        );
    }
})
"""


# 浏览器文字转语音
speak_js = """
(text) => {
    if (!text || text.startsWith("Error:")) return;
    if (!("speechSynthesis" in window)) return;

    window.speechSynthesis.cancel();

    const speech = new SpeechSynthesisUtterance(text);
    speech.lang = "en-SG";
    speech.rate = 1.0;

    window.speechSynthesis.speak(speech);
}
"""


# 清空文字，同时停止朗读
clear_js = """
() => {
    if ("speechSynthesis" in window) {
        window.speechSynthesis.cancel();
    }
    return ["", ""];
}
"""


# Gradio 界面
with gr.Blocks() as demo:
    gr.Markdown("# AI Voice Assistant with Groq")
    gr.Markdown(
        "Speak in English, or type a question and click Send Text."
    )

    question = gr.Textbox(
        label="Recognised Text / Your Question",
        lines=3,
    )

    answer = gr.Textbox(
        label="Groq AI Response",
        lines=5,
        interactive=False,
    )

    with gr.Row():
        speak = gr.Button("Start Speaking", variant="primary")
        send = gr.Button("Send Text")
        replay = gr.Button("Replay Answer")
        clear = gr.Button("Clear Text")

    # 录音识别 → AI 回答 → 朗读
    speak.click(
        fn=None,
        inputs=[],
        outputs=question,
        js=listen_js,
        queue=False,
    ).then(
        fn=ask_groq,
        inputs=question,
        outputs=answer,
    ).then(
        fn=None,
        inputs=answer,
        outputs=[],
        js=speak_js,
        queue=False,
    )

    # 也可以手动输入问题，单独测试 AI 问答
    send.click(
        fn=ask_groq,
        inputs=question,
        outputs=answer,
    ).then(
        fn=None,
        inputs=answer,
        outputs=[],
        js=speak_js,
        queue=False,
    )

    replay.click(
        fn=None,
        inputs=answer,
        outputs=[],
        js=speak_js,
        queue=False,
    )

    clear.click(
        fn=None,
        inputs=[],
        outputs=[question, answer],
        js=clear_js,
        queue=False,
    )


# 启动服务，优先使用部署平台提供的 PORT
if __name__ == "__main__":
    demo.queue().launch(
        server_name="0.0.0.0",
        server_port=int(os.environ.get("PORT", "7860")),
        share=False,
    )
