# Offline setup

HardwareAI uses a local FastAPI backend, SQLite, Linux hardware interfaces, and Ollama at `127.0.0.1:11434`. It does not send prompts to a cloud LLM. Install Ollama and download the configured model while online, then disconnect from the network to use the application. Preserve Ollama's model store when moving to an offline machine, following Ollama's supported model storage procedure.

Model files are not included in either installer. The default model can require multiple GB of storage and meaningful system memory; performance varies by model quantization and available CPU/GPU. For offline installation, provide the Ollama installer and the model cache separately and verify `ollama list` shows the configured model before launching HardwareAI.

If Ollama is unavailable or the model is missing, local chat requests return an explicit unavailable error; HardwareAI does not invent an AI response. Hardware inspection and persisted history remain local.
