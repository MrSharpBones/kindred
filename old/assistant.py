def get_whisper():
    global whisper_model
    if whisper_model is None:
        import whisper  # This matches the openai-whisper package
        print("\n[System] Loading Whisper model (this may take a moment)...")
        whisper_model = whisper.load_model("base") 
    return whisper_model