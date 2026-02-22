model = None


def _get_model():
	global model
	if model is None:
		try:
			import whisper
		except Exception as exc:
			raise RuntimeError("Whisper is not available on this system.") from exc
		model = whisper.load_model("base")
	return model


def convert_audio_to_text(audio_path):
	model_instance = _get_model()
	result = model_instance.transcribe(audio_path)
	return result["text"]
