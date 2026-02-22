def generate_feedback(sgpa):
	if sgpa >= 8:
		return "Excellent performance. Keep it up!"
	elif sgpa >= 6:
		return "Good performance. Focus on weak subjects."
	else:
		return "Needs improvement. Additional support required."
