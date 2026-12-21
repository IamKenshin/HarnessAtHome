# Local chatbot

Three programs run at the same time, each in its own terminal window:

1. `llama-server` runs the model (port 8080)
2. `app.py` is the backend that stores chat history and talks to the model (port 8000)
3. `cli.py` is the chat window you type into

## 1. Install llama.cpp (once)

Windows (PowerShell):

    winget install llama.cpp

Mac:

    brew install llama.cpp

Open a new terminal window afterwards, then check it:

    llama-server --version

If the command isn't found on Windows, or the model doesn't use your NVIDIA GPU, download a CUDA build from https://github.com/ggml-org/llama.cpp/releases, unzip it, and run `llama-server.exe` from that folder.

## 2. Install Python packages (once)

Run these in the project folder.

Windows (PowerShell):

    python -m venv .venv
    .venv\Scripts\Activate.ps1
    pip install -r requirements.txt

Mac:

    python3 -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt

`requirements.txt` should contain:

    fastapi
    uvicorn
    httpx
    icalendar

Activate the environment again in every new terminal window before running `app.py` or `cli.py`.

## 3. Start the model (terminal 1)

Fill in the model after `-hf`. Format: `publisher/repository:QUANT` from Hugging Face (GGUF files only). The first run downloads the model, so be online.

    llama-server -hf <MODEL> --host 127.0.0.1 --port 8080 -c 8192

Options you may want:

- `-ngl 99` puts the whole model on an NVIDIA GPU (leave off on a Mac)
- `--no-mmproj` skips the image part of the model
- `-c` is the context size in tokens: smaller uses less memory, larger remembers more
- `--offline` uses the downloaded copy without checking online
- For tool calling, also add `--jinja --chat-template-file <TEMPLATE>.jinja`

Check it at http://127.0.0.1:8080 in a browser.

## 4. Start the backend (terminal 2)

    python -m uvicorn app:app --host 127.0.0.1 --port 8000

## 5. Start the chat (terminal 3)

    python cli.py

Type `quit` or `exit` to leave.

## Stopping

Press Ctrl+C in each window.

## Troubleshooting

- `uvicorn` or another command not recognized: the virtual environment isn't active. Activate it (step 2).
- `ModuleNotFoundError`: run `pip install <name>` and add the name to `requirements.txt`.
- "exceeds the available context size": restart `llama-server` with a larger `-c`.
- To clear the chat history, stop the backend and delete `chat.db`.
- Model on another PC: run `llama-server` there, then on this computer run
  `ssh -N -L 8080:127.0.0.1:8080 USERNAME@PC_IP` and leave it open.
